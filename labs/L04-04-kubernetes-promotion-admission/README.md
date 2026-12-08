# L04-04 — Kubernetes Promotion Admission and Least-Privilege Enforcement

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING — Kind admission/RBAC and PostgreSQL-to-Kubernetes effect passed on recorded GitHub-hosted VM runs; consolidated-head rerun pending · **Level:** Advanced · **Duration:** 90–120 minutes (to be measured)

## 1. Business Scenario

SecureBank promotes a signed container artifact into Kubernetes. A controller must not mutate workloads directly, stale promotion requests must not overwrite newer state, and a user must not bypass the promotion receiver to modify a protected Deployment.

> **Release project — Phase 4/5 — Supply-chain trust.** All the cryptographic proof means nothing if anyone can deploy anything: enforce it at the API server. On kind v1.30, prove only the release-receiver identity can write a digest-pinned, monotonically-fenced Deployment — deny tag-mutability, stale fence, scale. **In:** all Phase-4 evidence. **Out:** `deployment-probe.yaml` + live allow/deny matrix. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Deploy the Data2AI PromotionRequest CRD, controller/receiver RBAC and ValidatingAdmissionPolicies to a disposable Kind cluster. Prove that only the dedicated effect receiver can apply a correctly bound, digest-pinned Deployment and that invalid or unauthorized writes are rejected.

> **You will produce:** `practice/deployment-probe.yaml` (fenced, digest-pinned Deployment), `practice/validation-evidence.txt`, plus live allow/deny output (receiver vs direct-writer vs scale).

> **Depends on:** L04-01→L04-03 (artifact digest, signature, provenance). Feeds: the admission + fencing model is the enforcement half of the L05-02 capstone promotion path.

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

For a local/VM run, provision the disposable cluster yourself (kind + kubectl):

```bash
# kind v0.27.0
curl -fsSLo /tmp/kind https://kind.sigs.k8s.io/dl/v0.27.0/kind-linux-amd64
sudo install -o root -g root -m 0755 /tmp/kind /usr/local/bin/kind
# kubectl (any recent version; >=1.30 recommended to match the cluster)
curl -fsSLo /tmp/kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl
# Kubernetes 1.30 is required — ValidatingAdmissionPolicy is stable there
kind create cluster --name l04-04 --image kindest/node:v1.30.0
kubectl cluster-info --context kind-l04-04
```

## 6. Starter Environment

- k8s/module-04/namespace.yaml
- k8s/module-04/promotionrequest-crd.yaml
- k8s/module-04/promotion-controller-rbac.yaml
- k8s/module-04/deployment-fencing-admission.yaml
- scripts/module-04/kubernetes_deployment_applier.py
- scripts/module-04/postgres_effect_receiver.py
- .github/workflows/module04-kind-integration.yml

## 7. LEARN — Security invariants

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Op as Operator
    participant PR as Promotion Request
    participant K as K8s Admission
    participant Sig as Signature check
    participant D as Deploy
    Op->>PR: promote artifact (uid + fencing token)
    PR->>K: admit pod spec
    K->>Sig: digest pinned? provenance verified?
    alt verified
        Sig-->>K: allow
        K->>D: rollout
    else unverified
        Sig-->>K: deny
        K-->>Op: admission rejected
    end
```

Reference: [Kubernetes Validating Admission Policy documentation](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) — VAP is stable in Kubernetes 1.30. The workflow waits for the v1.30 CEL type-check status field rather than relying on later-version condition fields.

1. Only the dedicated promotion effect receiver may mutate protected Deployments.
2. Every application and init-container image is pinned by SHA-256 digest.
3. At least one application image digest equals the promoted artifact digest.
4. Request identity, idempotency key, request hash and fencing token are present.
5. Fencing tokens never decrease.
6. Scaling is denied through the protected scale subresource.
7. PostgreSQL high-water-mark enforcement remains authoritative; CEL admission is not a substitute for the database fence.

> **Deck variant:** the deck's challenge uses **Kyverno** policies for admission enforcement; this lab implements the same controls as native CEL `ValidatingAdmissionPolicy` (GA in k8s 1.30) — no policy engine to install. Kyverno is the alternative when you need image-signature verification, mutations or background scans beyond CEL's expressiveness.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/` and apply CRD, RBAC, and CEL admission policies

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L04-04 2>/dev/null || git switch practice/L04-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice"
kubectl apply -f k8s/module-04/namespace.yaml
kubectl apply -f k8s/module-04/promotionrequest-crd.yaml
kubectl apply -f k8s/module-04/promotion-controller-rbac.yaml
kubectl apply -f k8s/module-04/deployment-fencing-admission.yaml
```

<details>
<summary>Watch the stack — Portainer web UI (optional)</summary>

```bash
# module-01-vault ships Portainer; any other lab uses start-or-create:
docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
  -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
  portainer/portainer-ce:lts --http-enabled
  docker logs data2ai-portainer 2>&1 | grep setup_token   # required at first login
  hostname -I | cut -d" " -f1   # VM IP for host-browser access
```

Open `https://localhost:9443` inside the VM or `https://<vm-ip>:9443` from the host (IP shown above; self-signed — accept the warning). Live `localhost` alternative: `vagrant ssh devsec -- -L 9443:localhost:9443`. At first login, paste the `setup_token` printed above, then create the admin password. Every lab container is under **Home -> local**.

</details>

> **First login?** Get the setup token: `docker logs data2ai-portainer 2>&1 | grep setup_token`


Wait for Kubernetes 1.30 CEL type-check completion through `status.typeChecking` and confirm no expression warnings exist.

### Task 2 — Author a fenced, digest-pinned `practice/deployment-probe.yaml`

- **Target file:** `labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml` (create)
- **Goal:** Create a `Deployment` in `namespace: supply-chain-system` with all 6 `supplychain.data2ai.io/*` annotations (`promotion-request-uid`, `resource`, `idempotency-key`, `request-sha256`, `fencing-token`, `artifact-digest`) and an `@sha256:` pinned image, then test apply as `promotion-effect-receiver` vs `direct-writer`.

The admission CEL requires: `fencing-token` a positive integer (`^[1-9][0-9]*$`, non-decreasing on update), `request-sha256` and `artifact-digest` matching `sha256:[a-f0-9]{64}`, and the container image ending in `@` + the `artifact-digest` value:

<details>
<summary>⚡ **Shortcut** — write a valid probe without an editor (values computed for you)</summary>

```bash
DIGEST="$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
REQ_SHA="$(printf 'L04-04 promotion request %s' "$(date +%s)" | sha256sum | cut -d' ' -f1)"
cat > "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: promotion-admission-probe
  namespace: supply-chain-system
  annotations:
    supplychain.data2ai.io/promotion-request-uid: "pr-$(date +%s)"
    supplychain.data2ai.io/resource: "securebank-api"
    supplychain.data2ai.io/idempotency-key: "idem-$(date +%s)"
    supplychain.data2ai.io/request-sha256: "sha256:$REQ_SHA"
    supplychain.data2ai.io/fencing-token: "1"
    supplychain.data2ai.io/artifact-digest: "sha256:$DIGEST"
spec:
  replicas: 0   # probe only: admission validates the pod template without running it
  selector:
    matchLabels:
      app: promotion-admission-probe
  template:
    metadata:
      labels:
        app: promotion-admission-probe
    spec:
      containers:
        - name: api
          image: "securebank-api@sha256:$DIGEST"
EOF
```

</details>

```bash
code "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml"   # VS Code: review → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml")
```

### Task 3 — Verify `practice/deployment-probe.yaml` locally before cluster apply

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — deployment-probe.yaml targets namespace supply-chain-system
[PASS] Task 2 — deployment-probe.yaml includes all 6 promotion fencing annotations
[PASS] Task 2 — deployment-probe.yaml pins container image by @sha256 digest
LAB SCORE: 3/3 PASS
```

### Task 4 — Exercise real allow/deny against the cluster (local/VM run)

Wait for CEL type-check completion (mirrors the CI gate), then grant a throwaway `direct-writer` identity RBAC so that *admission — not RBAC — decides its requests*:

```bash
ns=supply-chain-system
rcv=system:serviceaccount:${ns}:promotion-effect-receiver

# wait for status.typeChecking with no expressionWarnings (k8s 1.30 status field)
kubectl get validatingadmissionpolicy data2ai-promotion-deployment-fence -o json | python3 -c '
import json,sys; tc=json.load(sys.stdin).get("status",{}).get("typeChecking")
assert tc is not None and not tc.get("expressionWarnings"), "type check pending or warnings"
print("PASS: CEL type checking complete, no warnings")'

# throwaway Role/RoleBinding: RBAC-allowed but not the receiver identity
kubectl apply -f - <<'YAML'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: promotion-test-direct-writer, namespace: supply-chain-system}
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "create", "patch"]
  - apiGroups: ["apps"]
    resources: ["deployments/scale"]
    verbs: ["patch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: promotion-test-direct-writer, namespace: supply-chain-system}
subjects: [{kind: User, name: direct-writer}]
roleRef: {apiGroup: rbac.authorization.k8s.io, kind: Role, name: promotion-test-direct-writer}
YAML

kubectl auth can-i create deployments --as=direct-writer -n $ns          # must be "yes" (RBAC allows; VAP must deny)
kubectl apply -f "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" --as=$rcv   # ALLOWED
```

<details>
<summary>Hint — `apply` returning `unchanged` sends no admission request</summary>

If the second `apply` of an identical object prints `unchanged`, no UPDATE reached the API server — it proves nothing. Change a field (e.g. bump `fencing-token`) to force a real request before interpreting a result.

</details>

Then prove the denials (a no-op `apply` sends no request — change a field to force a real UPDATE):

```bash
# direct-writer UPDATE → DENIED (identity check)
sed 's/fencing-token: "7"/fencing-token: "8"/' "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as=direct-writer                      # expect: denied "Only the dedicated promotion effect receiver..."
# receiver UPDATE token 7→8 → ALLOWED
sed 's/fencing-token: "7"/fencing-token: "8"/' "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as=$rcv
# token DECREASE 8→3 → DENIED (monotonic fencing)
sed 's/fencing-token: "7"/fencing-token: "3"/' "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as=$rcv                               # expect: denied "fencing token must never decrease"
# scale: receiver is RBAC-forbidden (no deployments/scale); direct-writer reaches VAP → DENIED
kubectl scale deployment promotion-admission-probe --replicas=1 -n $ns --as=direct-writer   # expect: denied "Scaling Deployments is disabled"
```

Cleanup after the run:

```bash
kubectl delete deployment promotion-admission-probe -n $ns --ignore-not-found
kubectl delete rolebinding promotion-test-direct-writer -n $ns
kubectl delete role promotion-test-direct-writer -n $ns
kind delete cluster --name l04-04
```

**Knowledge check** — answer before grading:
1. Why does the *receiver* get `deployments` create/patch but not `deployments/scale`, and which layer (RBAC vs VAP) stops each?
2. What makes the fencing token "monotonic" and why must it never decrease?

## 9. VALIDATE — GitHub-hosted VM evidence

The dedicated Kind workflow provisions a disposable Kubernetes 1.30 cluster and executes the actual API requests. Latest recorded successful execution: [Run #47832092716](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092716).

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

- [Module 04 PostgreSQL + Kind effect workflow](https://github.com/msellamiTN/DevSecOps-courses/blob/main/.github/workflows/module04-postgres-kind-effect.yml)
- `scripts/module-04/validate_postgres_kubernetes_effect.py`
- `PostgresPromotionGateway` accepts the promotion and commits the fencing high-water mark, operation receipt and outbox event.
- `PostgresEffectReceiver` locks the same resource fence row, validates the operation binding and stores an effect receipt.
- `KubernetesDeploymentEffectApplier` applies the Deployment through a short-lived receiver ServiceAccount token.

The workflow exercises a real PostgreSQL 16 service and a real Kubernetes 1.30 Kind API server. It deliberately simulates a lost API response *after* the Deployment create has committed, then requires the applier to recover by reading the live Deployment. It also verifies exact effect replay, stale-token rejection before the API callback, a newer-token patch using resourceVersion, and cleanup.

This closes the integration gap between the PostgreSQL fence and the Kubernetes effect. Recorded successful end-to-end execution: [Run #47832092958](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092958). The consolidated integration head is being rerun before the release gate is closed.

## 11. BREAK — Controlled Failure

In a **disposable copy** of the probe manifest, break one invariant at a time and send it as the *receiver* — each must be denied by VAP even though the identity is correct:

**Step 1 — Copy the probe manifest to a disposable file:**

```bash
ns=supply-chain-system; rcv=system:serviceaccount:${ns}:promotion-effect-receiver
cp "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" /tmp/probe.yaml
```

**Step 2 — Run each break against the admission webhook:**

# Break A — mutable image tag (no digest pin):
sed 's#@sha256:[a-f0-9]*#:latest#' /tmp/probe.yaml | kubectl apply -f - --as=$rcv   # DENY: image must be pinned
# Break B — missing annotation block:
grep -v "supplychain.data2ai.io" /tmp/probe.yaml | kubectl apply -f - --as=$rcv  # DENY: missing fencing annotations
# Break C — artifact-digest mismatch (annotation != image digest):
sed 's/928e3b6b[0-9a-f]*/ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff/' /tmp/probe.yaml \
  | kubectl apply -f - --as=$rcv                                                 # DENY: digest must match
# Break D — direct writer identity (already shown in Task 4): RBAC-allowed but VAP-denied
kubectl apply -f /tmp/probe.yaml --as=direct-writer                              # DENY: not the receiver
```

Do not weaken the policy to make a request pass — modify only the request, and record the exact `message:` the VAP returns.

## 12. FIX — Diagnosis

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

**Step 1 — Apply the intact probe as the receiver — it must be accepted:**

```bash
ns=supply-chain-system; rcv=system:serviceaccount:supply-chain-system:promotion-effect-receiver
kubectl apply -f "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" --as=$rcv
```

Expected: the Deployment is created — correct identity plus all invariants satisfied.

**Step 2 — Contrast the denial types** (this is the diagnostic skill): an RBAC denial means the request never reached admission; a VAP denial returns a policy `message:`. Compare the `kubectl` error text for the direct-writer apply (Break D) versus a receiver apply with a broken invariant (Breaks A–C) — they fail at different layers.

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

## 18. Real VM Validation — GitHub-hosted runner

Run the complete lab on the disposable GitHub-hosted Ubuntu 24.04 VM using the [Kind admission workflow](https://github.com/msellamiTN/DevSecOps-courses/actions/workflows/module04-kind-integration.yml) and [PostgreSQL-to-Kubernetes effect workflow](https://github.com/msellamiTN/DevSecOps-courses/actions/workflows/module04-postgres-kind-effect.yml). These workflows create a real Kind Kubernetes 1.30 API server and PostgreSQL 16 service, execute positive and negative API requests, exercise response-loss recovery and idempotent replay, verify stale-token rejection and resourceVersion updates, then clean up the test Deployment and cluster.

Record the exact commit SHA, workflow run URLs, runner image, tool versions, API-server version, PostgreSQL version, command results, runtime state and SHA-256 evidence artifact. The workflows use synthetic identities and data only. Windows/WSL2 is not claimed for this Kubernetes lab; no learner-owned VM or self-hosted runner is required.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L04-04/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

The learner proves the Kubernetes API-server admission boundary on a real disposable cluster, explains the separate database fencing guarantee, demonstrates all required negative cases and submits sanitized workflow evidence.
