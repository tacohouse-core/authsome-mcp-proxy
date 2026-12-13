# TacoHouse changelog

## v0.1.0-taco.1 — prepared, unreleased

- Import the reviewed generic OIDC offline-access provider and OAuth regression
  tests from the b36d5f8 baseline, integrated onto upstream 207cfa2.
- Add opt-in OIDC_UPSTREAM_OFFLINE_ACCESS without broadening downstream scopes.
- Preserve consent, PKCE, token lifetimes, encrypted persistent state, rotation
  and revocation through FastMCP 4.1.7.
- Add frozen-lock CI, Docker validation and explicit, gated GHCR release workflow.
- Retain Apache-2.0 attribution and document deployment, rollback and upstream sync.
- Remediate production dependency advisories while retaining FastMCP 4.1.7.
  The audit now blocks push, PR and release workflows. Document remaining
  Python 3.10-only DNS advisories and their limited applicability.
- Replace desktop DiskCache/pickle persistence with FileTreeStore JSON storage.
  Existing desktop users authorize again once; web OAuth state is unchanged.

No production deployment or real post-expiration ChatGPT renewal is claimed.
