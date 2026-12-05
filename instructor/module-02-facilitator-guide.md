# Instructor Guide — Module 02: Container & IaC Security

> **Status:** BUILDING · **Audience:** Instructor / Lab assistant

## Delivery intent

Teach container and IaC security as risk engineering. Do not turn Trivy into command memorization or present every finding as exploitable. Learners must reason about artifact identity, scanner coverage, applicability, exposure, severity, remediation and residual risk.

## Seven-hour plan

| Segment | Duration | Instructor activity | Learner evidence |
|---|---:|---|---|
| Threat model | 45 min | Map build, registry, runtime and cloud boundaries | Threat notes |
| L02-01 scanning | 90 min | Image, filesystem and secret scans | Versioned JSON reports |
| Finding triage | 30 min | Compare severity, fix and applicability | Triage table |
| L02-02 hardening | 90 min | Dockerfile and restricted runtime | Hardened image |
| L02-03 IaC | 90 min | Scan and remediate fixtures | Before/after reports |
| Gate and exceptions | 45 min | Build narrow release gate | Gate decision |
| Challenge | 30 min | Review independent work | Challenge defense |

Total: 420 minutes. Adjust after pilot timing.

## Instructor preflight

- Pin and verify Trivy version and installation source.
- Confirm DB download or approved preloaded cache.
- Confirm Docker build support, Terraform CLI and Python.
- Run starter scans and retain baseline output with DB metadata.
- Verify synthetic secret fixtures contain no valid credentials.
- Confirm no lab requires cloud credentials or public target scanning.
- Test cleanup on a clean workstation.

## Demonstration sequence

1. Explain image layers, build context and runtime boundaries.
2. Scan a local image and inspect JSON.
3. Explain DB volatility and artifact digest identity.
4. Scan a synthetic secret and discuss real credential response.
5. Compare starter and hardened Dockerfile.
6. Validate non-root identity and restricted runtime.
7. Scan insecure Terraform and Kubernetes fixtures.
8. Remediate and compare reports.
9. Build a gate that fails safely but publishes evidence.
10. Review exception record and expiry.

## Hint ladder

### L02-01
- Hint 1: Check target artifact and scanner version.
- Hint 2: Separate vulnerability, secret and misconfiguration scanners.
- Hint 3: Inspect JSON and DB metadata before interpreting zero findings.

### L02-02
- Hint 1: Inspect effective user in image metadata.
- Hint 2: Identify every writable path actually needed.
- Hint 3: Test read-only root filesystem and dropped capabilities.

### L02-03
- Hint 1: Keep insecure starter unchanged.
- Hint 2: Inspect Terraform resource and Kubernetes pod security context.
- Hint 3: Use static assertions when scanner rule coverage is absent.

## Common misconceptions

- Zero findings does not prove security.
- CVSS severity is not business risk.
- No fix does not mean no treatment.
- Image tag is not immutable identity.
- Non-root alone is not secure.
- Terraform validate is not security validation.
- Static IaC scanning does not prove runtime cloud posture.
- Exceptions are not wildcard suppressions.
- Scanner exit codes distinguish policy failure from scanner failure.

## Assessment rubric (100 points)

| Dimension | Points |
|---|---:|
| Scan selection, version and DB provenance | 15 |
| Triage and applicability | 20 |
| Dockerfile/runtime hardening | 20 |
| Terraform/Kubernetes remediation | 20 |
| Gate and exception design | 15 |
| Evidence, explanation and cleanup | 10 |

## Critical failure conditions

Fail if learner scans unauthorized public/production targets, commits real credentials, treats unavailable scanner/DB as clean, uses broad ignore rules, claims detections without report evidence, deploys fixtures to a cloud account, or fails cleanup.

## Automated validation design

The CI reference profile pins Trivy 0.77.0, verifies the release archive checksum, runs deterministic policy-gate unit tests, expects the intentionally insecure IaC fixture and synthetic secret fixture to produce findings, scans the remediated IaC, builds the digest-pinned non-root container, and exercises it with a read-only root filesystem, dropped capabilities and no-new-privileges. Vulnerability scan counts are informational because the DB snapshot changes. A CI failure caused by scanner/database unavailability is an execution failure, not a clean security result.

## Pilot acceptance

Before READY, run clean Linux and Windows/WSL2 pilots. Record Trivy version, DB metadata, Docker version, image digests, scan duration, report output, runtime checks, IaC findings, Break/Fix, cleanup and learner feedback.
