# Triage note — securebank-api:hardened-ci

| Finding | Severity | Reachable | Decision |
|---|---|---|---|
| CVE-2026-10001 (openssl) | CRITICAL | No — TLS terminates at ingress | Exception (approved, expires 2027-06-30) |
| CVE-2026-10002 (zlib) | CRITICAL | **Yes** — decompresses request bodies | **Remediate**: bump zlib to 1.3.1 in next build |
| CVE-2026-10003 (libpng) | HIGH | No — no PNG path | Exception (approved, expires 2027-06-30) |
| CVE-2026-10004 (expat) | MEDIUM | Partially — WAF size-limit | Mitigate: track upstream fix, no exception needed |
