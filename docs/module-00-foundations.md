# Module 00 — DevSecOps Foundations and Security Engineering

> **Status:** BUILDING · **Target duration:** 3 hours · **Level:** Foundation

## Mission
Establish a shared engineering baseline and understand where security controls belong in the software delivery lifecycle.

## Competencies
Learners can explain secure SDLC, identify software delivery assets and trust boundaries, use Git and Docker for the local lab workflow, and produce a first threat model.

## Lesson sequence
1. DevOps to DevSecOps: feedback loops, ownership and shift-left/shift-right.
2. Secure SDLC and security control placement.
3. Software delivery architecture: source, CI runner, build, registry, deployment and runtime.
4. Threat modeling with assets, trust boundaries, threats and mitigations.
5. Lab workstation readiness, Git workflow and safe lab operations.

## Labs
- [L00-01 — Workstation readiness and Docker preflight](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L00-01-workstation-readiness).
- [L00-02 — Map software delivery trust boundaries](https://github.com/msellamiTN/DevSecOps-courses/tree/module-04-supply-chain-security/labs/L00-02-threat-modeling) — STRIDE model, risk scoring and traceable mitigations.

## GitHub-hosted VM evidence

- [L00-02 STRIDE threat model validation — Run #47828241532](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828241532): five tests passed, valid model accepted, incomplete model rejected, evidence hashes verified and artifact uploaded.

## Evidence
A workstation readiness report and a threat model containing assets, trust boundaries, threat scenarios, controls and residual risks.

## Exit criteria
Learner can explain why a security control is placed at a given lifecycle stage and can safely operate the isolated training environment.