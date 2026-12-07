# L04-04 — Kubernetes Promotion Admission and Least-Privilege Enforcement

> **Status:** BUILDING (CI passed; VM not run) — Kind admission/RBAC passed; PostgreSQL-to-Kubernetes effect integration under validation · **Level:** Advanced · **Duration:** 90–120 minutes (to be measured)

## 1. Business Scenario

SecureBank promotes a signed container artifact into Kubernetes. A controller must not mutate workloads directly, stale promotion requests must not overwrite newer state, and a user must not bypass the promotion receiver to modify a protected Deployment.

## 2. Mission

Deploy the Data2AI PromotionRequest CRD, controller/receiver RBAC and ValidatingAdmissionPolicies to a disposable Kind cluster. Prove that only the dedicated effect receiver can apply a correctly bound, digest-pinned Deployment and that invalid or unauthorized writes are rejected.

## 3. Learning Objectives

- Explain the boundary between promotion orchestration and effect execution.
- Apply least-privilege RBAC to controller and effect-receiver identities.
- Validate CRD and CEL policy behavior against a real Kubernetes API server.
- Enforce immutable artifact identity and monotonically increasing fencing tokens.
- Demonstrate why a scale subresource requires explicit authorization policy.
- Capture admission allow/deny evidence and verify cleanup.

## 4. Architecture

~~~mermaid
flowchart LR
  PR[PromotionRequest] --> CTRL[Promotion controller]
  CTRL --> DB[(PostgreSQL fencing ledger)]
  CTRL --> RECV[Effect receiver]
  RECV --> API[Kubernetes API server]
  API --> VAP[ValidatingAdmissionPolicy]
  VAP --> DEP[Deployment]
  USER[Direct writer] --> API
  VAP -. deny .-> USER
~~~

The controller has read-only Deployment permissions. The receiver can get/create/patch Deployments but cannot update/delete Deployments, patch the scale subresource, read Secrets or create Pods. PostgreSQL remains the authoritative fencing source; the admission policy enforces request identity and monotonic annotations at the Kubernetes boundary.

## 5. Prerequisites

- L04-01 SBOM and L04-02/L04-03 artifact identity concepts.
- Kubernetes API, RBAC, CRD and CEL fundamentals.
- Docker and kubectl concepts.
- GitHub Actions runner; the Academy provisions disposable Kind and PostgreSQL services.

## 6. Starter Environment

- k8s/module-04/namespace.yaml
- k8s/module-04/promotionrequest-crd.yaml
- k8s/module-04/promotion-controller-rbac.yaml
- k8s/module-04/deployment-fencing-admission.yaml
- scripts/module-04/kubernetes_deployment_applier.py
- scripts/module-04/postgres_effect_receiver.py
- .github/workflows/module04-kind-integration.yml

## 7. LEARN — Security invariants

Reference: [Kubernetes Validating Admission Policy documentation](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) — VAP is stable in Kubernetes 1.30. The workflow waits for the v1.30 CEL type-check status field rather than relying on later-version condition fields.

1. Only the dedicated promotion effect receiver may mutate protected Deployments.
2. Every application and init-container image is pinned by SHA-256 digest.
3. At least one application image digest equals the promoted artifact digest.
4. Request identity, idempotency key, request hash and fencing token are present.
5. Fencing tokens never decrease.
6. Scaling is denied through the protected scale subresource.
7. PostgreSQL high-water-mark enforcement remains authoritative; CEL admission is not a substitute for the database fence.

## 8. BUILD — Implementation

1. Create the labelled namespace and install the PromotionRequest CRD.
2. Apply separate controller and receiver RBAC.
3. Apply the Deployment fencing policy and explicit scale-deny policy.
4. Wait for Kubernetes 1.30 CEL type-check completion through status.typeChecking; fail if expression warnings exist.
5. Create a valid Deployment as the receiver identity.
6. Attempt direct-writer mutation, missing identity, mutable image tag, digest mismatch, lower fencing token and scale.
7. Verify the Deployment state and service-account permissions.

## 9. VALIDATE — GitHub-hosted VM evidence

The dedicated Kind workflow provisions a disposable Kubernetes 1.30 cluster and executes the actual API requests. Latest successful execution: [Run #47828759683](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759683).

Observed acceptance:
- CEL type checking completed with no expression warnings for both policies.
- Direct writer was confirmed as the impersonated identity and denied by admission.
- Missing identity, mutable image tag, mismatched artifact digest and lower fencing token were denied.
- A valid receiver Deployment was accepted.
- Deployment scale was denied.
- Controller and receiver RBAC positive/negative checks passed.
- Kind cluster cleanup completed.

## 10. PostgreSQL-to-Kubernetes effect integration

The separate GitHub-hosted VM workflow now joins the transactional PostgreSQL fence to the real Kubernetes API through the production-shaped effect receiver:

- [Module 04 PostgreSQL + Kind effect workflow](https://github.com/msellamiTN/DevSecOps-courses/blob/module-04-supply-chain-security/.github/workflows/module04-postgres-kind-effect.yml)
- `scripts/module-04/validate_postgres_kubernetes_effect.py`
- `PostgresPromotionGateway` accepts the promotion and commits the fencing high-water mark, operation receipt and outbox event.
- `PostgresEffectReceiver` locks the same resource fence row, validates the operation binding and stores an effect receipt.
- `KubernetesDeploymentEffectApplier` applies the Deployment through a short-lived receiver ServiceAccount token.

The workflow exercises a real PostgreSQL 16 service and a real Kubernetes 1.30 Kind API server. It deliberately simulates a lost API response *after* the Deployment create has committed, then requires the applier to recover by reading the live Deployment. It also verifies exact effect replay, stale-token rejection before the API callback, a newer-token patch using resourceVersion, and cleanup.

This closes an important integration gap: separate PostgreSQL unit/integration tests and Kubernetes admission tests do not, by themselves, prove the receiver-to-API path. The new workflow must pass before the full Module 04 operational integration gate is declared complete.

## 11. BREAK — Controlled Failure

Use the workflow's negative fixtures as controlled failures. Do not weaken the policy to make a request pass. Modify only the temporary Kind environment and verify the expected rejection reason.

## 12. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

The workflow must distinguish an RBAC denial from an admission-policy denial. A test that fails before reaching admission is not evidence that admission worked.

## 13. EXPLAIN — Engineering Reasoning

Explain why:
- the controller must not receive Deployment write permissions;
- a parent resource patch permission can also authorize a subresource unless separately constrained;
- VAP CEL cannot query PostgreSQL's fencing high-water mark;
- the receiver must serialize the database fence and recover ambiguous API outcomes;
- Kubernetes admission does not provide a distributed transaction with PostgreSQL.

## 14. CHALLENGE — Independent Engineering

Add a new validation for a workload security context or required provenance annotation. Add positive and negative API-server tests, prove that only the intended identity can pass, and document the compatibility impact.

## 15. SOLUTION — Reference Implementation

The reference manifests and applier are in the paths listed above. The complete implementation is instructor reference material; learners should complete the challenge first.

## 16. CLEANUP

The workflow deletes the probe Deployment, temporary Role/RoleBinding and Kind cluster. Verify no cluster or test resource remains after the run.

## 17. Evidence Checklist

- [ ] API server version recorded.
- [ ] CRD and VAP CEL type checking passed.
- [ ] Direct writer rejected by admission.
- [ ] Valid receiver Deployment admitted.
- [ ] Missing metadata, mutable image and digest mismatch rejected.
- [ ] Lower fencing token rejected.
- [ ] Scale request rejected.
- [ ] Controller/receiver least-privilege checks passed.
- [ ] Cluster and temporary resources cleaned up.

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

## Definition of Done

The learner proves the Kubernetes API-server admission boundary on a real disposable cluster, explains the separate database fencing guarantee, demonstrates all required negative cases and submits sanitized workflow evidence.
