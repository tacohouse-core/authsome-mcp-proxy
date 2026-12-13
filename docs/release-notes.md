# TacoHouse Authsome v0.1.0-taco.1

Initial TacoHouse fork release, based on upstream Authsome 207cfa2 and credited
to Stephan Eberle and contributors under Apache-2.0.

- Adds opt-in OIDC_UPSTREAM_OFFLINE_ACCESS for ChatGPT requests that explicitly
  omit offline_access, preserving downstream identity scope restrictions.
- Retains PKCE, explicit consent, upstream two-factor policy, encrypted state,
  existing token lifetimes and refresh rotation/revocation through FastMCP 4.1.7.
- Adds OAuth regressions and frozen-lock validation, container CI and manual
  versioned GHCR releases. No automatic feature-branch publishing or PyPI uploads.
- Updates vulnerable production dependencies and removes DiskCache/pickle reads
  from desktop token persistence. Desktop users authorize again once. The audit
  blocks pushes, PRs and releases. See the security report for two remaining
  Python 3.10-only DNS advisories and applicability.

Set OIDC_SCOPES="openid profile email" and OIDC_UPSTREAM_OFFLINE_ACCESS=true with
the generic oidc provider. Preserve signing material, the persistent state mount,
all secrets and existing Authelia client security settings. One interactive
ChatGPT reconnect is required after an approved deployment.

Mock verification does not establish real post-expiration renewal. Validate an
ordinary tool call after the initial approximately one-hour access token expires
before claiming the repeated-reconnect problem is fixed. See docs/oauth-refresh.md.
