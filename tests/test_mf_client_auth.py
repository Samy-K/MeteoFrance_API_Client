from src.mf_client import Client


def test_static_api_token_uses_bearer_authorization_header() -> None:
    client = Client(
        api_key="token-test",
        base_url="https://example.invalid",
    )

    assert client.session.headers.get("Authorization") == "Bearer token-test"
    assert "apikey" not in client.session.headers
