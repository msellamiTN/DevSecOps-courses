# Module 05 — Secure CI/CD and Integrated Capstone

> **Status:** SCAFFOLD · **Target duration:** 7 hours · **Level:** Practitioner / Advanced

## Mission
Integrate secrets, code, dependency, container, IaC, SBOM, signing and provenance controls into a coherent pipeline with explicit release decisions.

## Competencies
Learners can design pipeline stages, scope workflow permissions, retrieve secrets safely, configure security gates, preserve evidence, verify artifacts before deployment and explain exceptions.

## Lesson sequence
1. CI/CD threat model: source, runner, workflow identity, artifact and deployment.
2. Least-privilege workflow permissions and protected environments.
3. Secure secret retrieval and short-lived identity.
4. SAST, SCA, Trivy and SBOM orchestration.
5. Signing, attestation and artifact verification before promotion.
6. Gate design: block, warn, exception, ownership and expiry.
7. Capstone implementation, incident-style diagnosis and technical defense.

## Labs
- L05-01 — Build a secure CI/CD pipeline with policy gates.
- L05-02 — Capstone: SecureBank software delivery.

## Capstone mission
Deliver a fictional banking transaction API through a pipeline that retrieves secrets safely, tests source and dependencies, scans and inventories the image, signs and verifies the artifact, deploys only the verified artifact to an isolated environment, and runs DAST against that environment.

## Evidence
Pipeline definition, sanitized logs, scan reports, SBOM, artifact digest, signature/provenance verification, deployment proof, DAST report, cleanup evidence and technical defense.

## Exit criteria
Learner can defend the architecture, show the gates blocking a deliberately introduced violation, demonstrate remediation and explain residual risks.