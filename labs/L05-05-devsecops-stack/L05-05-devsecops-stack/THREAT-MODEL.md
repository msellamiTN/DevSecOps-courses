# L05-05 — Threat Model and Trust Boundaries

## Assets
- Source code and repository credentials.
- Jenkins controller configuration, jobs, credentials and build metadata.
- Vault root credential and scoped runtime tokens.
- Dependency-Track projects, component inventory and API credentials.
- Build outputs, SBOMs, scanner reports, signatures and provenance.
- Audit records, monitoring metrics and logs.

## Trust boundaries
| Boundary | Untrusted input | Main risk | Required control |
|---|---|---|---|
| SCM -> Jenkins | Pull request, Jenkinsfile, scripts | Pipeline injection / credential theft | Protected branches, PR trust rules, no privileged credentials in PR jobs |
| Controller -> agent | Build instructions and workspace | Agent compromise / lateral movement | Controller executors zero, separate agent, one trust class per agent |
| Agent -> Vault | Job identity and secret request | Excessive secret access | Short-lived scoped token, one secret path, no root token |
| Agent -> Dependency-Track | SBOM and API credential | API abuse / false trust in upload | Dedicated API key, verify async processing, record BOM token and status |
| Docker daemon -> Alloy | Container metadata/logs | Daemon API abuse / secret leakage | Private socket proxy, minimal endpoint allowlist, redact as defense in depth |
| Prometheus/Grafana -> telemetry | Metrics and logs | Unauthorized disclosure / false assurance | Host-only ports, private networks, auth/TLS for shared environments |

## Adversaries and scenarios
1. A contributor submits a malicious pull request that attempts to exfiltrate secrets.
2. A compromised build agent attempts to reach the Jenkins controller or another build workspace.
3. A pipeline uses a Vault root token instead of a narrowly scoped credential.
4. A job uploads an SBOM but treats upload acknowledgement as completed vulnerability analysis.
5. A container log contains a real secret that bypasses best-effort redaction expressions.
6. A monitoring outage causes missing telemetry to be interpreted as absence of findings.
7. A mutable image tag changes between verification and deployment.

## Security invariants
- Jenkins controller has zero executors and no Docker socket mount.
- Agent has no host Docker socket and runs without root privileges.
- Untrusted PR jobs receive no deployment/signing credentials.
- Jenkins never receives the Vault root token.
- Mandatory scanner execution failure blocks the release decision.
- Missing, stale or unprocessed SBOM evidence is not treated as a pass.
- Deployment uses an immutable image digest and verifies the expected signing identity.
- Security evidence is linked to source commit and artifact digest.
- Monitoring failure is observable and cannot silently bypass security gates.

## Residual risks
This is a single-host training deployment. The agent is static, Vault uses dev mode, Loki uses local filesystem storage without built-in auth, file-backed Compose secrets are not an enterprise secret manager, and the Docker socket proxy remains a sensitive daemon API client. These limitations must be removed or explicitly accepted before production use.
