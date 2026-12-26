import pytest

from app.errors import DataValidationError
from app.services.csv_parser import parse_csv

HEADER = "Date,Open,High,Low,Close,Volume\n"


def parse(text: str, max_rows: int = 1000):
    return parse_csv(text.encode(), max_rows)


def test_sorts_rows_and_reads_values():
    parsed = parse(HEADER + "2024-01-03,11,13,10,12,200\n2024-01-02,10,12,9,11,100\n")
    assert [f"{d:%Y-%m-%d}" for d in parsed.frame.index] == ["2024-01-02", "2024-01-03"]
    assert parsed.frame["close"].tolist() == [11, 12]
    assert not parsed.adjusted


def test_accepts_european_excel_format():
    parsed = parse(
        "\ufeffDate;Open;High;Low;Close\n02.01.2024;1.010,5;1.020;1.000;1.015,25\n"
        "03.01.2024;1.015;1.030;1.010;1.020\n"
    )
    assert parsed.frame["open"].iloc[0] == 1010.5
    assert parsed.frame["close"].iloc[0] == 1015.25
    assert parsed.frame["volume"].isna().all()


def test_adjusted_close_scales_all_prices():
    parsed = parse(
        "Date,Open,High,Low,Close,Adj Close,Volume\n"
        "2024-01-02,100,110,90,100,50,10\n2024-01-03,51,55,49,52,52,20\n"
    )
    assert parsed.adjusted
    assert parsed.frame.iloc[0][["open", "high", "low", "close"]].tolist() == [50, 55, 45, 50]


def test_skips_rows_without_prices():
    parsed = parse(
        HEADER + "2024-01-02,10,12,9,11,1\n2024-01-03,null,null,null,null,null\n"
        "2024-01-04,10,12,9,11,1\n"
    )
    assert parsed.skipped_rows == 1
    assert len(parsed.frame) == 2


@pytest.mark.parametrize(
    ("row", "expected"),
    [
        ("2024-01-03,10,9,8,9,1", "Line 3: high is below"),
        ("2024-01-03,10,12,11,11,1", "Line 3: low is above"),
        ("2024-01-03,-1,12,-2,11,1", "Line 3: price must be greater than zero"),
        ("2024-01-03,,12,9,11,1", "Line 3: missing price"),
        ("2024-01-03,10,12,9,11,-5", "Line 3: invalid volume"),
        ("2024-01-03,inf,inf,9,11,1", "Line 3: price is not a finite number"),
        ("2024-01-02,10,12,9,11,1", "Line 3: duplicate date"),
        ("2024-01-03,abc,12,9,11,1", "Line 3: cannot read open"),
        ("03/04/2024,10,12,9,11,1", "Line 3: cannot read date"),
        ("2024-02-31,10,12,9,11,1", "Line 3: cannot read date"),
        ("2999-01-01,10,12,9,11,1", "Line 3: date 2999-01-01 is in the future"),
    ],
)
def test_reports_the_line_of_an_invalid_row(row, expected):
    with pytest.raises(DataValidationError) as error:
        parse(HEADER + "2024-01-02,10,12,9,11,1\n" + row + "\n")
    assert error.value.details[0].startswith(expected)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", "empty"),
        ("Date,Open,High,Low\n2024-01-02,1,1,1\n", "Missing column: close"),
        ("Date,Open,High,Low,Close,Close\n", "more than one 'close'"),
        (HEADER + "2024-01-02,10,12,9,11,1\n", "at least two days"),
        (HEADER, "at least two days"),
    ],
)
def test_rejects_unusable_files(text, expected):
    with pytest.raises(DataValidationError, match=expected):
        parse(text)


def test_rejects_binary_and_oversized_files():
    with pytest.raises(DataValidationError, match="UTF-8"):
        parse_csv(b"\xff\xfe\x00\x01", 10)
    rows = "".join(f"2024-01-0{d},10,12,9,11,1\n" for d in range(1, 5))
    with pytest.raises(DataValidationError, match="more than 3 rows"):
        parse(HEADER + rows, max_rows=3)


def test_mixed_number_formats_are_rejected_instead_of_guessed():
    with pytest.raises(DataValidationError):
        parse("Date;Open;High;Low;Close\n2024-01-02;1,5;1.55;1.4;1,5\n2024-01-03;1,5;2;1;1,5\n")
