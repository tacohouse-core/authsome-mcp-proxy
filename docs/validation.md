# Validation notes

The prior 303-test result belongs to the old review baseline. The first frozen
test run on this fork's current main plus the imported implementation passed 340
tests. The initial integration exposed an imported-test import-order issue and
missing type narrowing; these are corrected as part of integration rather than
weakening checks. Final results are recorded in the PR and implementation report.

Final local checks on Python 3.13: **343 tests passed**, including 16 OAuth
regression cases; total measured coverage 88%. Ruff formatting/lint, ty, deptry,
uv lock --check, actionlint and git diff --check passed. The dependency graph
versions were not upgraded; uv.lock only changes the declared FastMCP minimum
to 4.1.7, matching the already locked and tested implementation.

The linux/amd64 production build passed with package version 0.1.0+taco.1 and
container release version v0.1.0-taco.1. Disposable image checks confirmed UID 1001,
writable OAuth state, FastMCP 4.1.7, and absence of pytest/Ruff in the runtime.
The CLI help smoke test also passed. No production mount or credentials were used.

The frozen production dependency audit still reports 41 advisory entries across
nine packages after omitting test/dev groups; see [the blocking security
report](security-audit.md). Initial [remote CI](https://github.com/tacohouse-core/authsome-mcp-proxy/actions/runs/49145094092)
also passed static checks, the full suite on Python 3.10 and 3.13, and the Docker
build. Its advisory audit job failed with the same documented findings.

## Previously reported unrelated lint findings

The old review reported BLE001 on the upstream CLI exception handler and SIM102
on the upstream static-auth validation branch. Those rule families are not
enabled by this project's committed Ruff configuration (E/F defaults plus I/UP).
The current frozen-lock run reported neither finding; no unrelated exception
handling or static-auth logic has been changed to satisfy them. Their underlying
code remains upstream behavior. The import-order error in the imported OAuth
test is in scope and was fixed using the project's locked Ruff tool.

## Release checks and limits

CI uses frozen dependency installation and the existing Ruff, ty and deptry
toolchain. A transient pip-audit scans exported frozen production dependencies;
it is advisory on development CI and blocking in the manual release workflow.
An advisory development result is not a security waiver for release. No unrelated
dependency upgrades should be bundled merely to suppress audit output.

Local Docker tests/builds use disposable state and synthetic credentials only.
The production container build and image smoke checks do not prove that a real
ChatGPT session renews after access expiry. That needs an approved deployment,
one reconnect and an actual post-expiration read-tool call. Production Authelia
two-factor/consent settings have not been modified and cannot be proved by mocks.
