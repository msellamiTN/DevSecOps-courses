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

```curl -i http://127.0.0.1:8088/health```

The app is intentionally unsafe and is not a production template. It exposes a reflected input route and omits security headers.

## Run ZAP baseline

Use the official OWASP ZAP Docker image and pin the exact image version/digest selected by the instructor. From a Linux host, a loopback-published app may be reached from the container using the host gateway:

```bash
docker run --rm --network host -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t http://127.0.0.1:8088 -J zap-report.json
```

The `stable` tag is shown as a discovery example only, not a certified course pin. For repeatable delivery, record the resolved image digest and scanner version before the cohort. On Docker Desktop, use the supported host gateway name and validate connectivity first.

The baseline scan is passive. Do not add `-j` (AJAX spider), `-a` or active-scan options unless explicitly included in an instructor-approved isolated exercise.

## Verify and remediate

- Inspect alert name, risk, confidence, evidence and affected URL.
- Confirm whether the alert maps to a stated security requirement.
- Add appropriate response headers and contextual output encoding.
- Rerun the baseline scan and compare reports; document alerts that remain and why.

## Challenge

Create a short retest report with scanner/image digest, target URL, date, findings before/after, remediation commit and evidence hash.

## Cleanup

Stop the Python server with Ctrl+C. Remove the temporary report after extracting sanitized evidence. Confirm port 8088 is no longer listening.