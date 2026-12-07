# Module 02 — Container & Infrastructure-as-Code Security Engineering

> **Status:** VALIDATED — GitHub-hosted Ubuntu 24.04 runtime profile passed in Academy Quality Run #47825681155; instructor/cohort release review remains open · **Target duration:** 7 hours · **Level:** Practitioner

## Mission

Build a repeatable container and infrastructure security workflow for SecureBank. Detect vulnerabilities, exposed secrets and insecure configuration; harden a container; remediate Terraform and Kubernetes definitions; and produce reviewable evidence without relying on a fixed CVE count.

## Business scenario — SecureBank

The transaction API delivery team owns a Docker image, Terraform definitions and Kubernetes manifests. Before promotion, the security team requires evidence that the image runs with least privilege, known risks are detected, IaC is checked before deployment, findings are triaged and exceptions are explicit and time-bounded. All exercises use synthetic local artifacts. Never scan public targets, production registries, cloud subscriptions or real credentials.

## Learning outcomes

Learners can:
1. Distinguish image vulnerabilities, secrets and configuration findings.
2. Run Trivy filesystem, image and configuration scans.
3. Interpret JSON reports, scanner exit codes and database metadata.
4. Harden a Dockerfile with a minimal runtime, non-root identity and restricted execution.
5. Scan Terraform and Kubernetes manifests before deployment.
6. Prioritize findings by severity, exploitability, reachability, exposure and compensating controls.
7. Create narrow, justified exceptions without hiding unrelated findings.
8. Produce reproducible evidence and clean up local resources.

## Architecture and trust boundaries

```mermaid
flowchart LR
  Dev[Developer] --> Repo[Git repository]
  Repo --> FS[Trivy filesystem and secret scan]
  Repo --> IaC[Terraform and Kubernetes]
  IaC --> Config[Trivy misconfiguration scan]
  Repo --> Build[Container build]
  Build --> Image[Local image]
  Image --> Scan[Trivy image vulnerability scan]
  FS --> Report[JSON and human-readable evidence]
  Config --> Report
  Scan --> Report
  Report --> Gate{Policy decision}
  Gate -->|Pass| Candidate[Candidate artifact]
  Gate -->|Fail| Fix[Remediate and rescan]
  Fix --> Repo
```

Trust boundaries include source repository, build context and image layers, scanner/database, IaC and cloud control plane, and report artifacts/CI logs.

## Finding classes and interpretation

| Class | Meaning | Example | Response |
|---|---|---|---|
| Vulnerability | Component version matches vulnerability intelligence | Vulnerable OS package | Verify package, reachability, exposure and fix |
| Misconfiguration | Declared resource violates a security rule | Privileged workload | Correct config and test the control |
| Secret | Credential-like material in scanned content | Synthetic API token fixture | Revoke/rotate if real; remove from source and history as needed |
| Governance | Dependency/license metadata signal | Unapproved package license | Route through governance policy |

A finding is a signal, not a complete risk decision. Verify affected component, package scope, runtime reachability, exploit prerequisites, fix availability, exposure and compensating controls. CVSS is not business risk.

## Toolchain and reproducibility

Use a pinned Trivy release and record exact version, installation source, scanner DB metadata, scan timestamp, artifact digest or repository commit, command line, exit-code policy and report format. Vulnerability databases change; do not assert fixed CVE counts across dates. Acceptance is based on fixture behavior, report schema, severity filtering, exit-code handling and verified remediation of selected findings.

## Lesson plan

| Lesson | Focus | Time |
|---|---|---:|
| 02.1 | Container threat model, image layers and attack surface | 45 min |
| 02.2 | Trivy filesystem, secret and image scanning | 90 min |
| 02.3 | Dockerfile hardening and runtime constraints | 90 min |
| 02.4 | Terraform and Kubernetes misconfiguration scanning | 90 min |
| 02.5 | Triage, exceptions, policy gates and evidence | 75 min |
| 02.6 | Break/Fix, challenge and review | 30 min |
| **Total** | | **7 hours** |

## Practical labs

### L02-01 — Scan and Triage a Container Image
Run Trivy against local training artifacts. Produce JSON/table reports, inspect image metadata and distinguish vulnerability, secret and configuration findings.

[Open L02-01](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-01-container-scanning)

### L02-02 — Harden the SecureBank Container
Remediate a deliberately weak Dockerfile. Build a non-root runtime image, reduce unnecessary packages and privileges, and validate runtime behavior.

[Open L02-02](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-02-container-hardening)

### L02-03 — Scan Terraform and Kubernetes IaC
Inspect deliberately insecure local fixtures, fix public exposure and excessive privileges, and validate configuration before deployment.

[Open L02-03](https://github.com/msellamiTN/DevSecOps-courses/tree/main/labs/L02-03-iac-security)

## Proposed security gate

- Fail on confirmed HIGH/CRITICAL findings in release images unless a reviewed exception applies.
- Fail on detected secrets in source and build context.
- Fail on explicitly prohibited IaC misconfigurations.
- Publish reports even when the gate fails.
- Distinguish scanner execution/database errors from a clean scan.
- Do not use blanket `--ignore-unfixed` or broad exclusions as risk acceptance.

An exception records finding ID, artifact/resource, owner, rationale, compensating control, expiry and reviewer. It does not remove the finding from the report.

## Controlled Break/Fix catalogue

| Break | Expected signal | Diagnosis |
|---|---|---|
| Run image as root | Runtime identity check fails | Dockerfile user or image metadata |
| Set privileged workload | IaC/config policy flags elevated privileges | Pod security context |
| Expose service publicly | IaC rule identifies public ingress | Network boundary and CIDR |
| Add synthetic secret fixture | Secret scanner reports finding | Source and build context |
| Lower gate threshold | Known fixture passes unexpectedly | Severity and exit-code policy |

## Assessment

| Dimension | Points |
|---|---:|
| Scan selection and reproducibility | 15 |
| Vulnerability and secret triage | 20 |
| Dockerfile and runtime hardening | 20 |
| Terraform and Kubernetes remediation | 20 |
| Gate and exception design | 15 |
| Evidence, explanation and cleanup | 10 |
| **Total** | **100** |

## Definition of Done

**BUILDING:** specifications and executable labs are under implementation. Do not mark VALIDATED until CI runs deterministic policy unit tests, positive/negative Trivy fixtures, Docker build/runtime checks and IaC policy checks with pinned tooling and captured scanner/database provenance.

**READY gates:** clean Linux and Windows/WSL2 learner pilots; instructor guide and reference solutions; independent challenge; safe Break/Fix; cleanup; toolchain/database provenance; documentation review; cohort feedback.

## Official references

- [Trivy documentation](https://trivy.dev/latest/)
- [Trivy vulnerability scanning](https://trivy.dev/latest/docs/scanner/vulnerability/)
- [Trivy misconfiguration scanning](https://trivy.dev/latest/docs/scanner/misconfiguration/)
- [Trivy secret scanning](https://trivy.dev/latest/docs/scanner/secret/)
- [Docker build best practices](https://docs.docker.com/build/building/best-practices/)
- [Dockerfile reference](https://docs.docker.com/reference/dockerfile/)
- [Terraform security best practices](https://developer.hashicorp.com/terraform/tutorials/security)
- [Kubernetes Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)
- [CIS Docker Benchmark](https://www.cisecurity.org/benchmark/docker)
- [OWASP Kubernetes Top Ten](https://owasp.org/www-project-kubernetes-top-ten/)
