# Dependency audit — release blocker

On December 13, 2026, pip-audit of the inherited frozen production dependency
export reported **41 advisory entries in nine packages**. The output includes
duplicate advisory entries across environment markers; this is not a count of
41 independently assessed exploitable issues. The affected locked packages were:

| Package | Locked version |
|---|---|
| anyio | 4.13.0 |
| cryptography | 48.0.0 |
| diskcache | 5.6.3 |
| dnspython | 2.8.0 |
| opentelemetry-api | 1.42.1 |
| pydantic-settings | 2.14.1 |
| pyjwt | 2.13.0 |
| python-multipart | 0.0.29 |
| starlette | 1.1.0 |

No blanket vulnerability ignore or unrelated dependency upgrade was applied.
Review advisory applicability and supported fixes in a separate security change,
including entries with no listed fixed release. Do not publish/deploy this release
until that review is resolved. The manual release workflow enforces a successful
audit; development CI keeps the scanner visible as advisory to allow reviewing
the OAuth changes without hiding this inherited blocker.

Reproduce with the same Python as production:

```sh
uv export --frozen --no-default-groups --all-extras --no-emit-project \
  --format requirements-txt --output-file /tmp/authsome-production-requirements.txt
uvx pip-audit --no-deps --disable-pip -r /tmp/authsome-production-requirements.txt
```

The first scan used --no-dev, which also includes the default test group. The
production Docker build and subsequent exports use --no-default-groups to omit
both development and test groups. The final scan still reports 41 entries in
the same nine packages. No dependency version was upgraded to mask the findings.
This report is scanner evidence, not a complete application security audit.

The [initial fork CI audit job](https://github.com/tacohouse-core/authsome-mcp-proxy/actions/runs/49145094092/job/151178793790)
independently reproduced this result. Its log includes advisory identifiers and
the scanner's suggested fix versions; applicability and remediation still need
review before release.
