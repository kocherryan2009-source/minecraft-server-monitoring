import logging

import httpx
import pytest

KEY = "TOPSECRETKEY"
IBM = {"symbol": "IBM", "name": "IBM", "asset_class": "stock", "currency": "USD"}


def daily(close="102.0"):
    def bar(close):
        return {
            "1. open": "100.0",
            "2. high": "110.0",
            "3. low": "95.0",
            "4. close": close,
            "5. volume": "5000",
        }

    return {"Time Series (Daily)": {"2026-05-05": bar(close), "2026-05-04": bar("100.0")}}


class FakeApi:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, request):
        self.calls.append(dict(request.url.params))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return (
            response if isinstance(response, httpx.Response) else httpx.Response(200, json=response)
        )


def error_code(response):
    return response.json()["error"]["code"]


def test_without_a_key_it_reports_not_configured(client):
    response = client.get("/api/alpha-vantage/search?q=ibm")
    assert response.status_code == 409
    assert error_code(response) == "provider_not_configured"
    status = client.get("/api/system/status").json()
    assert {p["id"]: p["configured"] for p in status["providers"]}["alphavantage"] is False


def test_added_asset_is_cached_and_labelled(make_client):
    api = FakeApi(daily())
    client = make_client(api, alpha_vantage_api_key=KEY)
    assert client.post("/api/alpha-vantage/assets", json=IBM).status_code == 204
    detail = client.get("/api/assets/alphavantage:IBM").json()
    client.get("/api/assets/alphavantage:IBM/bars")
    client.get("/api/markets/overview")
    assert len(api.calls) == 1
    assert api.calls[0]["outputsize"] == "compact"
    assert detail["last"] == 102
    assert detail["provenance"]["quality"] == "delayed"
    assert detail["provenance"]["adjustment"] == "unadjusted"
    assert detail["provenance"]["as_of"] == "2026-05-05"
    status = client.get("/api/system/status")
    assert status.json()["providers"][2]["requests_used"] == 1
    assert KEY not in status.text


def test_expired_cache_is_refreshed_and_used_when_the_api_fails(make_client):
    api = FakeApi(daily(), daily("105.0"), httpx.ConnectError(f"failed ?apikey={KEY}"))
    client = make_client(api, alpha_vantage_api_key=KEY, alpha_vantage_cache_hours=1e-9)
    client.post("/api/alpha-vantage/assets", json=IBM)
    # Lists only read the cache, even when it is expired.
    assert client.get("/api/assets?source=alphavantage").json()[0]["provenance"]["is_stale"]
    assert len(api.calls) == 1
    assert client.get("/api/assets/alphavantage:IBM").json()["last"] == 105
    fallback = client.get("/api/assets/alphavantage:IBM")
    assert fallback.json()["last"] == 105
    assert fallback.json()["provenance"]["is_stale"]
    assert "could not be reached" in fallback.json()["provenance"]["notes"][0]
    assert KEY not in fallback.text


@pytest.mark.parametrize("field", ["Note", "Information"])
def test_limit_message_starts_a_cooldown(make_client, field):
    api = FakeApi({field: f"Your key {KEY} reached the limit"})
    client = make_client(api, alpha_vantage_api_key=KEY)
    first = client.post("/api/alpha-vantage/assets", json=IBM)
    second = client.post("/api/alpha-vantage/assets", json=IBM)
    assert (first.status_code, second.status_code) == (429, 429)
    assert KEY not in first.text
    assert len(api.calls) == 1


def test_daily_quota_is_enforced_locally(make_client):
    api = FakeApi(daily())
    client = make_client(api, alpha_vantage_api_key=KEY, alpha_vantage_daily_limit=1)
    client.post("/api/alpha-vantage/assets", json=IBM)
    response = client.post("/api/alpha-vantage/assets", json=IBM | {"symbol": "AAPL"})
    assert error_code(response) == "rate_limited"
    assert len(api.calls) == 1


@pytest.mark.parametrize(
    ("answer", "status"),
    [
        ({"Error Message": "Invalid API call"}, 404),
        (httpx.Response(500), 502),
        (httpx.Response(200, text="<html>"), 502),
        ({"Time Series (Daily)": {}}, 502),
        ({"Time Series (Daily)": {"2026-05-05": {"1. open": "x"}}}, 502),
        (daily("500.0"), 422),  # close above the high of the day
    ],
)
def test_bad_answers_never_create_an_asset(make_client, answer, status):
    client = make_client(FakeApi(answer), alpha_vantage_api_key=KEY)
    assert client.post("/api/alpha-vantage/assets", json=IBM).status_code == status
    assert client.get("/api/alpha-vantage/assets").json() == []


def test_search_keeps_supported_types_and_is_cached(make_client):
    def match(symbol, kind):
        return {"1. symbol": symbol, "2. name": symbol, "3. type": kind, "8. currency": "USD"}

    api = FakeApi({"bestMatches": [match("SPY", "ETF"), match("FND", "Mutual Fund")]})
    client = make_client(api, alpha_vantage_api_key=KEY)
    results = client.get("/api/alpha-vantage/search?q=spy").json()
    client.get("/api/alpha-vantage/search?q=SPY")
    assert [(r["symbol"], r["asset_class"]) for r in results] == [("SPY", "etf")]
    assert len(api.calls) == 1


def test_key_never_reaches_the_logs(make_client, caplog):
    caplog.set_level(logging.DEBUG)
    api = FakeApi(httpx.ReadTimeout(f"timeout ?apikey={KEY}"), daily())
    client = make_client(api, alpha_vantage_api_key=KEY)
    client.post("/api/alpha-vantage/assets", json=IBM)
    client.post("/api/alpha-vantage/assets", json=IBM)
    assert KEY not in caplog.text


def test_removing_an_asset_clears_the_watchlist(make_client):
    client = make_client(FakeApi(daily()), alpha_vantage_api_key=KEY)
    client.post("/api/alpha-vantage/assets", json=IBM)
    client.post("/api/watchlist", json={"asset_id": "alphavantage:IBM"})
    assert client.delete("/api/alpha-vantage/assets/IBM").status_code == 204
    assert client.get("/api/watchlist").json() == []
