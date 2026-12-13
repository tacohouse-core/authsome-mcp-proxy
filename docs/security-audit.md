# Dependency security review — December 13, 2026

The frozen **production Python 3.13 audit is clean**, with no ignored advisories.
Python 3.10 retains two dnspython findings with no supported fixed release; its
limited applicability justification is below. Not every supported interpreter
has a clean raw audit.

## Original findings

The [original CI audit](https://github.com/tacohouse-core/authsome-mcp-proxy/actions/runs/49145094092/job/151178793790)
reported 41 rows in nine packages. Deduplication by package/advisory ID leaves
**32 advisory IDs**. Nine rows repeated IDs: cryptography (three), DiskCache
(one), python-multipart (three), Starlette (two). The prior report attributed
these to environment markers; the actual log does not establish that cause.
Two PyJWT empty-JWK-key reports also overlap in behavior without shared alias
metadata. Counts are not counts of independently reachable exploits.

Advisory links below provide aliases, affected ranges and fix references.
PyPI release metadata and uv resolution were checked for compatibility. A package
scanner does not establish application reachability or scan the base OS image.

## Exact dependency changes and compatibility

| Package | Original | New locked version / disposition | Compatibility |
|---|---|---|---|
| anyio | 4.13.0 | 4.14.2 | Python >=3.10; within existing FastMCP/MCP constraints |
| cryptography | 48.0.0 | 50.0.0 | Python >=3.9; 50 is necessary for the PKCS#7 fix |
| diskcache | 5.6.3 | Removed; no published fixed release | Desktop uses existing FileTreeStore instead |
| dnspython | 2.8.0 | 2.9.2 on >=3.11; 2.8.0 on 3.10 | Fixed release requires Python >=3.11 |
| opentelemetry-api | 1.42.1 | 1.45.2 | Python >=3.10; satisfies MCP/FastMCP >=1.28.0 |
| pydantic-settings | 2.14.1 | 2.14.2 | Python >=3.10; retains Pydantic 2.13.4 |
| pyjwt | 2.13.0 | 2.15.0 | Python >=3.9; satisfies MCP >=2.10.1 |
| python-multipart | 0.0.29 | 0.0.31 | Python >=3.10; within existing constraints |
| starlette | 1.1.0 | 1.3.1 | Python >=3.10; satisfies FastMCP >=1.0.1 |

FastMCP and fastmcp-slim remain **4.1.7**, fastmcp-seaworthy **0.3.0**, MCP
**2.3.0**, and py-key-value-aio **0.4.6**. No other packages were upgraded.
Removing the disk extra also removes pathvalidate 3.3.1. Lock format/marker
normalization comes from uv, not further package changes. Security floors are uv
constraints for frozen fork builds, not a guarantee about unlocked PyPI installs.

## Distinct advisory inventory

The minimum fixed versions below come from the advisory records and original
scanner output. The new lock satisfies the entire set on Python 3.13. An absent
fixed event is called out rather than interpreted as proof of remediation.

| Advisory | Affected functionality | Minimum fix / disposition |
|---|---|---|
| [PYSEC-2026-4025](https://osv.dev/vulnerability/PYSEC-2026-4025) | AnyIO: TLSStream IDNA 2003 host name encoding enables potential TLS certificate spoofing | 4.14.2 |
| [PYSEC-2026-4024](https://osv.dev/vulnerability/PYSEC-2026-4024) | AnyIO process-pool workers can block indefinitely on undrained stderr | 4.14.2 |
| [PYSEC-2026-3554](https://osv.dev/vulnerability/PYSEC-2026-3554) | python-cryptography verifier accepts wildcard DNS names allowing escape from permittedSubtrees | 49.0.0 |
| [PYSEC-2026-3552](https://osv.dev/vulnerability/PYSEC-2026-3552) | cryptography: PKCS#7 EnvelopedData decryption exposes a Bleichenbacher oracle through distinguishable errors and timing | 50.0.0 |
| [PYSEC-2026-3553](https://osv.dev/vulnerability/PYSEC-2026-3553) | python-cryptography: Duplicate self-signed intermediates can cause exponential path-building | 49.0.0 |
| [GHSA-537c-gmf6-5ccf](https://osv.dev/vulnerability/GHSA-537c-gmf6-5ccf) | Vulnerable OpenSSL included in cryptography wheels | 48.0.1 |
| [PYSEC-2026-2447](https://osv.dev/vulnerability/PYSEC-2026-2447) | DiskCache has unsafe pickle deserialization | No published fix; dependency removed |
| [CVE-2026-114605](https://osv.dev/vulnerability/CVE-2026-114605) | dnspython dns.name.from_wire_parser() excessive CPU use | 2.9.0 |
| [CVE-2026-128089](https://osv.dev/vulnerability/CVE-2026-128089) | dnspython excessive memory and CPU use | 2.9.2 |
| [CVE-2026-114603](https://osv.dev/vulnerability/CVE-2026-114603) | OpenTelemetry Python: Unbounded tracestate parsing in opentelemetry-api | 1.45.1 |
| [CVE-2026-126360](https://osv.dev/vulnerability/CVE-2026-126360) | OpenTelemetry Python: Denial of service through quadratic-time traceparent parsing in opentelemetry-api | 1.45.2 |
| [CVE-2026-58203](https://osv.dev/vulnerability/CVE-2026-58203) | NestedSecretsSettingsSource follows symlinks outside secrets_dir, enabling local file read and bypassing secrets_dir_max_size | 2.14.2 |
| [PYSEC-2026-4145](https://osv.dev/vulnerability/PYSEC-2026-4145) | PyJWT: Asymmetric-PEM detection bypass: whitespace/line-ending-mutated public keys skip the HS/asymmetric confusion guard | 2.14.0 |
| [PYSEC-2026-4146](https://osv.dev/vulnerability/PYSEC-2026-4146) | PyJWT.decode() reintroduces options-dict mutation, enabling silent claim-verification bypass on dict reuse | No fixed event; copying fix present in 2.14.0 wheel; 2.15.0 regression-tested |
| [PYSEC-2026-4149](https://osv.dev/vulnerability/PYSEC-2026-4149) | PyJWT: Public keys in DER form are accepted as HMAC secrets, bypassing the CVE-2022-29217 guard | 2.14.0 |
| [PYSEC-2026-4152](https://osv.dev/vulnerability/PYSEC-2026-4152) | PyJWT: Malformed RSA JWK aborts parsing of an entire JWK Set | 2.14.0 |
| [PYSEC-2026-4144](https://osv.dev/vulnerability/PYSEC-2026-4144) | PyJWT: PyJWKClient follows redirects when fetching JWKS | 2.14.0 |
| [PYSEC-2026-4143](https://osv.dev/vulnerability/PYSEC-2026-4143) | PyJWT: PyJWK accepts empty HMAC keys, bypassing PyJWT's empty-key validation | 2.14.0 |
| [PYSEC-2026-4148](https://osv.dev/vulnerability/PYSEC-2026-4148) | PyJWT: ReDoS vulnerability when calling the `is_pem_format` function. | 2.14.0 |
| [PYSEC-2026-4140](https://osv.dev/vulnerability/PYSEC-2026-4140) | PyJWT: PyJWKClient still amplifies unauthenticated JWKS fetches on unknown kid values (incomplete fix of CVE-2026-48524) | 2.14.0 |
| [PYSEC-2026-4141](https://osv.dev/vulnerability/PYSEC-2026-4141) | PyJWT: Unauthenticated RecursionError DoS in pre-verification payload parse (PyJWKClient.get_signing_key_from_jwt / verify_signature=False) | 2.15.0 |
| [PYSEC-2026-4147](https://osv.dev/vulnerability/PYSEC-2026-4147) | PyJWT: Non-canonical signature segments enable raw-token revocation bypass | 2.14.0 |
| [PYSEC-2026-4151](https://osv.dev/vulnerability/PYSEC-2026-4151) | PyJWT accepts public JWK containers as HMAC secrets | 2.14.0 |
| [PYSEC-2026-4150](https://osv.dev/vulnerability/PYSEC-2026-4150) | PyJWT BOM Bypass | 2.14.0 |
| [PYSEC-2026-4142](https://osv.dev/vulnerability/PYSEC-2026-4142) | PyJWT: Uncaught RecursionError in jwt.decode() on deeply nested token header | 2.14.0 |
| [PYSEC-2026-4183](https://osv.dev/vulnerability/PYSEC-2026-4183) | Inconsistent private OKP JWK components can undermine sender-constrained identity | 2.15.0 |
| [GHSA-pxh4-856f-4h89](https://osv.dev/vulnerability/GHSA-pxh4-856f-4h89) | PyJWT: HS256/384/512 verify accepts empty HMAC key via oct JWK (PyJWK/PyJWKClient) enabling token forgery | 2.14.0 |
| [PYSEC-2026-3040](https://osv.dev/vulnerability/PYSEC-2026-3040) | python-multipart: Negative Content-Length in parse_form buffers the entire body in memory | 0.0.31 |
| [PYSEC-2026-3036](https://osv.dev/vulnerability/PYSEC-2026-3036) | python-multipart: Quadratic-time querystring parsing with semicolon separators causes CPU denial of service | 0.0.30 |
| [PYSEC-2026-3037](https://osv.dev/vulnerability/PYSEC-2026-3037) | python-multipart: Semicolon treated as querystring field separator enables parameter smuggling | 0.0.30 |
| [PYSEC-2026-249](https://osv.dev/vulnerability/PYSEC-2026-249) | Urlencoded forms ignore configured size/field limits | 1.3.1 |
| [PYSEC-2026-248](https://osv.dev/vulnerability/PYSEC-2026-248) | Malformed ASGI path can alter reconstructed URL authority | 1.3.0 |

## Applicability to Authsome

- **AnyIO:** internationalized-hostname TLS handling can matter for configurable
  HTTPS destinations. No Authsome process-pool worker path was found; the stderr
  deadlock is theoretical here. Both are fixed by the same compatible update.
- **cryptography:** Authsome does not directly use the affected X.509 verification
  or PKCS#7/S/MIME decryption APIs. The bundled-OpenSSL advisory applies to wheels.
  Upgrade to the minimum version covering all findings, despite its major number.
  JWT signatures and Fernet-backed OAuth state must remain compatible.
- **DiskCache:** used only for desktop token persistence, not web OAuth state.
  An attacker able to write the cache could trigger unsafe pickle reads. PyPI's
  latest is still 5.6.3; 5.6.4 is not published. Removing this path is preferable
  to accepting the local-code-execution risk or adding a custom serializer.
- **dnspython:** comes from `pydantic[email] -> email-validator`. Authsome has no
  DNS wire/zone-file parsing or deliverability API. Pydantic disables DNS checks;
  normal HTTP hostname resolution uses the OS resolver, not dnspython. See below.
- **OpenTelemetry:** FastMCP/MCP use these APIs even without a tracing SDK. Header
  parsing and MCP metadata propagation make the availability risks relevant;
  newline-preserving metadata can differ from ordinary HTTP headers.
- **pydantic-settings:** no Authsome NestedSecretsSettingsSource configuration was
  found. The symlink issue requires a writable/shared nested-secrets directory;
  apply the compatible patch defensively.
- **PyJWT:** verification, malformed-input availability, JWKS retrieval and claim
  checks are authentication boundaries. Algorithm confusion depends on allowing
  asymmetric key material as an HMAC secret; empty-key attacks require bad JWK
  material. Do not waive these based solely on current configuration. Raw-token
  revocation bypass is less applicable because FastMCP maps JWT IDs. Private OKP
  JWK proof import is not an Authsome feature. Update the complete library and
  retain all OAuth regressions. Empty-key reports overlap but have separate IDs.
- **python-multipart:** OAuth/consent forms expose urlencoded parsing, so parser
  differences and CPU exhaustion matter. Negative Content-Length affects the
  direct parse_form helper; Starlette uses streaming parsers instead. Fix all.
- **Starlette:** form limits matter at public OAuth endpoints. Invalid ASGI paths
  normally require unusual server/middleware behavior, but reconstructed gateway
  URLs are sensitive. Apply both fixes rather than rely on proxy normalization.

## No-fix handling and remaining risk

**Desktop cache migration:** use the already-installed FileTreeStore JSON backend
under `tokens-json`, a private directory, with sanitized URL keys. Never load or
convert the old SQLite/pickle cache. Desktop users authorize again once; old
cache files remain untouched for operator-controlled removal. Web-mode encrypted
state, keys and grants do not change. The desktop store remains local credential
storage, not a newly encrypted vault: protect the host account and cache folder.
FileTreeStore supports a single writer per key; concurrent multi-process desktop
writes are not guaranteed. The regression checks restart, clearing, permissions
and absence of pickle reads while leaving a legacy cache present.

**PyJWT options mutation (PYSEC-2026-4146):** the original record lists
`last_affected: 2.13.0` without a fixed event. A clean scanner alone cannot prove
this is fixed. The new regression performs unverified decoding, verifies the
caller's options were not mutated, and proves a subsequent verified decode
rejects an expired token. This passes with 2.15.0. Inspection of the published
2.14.0 wheel also confirms `_merge_options` copies the input with `dict(options)`.
No advisory ignore is needed.

**Python 3.10 applicability exception, for review:** no supported dnspython
release fixes the two findings on 3.10: both 2.9.0 and 2.9.2 require >=3.11.
Removing it would mean replacing FastMCP's Pydantic email dependency; bypassing
Python requirements or patching DNS internals is inappropriate. Retain 2.8.0 only
on 3.10, with no untrusted DNS parser call path. A regression fails if Pydantic
email validation calls the deliverability function. This is a narrow reachability
justification for the locked Authsome application, not a claim that 2.8.0 is fixed
or safe for general DNS use.

Re-review by **January 13, 2027**, or immediately on FastMCP/Pydantic/email-validator
updates, a new DNS feature, or a supported backport. The raw 3.10 audit still fails
and is reported, not suppressed. A requirement for a clean raw audit on every
supported interpreter needs a separately approved Python >=3.11 minimum or a
maintained upstream backport. The production image is Python 3.13 and contains
fixed dnspython 2.9.2; this exception does not waive a production audit finding.

## Reproduction, results and release gate

Use the exact CI/release command with Python 3.13:

```sh
uv export --frozen --no-default-groups --all-extras --no-emit-project \
  --format requirements-txt --output-file /tmp/requirements.txt
uvx pip-audit --no-deps --disable-pip -r /tmp/requirements.txt
```

Result: **No known vulnerabilities found**, exit 0. Under Python 3.10, the same
export/scan reports only dnspython 2.8.0's two advisories, exit 1. pip-audit evaluates
markers using its interpreter; exporting under 3.10 but running the scanner under
3.13 does not test the 3.10 environment. Original duplicate rows were not evidence
of independent vulnerabilities or a reason to disable marker-aware scanning.

All **347 tests passed on Python 3.10 and 3.13**, including 16 offline-OIDC cases
covering scope isolation, PKCE, consent, refresh issuance/rotation/reuse, expired
and revoked credentials, and encrypted restart persistence. Added regressions
cover the JWT options/empty-key boundaries, email/DNS reachability and the desktop
JSON cache. Ruff formatting/lint, ty, deptry and frozen lock consistency passed.
Container checks are recorded in validation notes and the PR.

The production audit now blocks **pushes, PRs and manual releases**. Development
continue-on-error was removed. There are no ignored IDs, blanket ignores,
requirements overrides or audit-command exceptions. The gate must continue to
fail on new production advisories or scanner errors. Publication still requires
separate authorization. No production setting changed. Real ChatGPT renewal after
access expiry remains unverified until an approved deployment and live test.
