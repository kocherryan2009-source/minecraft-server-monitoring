import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def make_client(tmp_path):
    """Build a client with its own database; `handler` answers Alpha Vantage requests."""
    clients = []

    def build(handler=None, **overrides) -> TestClient:
        def no_network(request):
            raise AssertionError(f"unexpected request to {request.url.host}")

        settings = Settings(
            _env_file=None,
            **{
                "database_url": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
                "allowed_hosts": "testserver",
                "alpha_vantage_api_key": None,
                "alpha_vantage_min_interval_seconds": 0,
                **overrides,
            },
        )
        http_client = httpx.Client(transport=httpx.MockTransport(handler or no_network))
        client = TestClient(create_app(settings, http_client), raise_server_exceptions=False)
        client.__enter__()
        clients.append(client)
        return client

    yield build
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(make_client):
    return make_client()
