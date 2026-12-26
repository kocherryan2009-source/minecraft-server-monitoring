"""Turn an uploaded CSV file into validated daily bars."""

import csv
import io
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

import pandas as pd

from app.errors import DataValidationError
from app.providers.base import BAR_COLUMNS, PRICE_COLUMNS, find_bar_problems

COLUMN_ALIASES = {
    "date": "date",
    "datetime": "date",
    "timestamp": "date",
    "time": "date",
    "open": "open",
    "high": "high",
    "low": "low",
    "close": "close",
    "close/last": "close",
    "adj close": "adj_close",
    "adj. close": "adj_close",
    "adjusted close": "adj_close",
    "adjusted_close": "adj_close",
    "adj_close": "adj_close",
    "volume": "volume",
    "vol": "volume",
}
EMPTY_VALUES = {"", "null", "nan", "n/a", "na", "-"}
MAX_REPORTED_PROBLEMS = 10

# Slash dates such as 03/04/2024 are refused: day and month cannot be told apart.
DATE_FORMATS = [
    (re.compile(r"^\d{4}-\d{2}-\d{2}(?:$|[T ])"), "%Y-%m-%d"),
    (re.compile(r"^\d{4}/\d{2}/\d{2}(?:$|[T ])"), "%Y/%m/%d"),
    (re.compile(r"^\d{2}\.\d{2}\.\d{4}(?:$|[T ])"), "%d.%m.%Y"),
]


@dataclass(frozen=True)
class ParsedCsv:
    frame: pd.DataFrame
    adjusted: bool
    skipped_rows: int


def parse_csv(content: bytes, max_rows: int) -> ParsedCsv:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DataValidationError("The file is not UTF-8 text. Save it as CSV UTF-8.") from None
    if "\x00" in text or not text.strip():
        raise DataValidationError("The file is empty or is not a text file.")

    header_line = text.lstrip().splitlines()[0]
    delimiter = ";" if ";" in header_line else "\t" if "\t" in header_line else ","
    reader = csv.reader(io.StringIO(text.lstrip()), delimiter=delimiter)
    # In a European export the comma is the decimal separator and dots group thousands.
    decimal_comma = delimiter == ";" and "," in text

    try:
        columns = _map_columns(next(reader))
        records, lines, problems, skipped = [], [], [], 0
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if len(records) >= max_rows:
                raise DataValidationError(f"The file has more than {max_rows:,} rows.")
            cells = {name: row[i].strip() if i < len(row) else "" for name, i in columns.items()}
            # Yahoo-style exports contain "null" rows for days without trading.
            if all(cells[name].lower() in EMPTY_VALUES for name in PRICE_COLUMNS):
                skipped += 1
                continue
            try:
                record = {"date": _parse_date(cells.pop("date"))}
                record |= {k: _parse_number(v, k, decimal_comma) for k, v in cells.items()}
            except ValueError as error:
                problems.append(f"Line {reader.line_num}: {error}")
                continue
            records.append(record)
            lines.append(reader.line_num)
    except csv.Error:
        raise DataValidationError("The file is not a readable CSV file.") from None

    if records:
        frame = pd.DataFrame(records).set_index("date")
        frame.index = pd.DatetimeIndex(frame.index)
        for optional in ("volume", "adj_close"):
            if optional not in frame:
                frame[optional] = float("nan")
        frame = frame.astype(float)
        problems += [
            f"Line {lines[row]}: {message}" for row, message in find_bar_problems(frame).items()
        ]
    if problems:
        shown = problems[:MAX_REPORTED_PROBLEMS]
        if len(problems) > len(shown):
            shown.append(f"… and {len(problems) - len(shown)} more")
        raise DataValidationError("The file contains invalid rows. Nothing was imported.", shown)
    if len(records) < 2:
        raise DataValidationError("The file needs at least two days of price data.")

    frame = frame.sort_index()
    adjusted = bool((frame["adj_close"] > 0).all())
    if adjusted:
        factor = frame["adj_close"] / frame["close"]
        frame[PRICE_COLUMNS] = frame[PRICE_COLUMNS].mul(factor, axis=0)
        # Rounding of the factor must not push the close outside the day's range.
        frame["close"] = frame["adj_close"]
        frame["high"] = frame[PRICE_COLUMNS].max(axis=1)
        frame["low"] = frame[PRICE_COLUMNS].min(axis=1)
    return ParsedCsv(frame[BAR_COLUMNS], adjusted, skipped)


def _map_columns(header: list[str]) -> dict[str, int]:
    columns: dict[str, int] = {}
    for position, raw in enumerate(header):
        name = COLUMN_ALIASES.get(raw.strip().lower())
        if name in columns:
            raise DataValidationError(f"The file has more than one '{name}' column.")
        if name:
            columns[name] = position
    missing = [name for name in ("date", *PRICE_COLUMNS) if name not in columns]
    if missing:
        raise DataValidationError(
            f"Missing column: {', '.join(missing)}. "
            "The first line must name the columns Date, Open, High, Low, Close."
        )
    return columns


def _parse_date(value: str) -> date:
    for pattern, date_format in DATE_FORMATS:
        if pattern.match(value):
            try:
                parsed = datetime.strptime(value[:10], date_format).date()
            except ValueError:
                break
            # One day of tolerance covers time zones ahead of UTC.
            if parsed > datetime.now(UTC).date() + timedelta(days=1):
                raise ValueError(f"date {value[:10]} is in the future")
            return parsed
    raise ValueError(f"cannot read date '{value[:30]}' (use YYYY-MM-DD or DD.MM.YYYY)")


def _parse_number(value: str, column: str, decimal_comma: bool) -> float:
    if value.lower() in EMPTY_VALUES:
        return float("nan")
    cleaned = value.lstrip("$").replace("'", "").replace("\u2019", "")
    if decimal_comma:
        if not re.fullmatch(r"-?(\d+|\d{1,3}(\.\d{3})+)(,\d+)?", cleaned):
            raise ValueError(f"cannot read {column} '{value[:30]}'")
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", cleaned):
        cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"cannot read {column} '{value[:30]}'") from None
