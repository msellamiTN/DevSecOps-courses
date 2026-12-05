# Module 01 — Secrets Management with HashiCorp Vault

> **Status:** SCAFFOLD · **Target duration:** 6 hours · **Level:** Foundation / Practitioner

## Mission
Replace embedded credentials and unmanaged configuration secrets with controlled, auditable secret retrieval.

## Competencies
Learners can explain Vault's architecture and trust model, configure a secrets engine and authentication method, write least-privilege policies, retrieve secrets from an application and describe rotation and revocation.

## Lesson sequence
1. Secret lifecycle, threat scenarios and common leakage paths.
2. Vault architecture: server, storage, seal/unseal, tokens and namespaces (conceptual).
3. KV secrets engine, policies and token capabilities.
4. Authentication methods and machine identity.
5. Dynamic secrets, leases, renewal and revocation.
6. Workload integration patterns: environment injection, agent/sidecar and Kubernetes auth.
7. Audit devices, operational safeguards and failure diagnosis.

## Labs
- L01-01 — Deploy Vault in an isolated local environment.
- L01-02 — Configure authentication, policies and KV.
- L01-03 — Integrate a containerized application with Vault.

## Evidence
A policy file, sanitized Vault configuration, successful application retrieval evidence, and proof that a denied identity cannot access a protected path.

## Exit criteria
Learner can justify the chosen authentication and secret-delivery pattern, explain token lifecycle and demonstrate least privilege.

## Safety boundary
Use a local development server only for introductory exercises. Development mode is not a production deployment pattern. Never place real credentials in lab files or logs.