import pytest

CSV = "Date,Open,High,Low,Close,Volume\n2024-01-02,10,12,9,10,100\n2024-01-03,10,13,10,12,200\n"


def upload(client, content=CSV, **overrides):
    form = {"symbol": "ACME", "name": "Acme", "asset_class": "stock", "currency": "USD"}
    return client.post(
        "/api/imports/csv", data=form | overrides, files={"file": ("acme.csv", content)}
    )


def test_overview_uses_demo_data_by_default(client):
    body = client.get("/api/markets/overview").json()
    assert body["source"] == "demo"
    assert body["advancers"] + body["decliners"] + body["unchanged"] == len(body["assets"])
    assert {a["provenance"]["quality"] for a in body["assets"]} == {"synthetic"}


def test_asset_figures_match_the_bars(client):
    detail = client.get("/api/assets/demo:HLIX").json()
    bars = client.get("/api/assets/demo:HLIX/bars", params={"range": "ALL"}).json()["bars"]
    assert detail["last"] == bars[-1]["close"]
    assert detail["previous_close"] == pytest.approx(bars[-2]["close"])
    assert detail["change_pct"] == pytest.approx((bars[-1]["close"] / bars[-2]["close"] - 1) * 100)
    assert detail["bar_count"] == len(bars)


def test_range_limits_the_bars(client):
    counts = [
        len(client.get("/api/assets/demo:HLIX/bars", params={"range": r}).json()["bars"])
        for r in ("1M", "3M", "6M", "1Y", "ALL")
    ]
    assert counts == sorted(set(counts))
    assert client.get("/api/assets/demo:HLIX/bars?range=9Y").status_code == 422


@pytest.mark.parametrize("asset_id", ["demo:NOPE", "nope:HLIX", "demo", "demo:'; DROP TABLE x"])
def test_unknown_assets_return_404(client, asset_id):
    response = client.get(f"/api/assets/{asset_id}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_watchlist_round_trip_survives_restart(client, make_client):
    for asset_id in ("demo:NRTH", "demo:BTX", "demo:NRTH"):
        assert client.post("/api/watchlist", json={"asset_id": asset_id}).status_code == 204
    restarted = make_client()
    assert [a["symbol"] for a in restarted.get("/api/watchlist").json()] == ["NRTH", "BTX"]
    restarted.delete("/api/watchlist/demo:NRTH")
    assert [a["symbol"] for a in restarted.get("/api/watchlist").json()] == ["BTX"]


def test_watchlist_rejects_unknown_asset(client):
    assert client.post("/api/watchlist", json={"asset_id": "demo:NOPE"}).status_code == 404


def test_csv_import_becomes_a_historical_asset(client):
    result = upload(client)
    assert result.status_code == 201
    assert result.json()["rows"] == 2
    detail = client.get("/api/assets/csv:ACME").json()
    assert detail["last"] == 12
    assert detail["change_pct"] == pytest.approx(20)
    assert detail["provenance"]["quality"] == "historical"
    assert detail["provenance"]["adjustment"] == "unknown"
    assert detail["performance"][0]["change_pct"] is None  # history is shorter than a week
    # Imported data now comes first, and is not mixed with demo prices.
    overview = client.get("/api/markets/overview").json()
    assert overview["source"] == "csv"
    assert [a["symbol"] for a in overview["assets"]] == ["ACME"]


def test_csv_replace_must_be_explicit(client):
    upload(client)
    assert upload(client).status_code == 409
    assert upload(client, CSV + "2024-01-04,12,15,11,14,5\n", replace="true").json()["rows"] == 3
    assert client.get("/api/assets/csv:ACME").json()["last"] == 14


def test_failed_replacement_keeps_the_old_data(client):
    upload(client)
    assert upload(client, "nonsense", replace="true").status_code == 422
    assert client.get("/api/assets/csv:ACME").json()["last"] == 12


def test_deleting_an_import_clears_the_watchlist(client):
    upload(client)
    client.post("/api/watchlist", json={"asset_id": "csv:ACME"})
    assert client.delete("/api/imports/csv/ACME").status_code == 204
    assert client.get("/api/watchlist").json() == []
    upload(client)
    assert client.get("/api/assets/csv:ACME").json()["in_watchlist"] is False


def test_csv_form_and_size_are_validated(make_client):
    client = make_client(max_csv_bytes=50)
    assert upload(client).status_code == 413
    assert upload(client, symbol="../x").status_code == 422
    assert upload(client, currency="dollar").status_code == 422


def test_old_imports_are_left_out_of_averages(client):
    upload(client)
    upload(client, CSV.replace("2024", "2025"), symbol="NEWER")
    overview = client.get("/api/markets/overview?source=csv").json()
    assert overview["outdated"] == 1
    assert overview["classes"][0]["count"] == 1


def test_empty_source_has_an_empty_overview(client):
    overview = client.get("/api/markets/overview?source=csv").json()
    assert overview["assets"] == []
    assert overview["as_of"] is None


def test_foreign_websites_cannot_write_or_read(client):
    evil = {"Origin": "https://evil.example"}
    blocked = client.post("/api/watchlist", json={"asset_id": "demo:NRTH"}, headers=evil)
    assert blocked.status_code == 403
    assert client.get("/api/watchlist").json() == []
    assert "access-control-allow-origin" not in client.get("/api/health", headers=evil).headers
    ours = {"Origin": "http://localhost:3000"}
    assert (
        client.get("/api/health", headers=ours).headers["access-control-allow-origin"]
        == ours["Origin"]
    )


def test_unknown_host_is_rejected(client):
    assert client.get("/api/health", headers={"Host": "evil.example"}).status_code == 400


def test_unexpected_errors_reveal_nothing(client, monkeypatch):
    def explode(*_args):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(client.app.state.services.market.__class__, "detail", explode)
    response = client.get("/api/assets/demo:HLIX")
    assert response.status_code == 500
    assert "secret detail" not in response.text
