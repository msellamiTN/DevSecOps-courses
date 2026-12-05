# L03-03 — Dynamic Application Security Testing with OWASP ZAP

**Status: BUILDING** · Suggested duration: 120 minutes.

## Objective

Run a passive baseline assessment against a deliberately vulnerable local API, interpret findings, fix a security header and verify the change.

## Safety contract — mandatory

The only permitted target is the local SecureBank training API started by this lab. Bind the application to `127.0.0.1`. ZAP must run in the same isolated local network or use the documented host gateway. Do not substitute a public URL, client endpoint or production host. Do not run active attack scans unless the instructor explicitly authorizes the isolated disposable target.

## Start the target

```bash
python labs/L03-03-dast-zap/app/vulnerable_server.py
```

The server binds to loopback on port 8088. Confirm locally:

```bash
curl -i http://127.0.0.1:8088/health
```

The app is intentionally unsafe and is not a production template. It exposes a reflected input route and omits security headers.

## Run ZAP baseline

The GitHub-hosted Linux reference workflow pins the official ZAP stable image to the Linux AMD64 manifest digest:

```bash
docker pull zaproxy/zap-stable@sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7
docker run --rm --network host -v "$PWD/reports:/zap/wrk:rw" \
  zaproxy/zap-stable@sha256:5ca82326d46caeb263d64ace43af453219ba1c86375017d079b315680e24e2d7 \
  zap-baseline.py -t http://127.0.0.1:8088 -J zap-report.json -I
```

The CI run uses the same immutable image, starts the supplied API on loopback, performs the passive baseline scan, validates the JSON report and sends it through the common fail-closed finding gate. The `-I` option ignores warning-only results; the policy gate still blocks Critical, High and unknown/missing risk levels. The workflow does not run active scans.

For Docker Desktop, do not assume `--network host` provides the same host-loopback behavior as Linux. Use a documented host gateway or a dedicated isolated Docker network, validate connectivity first, and retain the loopback-only target restriction.

## Verify and remediate

- Inspect alert name, risk, confidence, evidence and affected URL.
- Confirm whether the alert maps to a stated security requirement.
- Add appropriate response headers and contextual output encoding.
- Rerun the baseline scan and compare reports; document alerts that remain and why.

## Challenge

Create a short retest report with scanner version/image digest, target URL, date, findings before/after, remediation commit and evidence hash.

## Cleanup

Stop the Python server with Ctrl+C. Remove the temporary report after extracting sanitized evidence. Confirm port 8088 is no longer listening.
