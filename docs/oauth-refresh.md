# ChatGPT offline access and refresh

ChatGPT was observed explicitly requesting `openid profile email`. FastMCP's
ordinary OIDCProxy uses that list instead of configured defaults. Authelia then
returns an approximately one-hour access token without a refresh token; FastMCP
cannot issue a downstream refresh credential. Adding offline_access to the
ordinary OIDC_SCOPES alone is insufficient for that observed request.

## Configuration

```yaml
INBOUND_AUTH_PROVIDER: oidc
OIDC_SCOPES: "openid profile email"
OIDC_UPSTREAM_OFFLINE_ACCESS: "true"
```

The option defaults off. Other providers reject it rather than silently ignoring
it. It requires a nonempty configured downstream scope set without offline_access.
Upstream authorization requests the configured set plus offline_access, using
OIDCProxy's supported extra_authorize_params. Authelia must permit the offline
scope, authorization_code and refresh_token grants, S256 PKCE and explicit
consent. Its existing two-factor policy must remain in place.

Downstream scopes remain the client grant. Context-local scope translation
intersects IdP responses with that grant on code and refresh exchanges, and
validated requests are bounded by the signed downstream access-token scope.
Refresh requests cannot widen the client grant. FastMCP's documented provider
scope hooks and public methods are extended; no library globals are patched.

## Tokens, state and revocation

An upstream refresh credential causes FastMCP to issue its own downstream refresh
credential. The credentials are distinct. FastMCP retains encrypted upstream
token state and keyed/hashed downstream refresh metadata in the persistent state
store; the OAuth client holds its issued credential. We cannot inspect ChatGPT's
own credential storage. Refresh rotates credentials and invalidates previous
downstream mappings. Upstream rejection returns invalid_grant. Existing JWT
validation, consent binding/CSRF, PKCE, revocation and lifetimes remain delegated
to FastMCP. No access/refresh lifetime override is introduced.

The new option does not change a static backend credential into per-user Forgejo
authorization. Existing outbound authentication is preserved. Protect both the
state directory and signing material; changing the key makes state unreadable
and disconnects sessions. Plaintext tokens/secrets must never enter logs or Git.

## Verification and remaining limits

Run `uv sync --frozen`, `uv run --frozen pytest`, and static checks from CI. The
OAuth regression suite uses synthetic credentials, mocked IdP exchanges and
isolated temporary storage. It covers the exact client scopes, browser consent,
S256 forwarding, scope bounds, refresh issuance/rotation/reuse, rejection, expiry,
encrypted persistence across provider recreation and default-disabled behavior.
The separate Authelia two-factor policy is a deployment constraint, not something
an offline unit test can prove.

After an approved deployment, reconnect ChatGPT once to obtain a new grant;
existing grants without refresh credentials cannot acquire them retroactively.
Record boolean-only diagnostics for upstream refresh presence, downstream refresh
presence, encrypted-state persistence and unchanged policies. Record whether
access expiry remains in the expected approximately one-hour range. Never record
the token responses, authorization headers, client secrets or token values.

After more than 65 minutes, execute an ordinary Forgejo read tool and verify
successful renewal with no interactive login. Repeat after the next expiry.
Use a separate test grant for reuse/revocation tests so operational users are not
disconnected unnecessarily. Offline/mock test success does not establish that
the real ChatGPT reconnect issue is permanently fixed.
