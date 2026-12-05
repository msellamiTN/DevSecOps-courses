# L02-03 — Scan Terraform and Kubernetes IaC

> **Status:** BUILDING · **Practitioner** · **150 minutes**

## Business Scenario and Mission

SecureBank's infrastructure repository contains broad network exposure and a workload configured with excessive privileges. Use Trivy configuration scanning on local synthetic fixtures, remediate the Terraform and Kubernetes definitions and prove the intended properties.

## Learning Objectives

- Explain IaC scanning and its limits.
- Scan Terraform and Kubernetes before deployment.
- Remediate public network exposure and privileged workloads.
- Apply Kubernetes pod security context controls.
- Distinguish static findings from runtime posture.

## Architecture

```mermaid
flowchart TD
  Git[Git repository] --> TF[Terraform]
  Git --> K8S[Kubernetes manifests]
  TF --> Scan[Trivy config scan]
  K8S --> Scan
  Scan --> Report[JSON and table]
  Report --> Review[Security review]
  Review --> Fix[Remediation]
  Fix --> ReScan[Rescan and assertions]
  ReScan --> Gate{Policy passed?}
```

## Prerequisites

Trivy pinned to the course toolchain, Terraform CLI, kubectl client and local synthetic fixtures. No cloud credentials or cluster are required.

## LEARN

Static scanners inspect declared configuration. They do not prove effective cloud permissions, runtime reachability, admission-controller behavior or drift. A scan does not replace plan review, cloud policy or runtime posture management.

## BUILD

Scan the intentionally weak starter:

```bash
mkdir -p reports
trivy config --format table labs/L02-03-iac-security/starter
trivy config --format json --output reports/iac-starter.json labs/L02-03-iac-security/starter
```

Review `starter/terraform/main.tf` and `starter/kubernetes/deployment.yaml`. Keep starter unchanged. Build your own remediated copies; instructor references are under `solution/` and should be inspected only after the independent attempt.

## VALIDATE

```bash
terraform -chdir=labs/L02-03-iac-security/solution/terraform fmt -check -recursive
terraform -chdir=labs/L02-03-iac-security/solution/terraform validate
trivy config --format json --output reports/iac-remediated.json labs/L02-03-iac-security/solution
```

Terraform validation may require `terraform init -backend=false` when providers are declared. No cloud apply is part of this lab.

Verify the Kubernetes manifest sets `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, drops capabilities, uses read-only root filesystem where supported, defines resource requests/limits, and avoids privileged mode and host namespace sharing.

## BREAK

Change one control at a time in a copy: set `privileged: true`, enable privilege escalation, remove `runAsNonRoot`, or broaden a network CIDR to all IPv4 addresses. Rescan and capture the regression. Rule coverage varies by release; if no scanner rule detects a condition, document the gap and add a static assertion. Never claim detection without report evidence.

## FIX

Restore each control and rerun the scanner plus independent assertions. Retain broken and fixed reports.

## EXPLAIN

Explain why Terraform validate is not security validation, why static scan cannot prove runtime exposure, how admission controls complement repository scanning, and how exceptions avoid suppressing unrelated findings.

## CHALLENGE

Design a secure Terraform network rule and Kubernetes workload for a new service. State trust boundary, ingress requirement, identity, runtime context, resource limits and evidence required before deployment. Include positive and negative tests.

## SOLUTION

Instructor reference Terraform and Kubernetes files are under `solution/`; complete the challenge independently before inspecting them.

## CLEANUP

No cloud resources are created. Remove generated files and local state: `rm -rf reports labs/L02-03-iac-security/solution/terraform/.terraform`.

## Evidence Checklist

- [ ] Trivy version and DB metadata.
- [ ] Starter scan and remediated scan reports.
- [ ] Terraform formatting and validation.
- [ ] Kubernetes security-context review.
- [ ] Break/Fix and scanner coverage-gap evidence.
- [ ] Cleanup verified.

## Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| No findings | Rule coverage or parser differs | Inspect supported file types; use static assertions |
| Terraform validation fails | Providers not initialized or syntax invalid | Init with backend disabled; inspect diagnostics |
| Kubernetes schema warning | API version/field mismatch | Verify API schema |
| Scan fails | DB/network issue | Approved DB cache and provenance |

## Definition of Done

Learner identifies insecure IaC, remediates controls, validates scanner output and independent assertions, and explains static-scan limitations.
