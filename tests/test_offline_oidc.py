"""Offline tests against the deployed FastMCP implementation; no live credentials."""

import re
import time
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from fastmcp import FastMCP
from fastmcp.server.auth.auth import AccessToken
from fastmcp.server.auth.oauth_proxy.models import ClientCode
from fastmcp.server.auth.oidc_proxy import OIDCProxy
from fastmcp.server.http import create_streamable_http_app
from mcp.server.auth.provider import AuthorizationParams, TokenError
from mcp.shared.auth import OAuthClientInformationFull
from pydantic import AnyUrl

from authsome_mcp_proxy.config import WebConfig
from authsome_mcp_proxy.inbound_auth import build_inbound_auth
from tests.test_inbound_auth_integration import _oidc_configuration

SCOPES = ["openid", "profile", "email"]


@pytest.fixture
def provider(tmp_path, monkeypatch):
    # Never read or mount production state.
    monkeypatch.setenv("FASTMCP_HOME", str(tmp_path))
    from fastmcp import settings

    monkeypatch.setattr(settings, "home", tmp_path)
    with patch.object(
        OIDCProxy, "get_oidc_configuration", return_value=_oidc_configuration()
    ):
        auth = build_inbound_auth(
            WebConfig(
                inbound_auth_provider="oidc",
                proxy_base_url="https://mcp.example.com",
                issuer_url="https://idp.example.com",
                client_id="fixture-idp-client",
                client_secret="synthetic-test-client-secret",
                scopes=" ".join(SCOPES),
                upstream_offline_access=True,
                jwt_signing_key="synthetic-test-signing-material-only",
            )
        )
    auth.set_mcp_path("/mcp")
    return auth


@pytest.fixture
def client():
    return OAuthClientInformationFull(
        client_id="fixture-chatgpt-client",
        redirect_uris=[AnyUrl("https://chatgpt.com/connector/oauth/fixture")],
        grant_types=["authorization_code", "refresh_token"],
        token_endpoint_auth_method="none",
    )


async def issue(provider, client, scopes=SCOPES, include_scope=True):
    now = time.time()
    tokens = {
        "access_token": "synthetic-upstream-access",
        "refresh_token": "synthetic-upstream-refresh",
        "expires_in": 3599,
        "refresh_expires_in": 86400,
    }
    if include_scope:
        tokens["scope"] = " ".join(
            [*SCOPES, "offline_access", "unexpected-api-permission"]
        )
    code = ClientCode(
        code="synthetic-one-time-code",
        client_id=client.client_id,
        redirect_uri=str(client.redirect_uris[0]),
        code_challenge="synthetic-pkce-challenge",
        code_challenge_method="S256",
        scopes=scopes,
        idp_tokens=tokens,
        expires_at=now + 60,
        created_at=now,
    )
    await provider._code_store.put(key=code.code, value=code, ttl=60)
    authorization = await provider.load_authorization_code(client, code.code)
    return await provider.exchange_authorization_code(client, authorization)


async def test_chatgpt_request_retains_consent_and_pkce(provider, client):
    params = AuthorizationParams(
        scopes=SCOPES,
        state="synthetic-state",
        code_challenge="synthetic-client-challenge",
        redirect_uri=client.redirect_uris[0],
        redirect_uri_provided_explicitly=True,
    )
    consent = await provider.authorize(client, params)
    assert urlsplit(consent).path == "/consent"
    txn_id = parse_qs(urlsplit(consent).query)["txn_id"][0]
    txn = await provider._transaction_store.get(key=txn_id)
    assert txn.scopes == SCOPES
    url = provider._build_upstream_authorize_url(txn_id, txn.model_dump())
    upstream = parse_qs(urlsplit(url).query)
    assert upstream["scope"][0].split() == [*SCOPES, "offline_access"]
    assert upstream["code_challenge_method"] == ["S256"]
    assert bool(upstream["code_challenge"][0])
    assert provider.required_scopes == SCOPES


async def test_scope_escalation_is_rejected_before_authorization(provider, client):
    from mcp.server.auth.provider import AuthorizeError

    with pytest.raises(AuthorizeError):
        await provider.authorize(
            client,
            AuthorizationParams(
                scopes=[*SCOPES, "admin"],
                state="synthetic-state",
                code_challenge="synthetic-challenge",
                redirect_uri=client.redirect_uris[0],
                redirect_uri_provided_explicitly=True,
            ),
        )


async def test_callback_without_browser_binding_is_rejected(provider, client):
    await provider.register_client(client)
    app = create_streamable_http_app(
        server=FastMCP(name="offline-fixture"),
        streamable_http_path="/mcp",
        auth=provider,
    )
    consent_url = await provider.authorize(
        client,
        AuthorizationParams(
            scopes=SCOPES,
            state="synthetic-state",
            code_challenge="synthetic-challenge",
            redirect_uri=client.redirect_uris[0],
            redirect_uri_provided_explicitly=True,
        ),
    )
    txn_id = parse_qs(urlsplit(consent_url).query)["txn_id"][0]
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app),
        base_url="https://mcp.example.com",
    ) as browser:
        response = await browser.get(
            "/auth/callback", params={"state": txn_id, "code": "synthetic-code"}
        )
    assert response.status_code == 403


@pytest.mark.parametrize("include_scope", [True, False])
async def test_exchange_issues_bounded_tokens_and_preserves_lifetime(
    provider, client, include_scope
):
    tokens = await issue(provider, client, include_scope=include_scope)
    assert bool(tokens.refresh_token)
    assert tokens.expires_in == 3599
    assert tokens.scope.split() == SCOPES
    assert (
        provider.jwt_issuer.verify_token(
            tokens.access_token, expected_token_use="access"
        )["scope"].split()
        == SCOPES
    )
    assert await provider.load_refresh_token(client, tokens.refresh_token) is not None
    assert (
        await provider.load_authorization_code(client, "synthetic-one-time-code")
        is None
    )


async def test_refresh_rotates_both_tokens_and_rejects_reuse(provider, client):
    first = await issue(provider, client)
    old = await provider.load_refresh_token(client, first.refresh_token)
    upstream = AsyncMock()
    upstream.refresh_token.return_value = {
        "access_token": "synthetic-rotated-access",
        "refresh_token": "synthetic-rotated-refresh",
        "scope": "openid profile email offline_access",
        "expires_in": 3599,
        "refresh_expires_in": 86400,
    }
    manager = MagicMock()
    manager.__aenter__ = AsyncMock(return_value=upstream)
    manager.__aexit__ = AsyncMock(return_value=False)
    with patch.object(provider, "_upstream_oauth_client", return_value=manager):
        second = await provider.exchange_refresh_token(client, old, SCOPES)
    assert second.expires_in == 3599
    assert second.scope.split() == SCOPES
    assert bool(second.refresh_token) and second.refresh_token != first.refresh_token
    assert await provider.load_refresh_token(client, first.refresh_token) is None
    assert await provider.load_refresh_token(client, second.refresh_token) is not None
    assert "offline_access" in upstream.refresh_token.call_args.kwargs["scope"].split()
    with pytest.raises(TokenError):
        await provider.exchange_refresh_token(client, old, SCOPES)


async def test_downstream_subset_and_validation_cannot_gain_idp_scopes(
    provider, client
):
    tokens = await issue(provider, client, scopes=["openid"])
    assert tokens.scope == "openid"
    provider._token_validator.verify_token = AsyncMock(
        return_value=AccessToken(
            token="synthetic-upstream-access",
            client_id="fixture-idp-client",
            scopes=[*SCOPES, "offline_access", "admin"],
            expires_at=int(time.time()) + 3599,
        )
    )
    validated = await provider.load_access_token(tokens.access_token)
    assert validated is not None
    assert validated.scopes == ["openid"]
    refresh = await provider.load_refresh_token(client, tokens.refresh_token)
    with pytest.raises(TokenError):
        await provider.exchange_refresh_token(client, refresh, ["openid", "admin"])


async def test_rejected_upstream_refresh_requires_reauthorization(provider, client):
    from authlib.integrations.base_client.errors import OAuthError

    tokens = await issue(provider, client)
    refresh = await provider.load_refresh_token(client, tokens.refresh_token)
    upstream = AsyncMock()
    upstream.refresh_token.side_effect = OAuthError(error="invalid_grant")
    manager = MagicMock()
    manager.__aenter__ = AsyncMock(return_value=upstream)
    manager.__aexit__ = AsyncMock(return_value=False)
    with (
        patch.object(provider, "_upstream_oauth_client", return_value=manager),
        pytest.raises(TokenError),
    ):
        await provider.exchange_refresh_token(client, refresh, SCOPES)


async def test_browser_consent_callback_and_mock_code_exchange(provider, client):
    await provider.register_client(client)
    app = create_streamable_http_app(
        server=FastMCP(name="offline-fixture"),
        streamable_http_path="/mcp",
        auth=provider,
    )
    params = AuthorizationParams(
        scopes=SCOPES,
        state="synthetic-client-state",
        code_challenge="synthetic-client-pkce",
        redirect_uri=client.redirect_uris[0],
        redirect_uri_provided_explicitly=True,
    )
    consent_url = await provider.authorize(client, params)
    upstream = AsyncMock()
    upstream.fetch_token.return_value = {
        "access_token": "synthetic-callback-access",
        "refresh_token": "synthetic-callback-refresh",
        "scope": "openid profile email offline_access",
        "expires_in": 3599,
    }
    manager = MagicMock()
    manager.__aenter__ = AsyncMock(return_value=upstream)
    manager.__aexit__ = AsyncMock(return_value=False)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app),
        base_url="https://mcp.example.com",
    ) as browser:
        page = await browser.get(consent_url)
        assert page.status_code == 200
        csrf = re.search(r'name="csrf_token"\s+value="([^"]+)"', page.text)
        assert csrf is not None
        txn_id = parse_qs(urlsplit(consent_url).query)["txn_id"][0]
        approved = await browser.post(
            "/consent",
            data={
                "txn_id": txn_id,
                "csrf_token": csrf.group(1),
                "action": "approve",
            },
        )
        assert approved.status_code == 302
        assert (
            "offline_access"
            in parse_qs(urlsplit(approved.headers["location"]).query)["scope"][
                0
            ].split()
        )
        with patch.object(provider, "_upstream_oauth_client", return_value=manager):
            callback = await browser.get(
                "/auth/callback", params={"state": txn_id, "code": "synthetic-idp-code"}
            )
        assert callback.status_code == 302
        assert bool(upstream.fetch_token.call_args.kwargs.get("code_verifier"))
        code = parse_qs(urlsplit(callback.headers["location"]).query)["code"][0]
        authorization = await provider.load_authorization_code(client, code)
        tokens = await provider.exchange_authorization_code(client, authorization)
        assert bool(tokens.refresh_token)
        assert tokens.scope.split() == SCOPES
        assert tokens.expires_in == 3599


async def test_encrypted_state_survives_provider_recreation(provider, client, tmp_path):
    tokens = await issue(provider, client)
    # Scan the serialized state without printing credentials (synthetic or real).
    files = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert files
    contents = b"".join(p.read_bytes() for p in files)
    assert b"synthetic-upstream-access" not in contents
    assert b"synthetic-upstream-refresh" not in contents
    assert tokens.refresh_token.encode() not in contents
    with patch.object(
        OIDCProxy, "get_oidc_configuration", return_value=_oidc_configuration()
    ):
        recreated = build_inbound_auth(
            WebConfig(
                inbound_auth_provider="oidc",
                proxy_base_url="https://mcp.example.com",
                issuer_url="https://idp.example.com",
                client_id="fixture-idp-client",
                client_secret="synthetic-test-client-secret",
                scopes=" ".join(SCOPES),
                upstream_offline_access=True,
                jwt_signing_key="synthetic-test-signing-material-only",
            )
        )
    recreated.set_mcp_path("/mcp")
    assert isinstance(recreated, OIDCProxy)
    assert await recreated.load_refresh_token(client, tokens.refresh_token) is not None
    claims = recreated.jwt_issuer.verify_token(
        tokens.refresh_token, expected_token_use="refresh"
    )
    mapping = await recreated._jti_mapping_store.get(key=claims["jti"])
    assert mapping is not None
    upstream = await recreated._upstream_token_store.get(key=mapping.upstream_token_id)
    assert upstream is not None
    assert bool(upstream.refresh_token)


async def test_revocation_invalidates_downstream_and_revokes_upstream(provider, client):
    tokens = await issue(provider, client)
    refresh = await provider.load_refresh_token(client, tokens.refresh_token)
    provider._upstream_revocation_endpoint = "https://idp.example.com/revoke"
    http = AsyncMock()
    http_manager = MagicMock()
    http_manager.__aenter__ = AsyncMock(return_value=http)
    http_manager.__aexit__ = AsyncMock(return_value=False)
    oauth = MagicMock()
    oauth.client_secret = "synthetic-client-secret"
    oauth_manager = MagicMock()
    oauth_manager.__aenter__ = AsyncMock(return_value=oauth)
    oauth_manager.__aexit__ = AsyncMock(return_value=False)
    with (
        patch(
            "fastmcp.server.auth.oauth_proxy.proxy.httpx2.AsyncClient",
            return_value=http_manager,
        ),
        patch.object(provider, "_upstream_oauth_client", return_value=oauth_manager),
    ):
        await provider.revoke_token(refresh)
    assert http.post.called
    assert http.post.call_args.kwargs["data"]["token"] != tokens.refresh_token
    assert await provider.load_refresh_token(client, tokens.refresh_token) is None


def test_unsupported_provider_fails_closed():
    with pytest.raises(ValueError, match="only oidc"):
        build_inbound_auth(
            WebConfig(
                inbound_auth_provider="keycloak",
                proxy_base_url="https://mcp.example.com",
                issuer_url="https://idp.example.com",
                upstream_offline_access=True,
            )
        )


@pytest.mark.parametrize("enabled", [True, False])
def test_cli_and_environment_wiring(monkeypatch, enabled):
    from authsome_mcp_proxy.__main__ import build_proxy_config, cli

    monkeypatch.setenv("OIDC_UPSTREAM_OFFLINE_ACCESS", str(enabled).lower())
    monkeypatch.setattr(
        "sys.argv",
        [
            "authsome-mcp-proxy",
            "http://upstream.example.com/mcp",
            "--transport",
            "http",
            "--inbound-auth-provider",
            "oidc",
            "--proxy-base-url",
            "https://mcp.example.com",
            "--oidc-issuer-url",
            "https://idp.example.com",
            "--oidc-client-id",
            "fixture",
        ],
    )
    config = build_proxy_config(cli())
    assert isinstance(config, WebConfig)
    assert config.upstream_offline_access is enabled


async def test_expired_credentials_are_rejected(provider, client):
    from mcp.server.auth.provider import RefreshToken

    expired_access = provider.jwt_issuer.issue_access_token(
        client_id=client.client_id,
        scopes=SCOPES,
        jti="expired-fixture",
        expires_in=-60,
    )
    assert await provider.load_access_token(expired_access) is None
    expired_refresh = provider.jwt_issuer.issue_refresh_token(
        client_id=client.client_id,
        scopes=SCOPES,
        jti="expired-fixture",
        expires_in=-60,
    )
    with pytest.raises(TokenError):
        await provider.exchange_refresh_token(
            client,
            RefreshToken(
                token=expired_refresh,
                client_id=client.client_id,
                scopes=SCOPES,
                expires_at=int(time.time()) - 60,
            ),
            SCOPES,
        )


def test_disabled_option_uses_unmodified_oidc_provider(tmp_path, monkeypatch):
    from fastmcp import settings

    from authsome_mcp_proxy.offline_oidc import OfflineOIDCProxy

    monkeypatch.setattr(settings, "home", tmp_path)
    with patch.object(
        OIDCProxy, "get_oidc_configuration", return_value=_oidc_configuration()
    ):
        auth = build_inbound_auth(
            WebConfig(
                inbound_auth_provider="oidc",
                proxy_base_url="https://mcp.example.com",
                issuer_url="https://idp.example.com",
                client_id="fixture-client",
                client_secret="synthetic-test-secret",
                scopes=" ".join(SCOPES),
            )
        )
    assert isinstance(auth, OIDCProxy) and not isinstance(auth, OfflineOIDCProxy)
    query = parse_qs(
        urlsplit(
            auth._build_upstream_authorize_url(
                "fixture",
                {"scopes": SCOPES},
            )
        ).query
    )
    assert query["scope"][0].split() == SCOPES
