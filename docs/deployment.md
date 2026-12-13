# TacoHouse image deployment and rollback

The planned first container release is
`ghcr.io/tacohouse-core/authsome-mcp-proxy:v0.1.0-taco.1`. It is not published by
preparing this branch. Host architecture is linux/amd64; CI and release build
that architecture. Upstream Apache-2.0 licensing and attribution are retained.

## Build and release preparation

Local validation: `uv sync --frozen`, `uv run --frozen pytest`,
`uv run --frozen ruff format --check src tests`, `uv run --frozen ruff check src tests`,
`uv run --frozen ty check`, `uv run --frozen deptry src`, and
`docker build --target production -t authsome-taco:review .`.

No fork workflow publishes PyPI packages. CI pushes no images. Release has only
a workflow_dispatch trigger on main, validates an already-existing approved
tag/commit, reruns CI with the dependency audit blocking, and uses the ephemeral
GITHUB_TOKEN to publish the versioned image and create a GitHub prerelease.
Configure the GitHub `release` environment with required reviewers before use;
the workflow's environment declaration alone cannot enforce reviewer approval.
No long-lived GHCR credentials or automatic tag creation are configured.

Container SemVer `v0.1.0-taco.1` maps to PEP440 package metadata `0.1.0+taco.1`.
The Docker builder uses UV_DYNAMIC_VERSIONING_BYPASS so upstream tags and Python
metadata need not be rewritten. Default local/CI builds use 0.1.0.dev0+taco.
TACO_RELEASE_VERSION and the OCI version label identify the container release.

After review and explicit merge/release authorization:

1. Merge within the TacoHouse fork only, with required CI passing. The production
   audit blocks development and release CI. Review the documented Python 3.10
   applicability exception; the Docker image uses Python 3.13. Do not silently
   update the frozen dependency graph.
2. Separately authorize and create the annotated v0.1.0-taco.1 tag at the approved
   full main SHA, then push that tag. A tag push does not publish anything.
3. Manually dispatch `Release TacoHouse image (manual)` from main, passing that
   version and full SHA. Obtain environment approval. Existing image/release
   names are refused rather than overwritten.
4. Inspect the published manifest, provenance/SBOM, release digest attachment
   and package version. Pin the actual registry digest in production. Do not use
   a local Docker image/config ID as the registry manifest digest.

## Existing production topology (do not edit during development)

Portainer Edge Stack 78, authsome_mcp, tracks the authoritative Git source
`tacohouse-core/compose_git`, main, `authsome-compose.yml`. SWAG serves
https://squarecows.tacohouse.us/mcp and the existing OIDC callback. Authsome,
Authelia, gitea-mcp, Forgejo and SWAG already use network_6. The change needs no
reverse-proxy path, IdP policy, port, network, or backend restart.

Required configuration retains the existing public URL, IdP issuer/client,
OIDC_CLIENT_SECRET, JWT_SIGNING_KEY, outbound backend header/credential, transport,
listen address and all current secrets references. Add only the upstream offline
option while leaving OIDC_SCOPES as identity scopes. Authelia's existing client
must allow offline_access and refresh grants with explicit consent and two_factor.

The current host bind mount `/home/thatoneguy99/.docker/authsome` must continue
to mount `/app/.local/share/fastmcp`. Preserve its content, ownership, and current
signing material exactly. The runtime UID/GID remains 1001. Back up state and
signing material together through the existing encrypted secret/backup process.
Never mount a fresh empty directory over production state during migration.

The proposed source diff is [production-compose.patch](production-compose.patch).
It is a review artifact and has not been applied to compose_git. After publishing
and verification, replace the version tag with its real `tag@sha256:digest` form.
There is no digest available for an unpublished release.

Only after explicit deployment approval, update the authoritative Git source and
redeploy Authsome through Portainer. Do not edit generated /tmp/edge_stacks files.
Reconnect ChatGPT once and follow [post-expiration verification](oauth-refresh.md).

## Rollback

Record the previous running image manifest and source definition before cutover.
If rollback is approved, restore that image/configuration in the authoritative
Git source and redeploy Authsome only, retaining the same state mount and signing
key. Preserve post-upgrade state for diagnosis; do not restore a stale rotating
token snapshot over live state. Reauthorization may be required, and the previous
missing-refresh behavior will return. Never rotate production keys, delete state,
or restart other authentication/backend services as part of routine rollback.
