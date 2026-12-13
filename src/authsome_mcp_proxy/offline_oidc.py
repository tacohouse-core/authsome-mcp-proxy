"""OIDC offline access with a separate, bounded downstream scope set.

Uses OIDCProxy's supported authorization parameters, provider scope hooks and
public OAuth methods. No library mutation or replacement of token storage.
"""

from contextvars import ContextVar

from fastmcp.server.auth.oidc_proxy import OIDCProxy
from mcp.server.auth.provider import AuthorizeError


class OfflineOIDCProxy(OIDCProxy):
    """Request offline access for the gateway, never as an MCP permission."""

    def __init__(self, *, required_scopes: list[str] | None, **kwargs):
        if not required_scopes or "offline_access" in required_scopes:
            raise ValueError(
                "Configure non-empty downstream scopes without offline_access"
            )
        self.downstream_scopes = tuple(dict.fromkeys(required_scopes))
        self._exchange_scopes: ContextVar[tuple[str, ...]] = ContextVar(
            "offline_oidc_exchange_scopes", default=self.downstream_scopes
        )
        super().__init__(
            required_scopes=required_scopes,
            extra_authorize_params={
                "scope": " ".join([*self.downstream_scopes, "offline_access"]),
            },
            **kwargs,
        )

    async def authorize(self, client, params):
        requested = params.scopes or list(self.downstream_scopes)
        if not set(requested).issubset(self.downstream_scopes):
            raise AuthorizeError("invalid_scope", "Scope is not allowed")
        # Base implementation retains consent, browser binding, resource and PKCE.
        return await super().authorize(client, params)

    def _translate_scopes_from_idp(self, scopes: list[str]) -> list[str]:
        allowed = self._exchange_scopes.get()
        return list(dict.fromkeys(s for s in scopes if s in allowed))

    def _prepare_scopes_for_upstream_refresh(self, scopes: list[str]) -> list[str]:
        # Preserve the gateway's offline grant when the IdP rotates credentials.
        return list(dict.fromkeys([*scopes, "offline_access"]))

    async def exchange_authorization_code(self, client, authorization_code):
        context = self._exchange_scopes.set(tuple(authorization_code.scopes))
        try:
            return await super().exchange_authorization_code(client, authorization_code)
        finally:
            self._exchange_scopes.reset(context)

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        # Never allow refresh to broaden the original downstream grant.
        allowed = set(refresh_token.scopes) & set(self.downstream_scopes)
        if not set(scopes).issubset(allowed):
            from mcp.server.auth.provider import TokenError

            raise TokenError("invalid_scope", "Refresh cannot expand scopes")
        context = self._exchange_scopes.set(tuple(scopes))
        try:
            return await super().exchange_refresh_token(client, refresh_token, scopes)
        finally:
            self._exchange_scopes.reset(context)

    async def load_access_token(self, token):
        validated = await super().load_access_token(token)
        if validated is None:
            return None
        claims = self.jwt_issuer.verify_token(token, expected_token_use="access")
        granted = set(claims.get("scope", "").split()) & set(self.downstream_scopes)
        return validated.model_copy(
            update={"scopes": [s for s in validated.scopes if s in granted]}
        )
