# Course-Level Threat Model

## Purpose

Define the training threat model and the security properties that the labs teach. Each module and capstone must refine this model for its specific architecture.

## Assets

- Source code and build definitions.
- Application secrets, tokens and certificates.
- Dependency metadata and package artifacts.
- Container images and registries.
- SBOMs, signatures, attestations and provenance.
- CI/CD identities, runners and workflow permissions.
- Deployment manifests and runtime workloads.
- Security findings and assessment evidence.

## Trust boundaries

1. Developer workstation to source repository.
2. Source repository to CI runner.
3. CI runner to secrets provider.
4. Build process to artifact registry.
5. Artifact registry to deployment controller.
6. Runtime workload to external services.
7. Security tools and vulnerability feeds to pipeline decisions.

## Threat scenarios

| Threat | Example | Primary controls |
|---|---|---|
| Secret exposure | Token committed to Git or printed in logs | Vault, secret scanning, redaction, short-lived credentials |
| Vulnerable dependency | Known vulnerable package enters build | SCA, SBOM, remediation and policy gates |
| Vulnerable image | Unpatched OS or application package | Trivy, minimal base image, rebuild and rescan |
| Insecure application code | Injection or unsafe authorization logic | SAST, secure coding, peer review and tests |
| Runtime weakness | Deployed application has exploitable behavior | DAST in isolated target, configuration hardening |
| Artifact tampering | Registry artifact replaced or provenance missing | Digest pinning, signing, verification and attestations |
| Pipeline compromise | Excessive workflow token permissions | Least privilege, protected environments, isolated runners |
| False assurance | Clean scan misinterpreted as proof of security | Multiple controls, scope statements, human triage and residual-risk review |

## Security principles

- Least privilege and workload identity.
- Defense in depth.
- Immutable, traceable artifacts.
- Explicit trust boundaries.
- Reproducible builds where feasible.
- Evidence-based policy decisions.
- Safe failure and bounded test environments.
- Secrets minimization and rotation.

## Residual risks and limitations

Scanners have coverage limits, false positives and false negatives. SBOM completeness depends on build and package metadata. Signatures establish artifact identity and integrity, not the absence of vulnerabilities. Provenance quality depends on the trustworthiness of the builder and its identity. A passing pipeline is evidence of configured checks, not proof that software is secure.
