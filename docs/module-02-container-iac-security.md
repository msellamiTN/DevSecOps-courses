# Module 02 — Container and Infrastructure-as-Code Security

> **Status:** SCAFFOLD · **Target duration:** 6 hours · **Level:** Foundation / Practitioner

## Mission
Identify and remediate risks in container images and infrastructure configuration before they reach a registry or deployment environment.

## Competencies
Learners can scan image layers and filesystems, interpret vulnerability severity and fix availability, scan IaC and Kubernetes manifests, harden container build inputs and enforce a policy gate.

## Lesson sequence
1. Container attack surface: base images, layers, packages, runtime and privileges.
2. Trivy architecture, scanners, databases, output formats and exit behavior.
3. CVE triage: severity, applicability, fix state, exploitability and compensating controls.
4. Misconfiguration and secret scanning for Terraform, Dockerfiles and Kubernetes YAML.
5. Image hardening: minimal bases, non-root user, pinned digests and reproducible builds.
6. CI policy gates and exception governance.

## Labs
- L02-01 — Scan and interpret a container image.
- L02-02 — Scan IaC and Kubernetes manifests.
- L02-03 — Harden an image and enforce a vulnerability gate.

## Evidence
Machine-readable scan report, SBOM where appropriate, remediation record, before/after comparison and gate behavior.

## Exit criteria
Learner can distinguish a vulnerability finding from an exploitable risk, justify a remediation and prove the configured gate behaves as intended.

## Important limitation
Vulnerability databases change. Deterministic learning outcomes must use controlled fixtures or criteria that do not depend on a fixed live CVE count.