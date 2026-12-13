# Upstream offline access review

Historical review snapshot from the previous baseline. Current fork instructions
and validation supersede its upstream-contribution/deployment suggestions: see
[OAuth refresh](oauth-refresh.md), [deployment](deployment.md), and
[validation](validation.md). The old 303-test count is not the current result.

Status: local review patch only. No production edits, image publishing, upstream
submission, merge, or deployment is authorized by this work.

## Reproduction and version boundary

Installed Authsome: `0.8.0.post5.dev0+b36d5f8`; installed FastMCP and FastMCP Slim:
`4.1.7`; fastmcp-seaworthy: `0.2.0`. This branch is based on Authsome `b36d5f8`,
matching the installed wrapper rather than silently upgrading it. The committed
`uv.lock` already pins FastMCP/Slim to 4.1.7. Build with `uv sync --frozen` and run
these integration tests on every dependency update. The current upstream main
has newer unrelated changes; rebase and rerun before submitting upstream.

Installed FastMCP source observations:

- `oauth_proxy/proxy.py:1247`: client scopes override required defaults.
- `:947`: upstream authorization normally uses those same scopes.
- `:1385`: IdP-returned scopes drive downstream initial JWT/response scope.
- `:1940`: IdP-returned scopes similarly drive rotated JWT scope.
- `:1704-1765`: documented subclass hooks translate exchange and refresh scopes.
- `:2365-2403`: loading a token returns the validated upstream token/scopes.
- `:603-633`: default file state uses Fernet encryption derived from signing key.
- `:2032-2077`: rotation issues a new refresh token and deletes old mappings.

An extra authorization parameter alone solves the missing upstream request but
does not preserve the downstream scope boundary. The proposed generic OIDC
subclass uses the supported `extra_authorize_params` constructor argument,
documented `_translate_scopes_from_idp` / `_prepare_scopes_for_upstream_refresh`
provider hooks, and public authorize/exchange/load methods. It does not patch
FastMCP internals, replace storage, or override its consent routes.

## Scope and security policy

- Downstream required/advertised scopes remain `openid profile email`.
- Upstream initial authorization requests the configured downstream scope set
  plus `offline_access`. This is an explicit fixed gateway policy, not a general
  mechanism for arbitrary extra API permissions.
- Context-local scope bounds ensure simultaneous code and refresh exchanges do
  not share mutable request scope state.
- IdP-granted scopes are intersected with the individual downstream grant.
  Refresh cannot widen that grant, and validated requests are intersected with
  the signed downstream access-token scope claim.
- IdP scope omission follows the existing fallback behavior; no downstream
  scope is invented from offline access.
- Authelia must retain `authorization_code`, `refresh_token`, `offline_access`,
  `require_pkce: true`, `S256`, `consent_mode: explicit`, and two-factor policy.
- Proxy consent stays enabled, including its CSRF and callback browser binding.
  Authelia presents the additional offline grant at its own consent boundary.
- No lifetime overrides. The tests use `expires_in=3599` and assert that the
  downstream response retains it.
- Upstream token state uses existing encrypted persistent storage. Downstream
  refresh metadata is hashed; its opaque credential is issued to the OAuth
  client. ChatGPT's storage of that credential cannot be audited from here.

## Tests and their limits

Tests run in a disposable copy of the installed container image, with networking
disabled and only this source tree mounted read-only. No production volume,
credentials, or token state is mounted. OAuth fixtures are synthetic.

Coverage includes the exact ChatGPT scope list, consent page and approval,
upstream PKCE/code exchange, downstream token issuance and scope, one-hour
expiry, upstream and downstream rotation, old-token reuse rejection, narrowed
grants, upstream invalid_grant, encrypted disk state and provider recreation,
revocation, and CLI/environment wiring. The upstream server is mocked.

These tests do not establish real Authelia consent, ChatGPT credential retention,
or successful renewal after real access-token expiration.

Final local verification: all **303 tests passed**, including **14 new cases**.
Ruff checks and formatting passed for the new provider and test module. Checking
all touched Python files also reports pre-existing BLE001 and SIM102 findings in
`__main__.py` and `config.py`; those unrelated baseline lines were not changed.
No separate static type-check run or rebuilt production image is claimed.

Reproduce using the installed image ID (local Docker image/config ID, not a
registry manifest digest):

```sh
docker run --rm --user 0 --network none --entrypoint env \
  -e PYTHONPATH=/review/src -v "$PWD:/review:ro" -w /review \
  sha256:e7ce8c20466fbc828363e36e85c3f2e1db2c4a74b8411e73c64fcfbd8c61ba32 \
  -u MCP_PROXY_TRANSPORT -u MCP_PROXY_HOST -u MCP_PROXY_PORT \
  python -m pytest tests -o addopts= -p no:cacheprovider -q --tb=short
```

Run from this checkout. Clearing the image's HTTP-mode defaults restores the
CLI defaults expected by upstream's tests. The container mounts only the review
source tree, never production state, and has no network access.

## Proposed deployment (requires approval)

Authoritative Portainer Edge Stack 78 (`authsome_mcp`) tracks
`https://github.com/tacohouse-core/compose_git`, `refs/heads/main`, entry point
`authsome-compose.yml`, source ID 1. Do not edit `/tmp/edge_stacks` or Portainer's
generated checkout directories.

Proposed Compose diff, to be made only after review and a tested image exists:

```diff
- image: ghcr.io/stephaneberle9/authsome-mcp-proxy:latest
+ image: <reviewed-authsome-image>@sha256:<published-manifest-digest>
  environment:
    OIDC_SCOPES: "openid profile email"
+   OIDC_UPSTREAM_OFFLINE_ACCESS: "true"
```

The image line above is a template, not an available published artifact. Prefer
contributing this opt-in behavior and tests upstream. If an upstream release
cannot be obtained promptly, maintain a small fork pinned to the reviewed source
commit and frozen lockfile, publish under your namespace only after approval,
and pin its real manifest digest in Compose. Do not invent an upstream tag or
build by mutating a running container. Preserve all existing Compose settings,
Infisical references, signing material, volumes, and network/security options.

1. Back up the authoritative stack definition and encrypted state together with
   the signing material using the existing secret-management procedure.
2. Validate the proposed Compose configuration without printing resolved secrets.
3. Deploy only Edge Stack 78's Authsome service; preserve the exact signing key,
   state mount, issuer/client configuration and callback URL.
4. Check discovery still advertises the downstream identity scopes and refresh
   grant, and request a single interactive ChatGPT reconnect.
5. Record boolean-only diagnostics for upstream/downstream refresh issuance,
   encrypted persistence, unchanged policy/PKCE/consent, and access TTL in the
   expected one-hour range. Do not log raw requests or token bodies.
6. After more than 65 minutes, make an ordinary Forgejo MCP request and verify
   successful refresh/rotation without reconnect. Repeat after another expiry.
   Use a separate test authorization for revocation/reuse failure tests.
7. Only then consider the reconnect fix verified. This patch alone is not proof.

Rollback: restore the previous image reference and remove the opt-in setting in
the authoritative Git source; redeploy Authsome only with the same signing key
and state mount. Preserve current encrypted state before any restoration. Expect
the original missing-offline-access behavior to return. Do not restore an older
token-state snapshot over live rotating credentials or delete session state.
