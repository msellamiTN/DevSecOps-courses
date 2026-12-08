# L05-04 — Policies as Code with OPA/Conftest

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (grader verified locally; VM not run) · Practitioner · 2.5 hours

## 1. Business Scenario
SecureBank's deployment rules ("no mutable tags, no privileged containers, non-root only") currently live in reviewers' heads. Policy as code moves them into versioned, testable Rego — the same file that runs in CI, blocks a bad manifest in review, and produces the violation report auditors read.

> **Release project — Phase 5/5 — Secure pipeline & release.** L05-01 hardened the workflow; now its *rules* become executable code. **In:** `fixtures/` secure + insecure Deployments. **Out:** `policy/securebank.rego` + violation/pass evidence — the declarative counterpart to L04-04's admission-time CEL enforcement. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Write Rego deny rules (non-root, digest-pinned image, non-privileged), prove conftest flags the insecure manifest, and prove the secure manifest passes the same policy.

> **You will produce:** `practice/policy/securebank.rego` (3 deny rules), `practice/conftest-report.json` (violations on insecure), `practice/conftest-pass.txt` (clean on secure).

> **Depends on:** L04-04's admission concepts (CEL VAP). Feeds: the violation report is evidence L05-02's manifest can bind.

## 3. Learning Objectives
- Express deployment invariants as Rego `deny` rules.
- Run `conftest test` and interpret structured violations.
- Prove a policy bidirectionally: it must fail the bad input AND pass the good one.
- Position PaC vs. admission: same rules, different enforcement point (CI-time vs API-time).

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Man[Deployment YAML] --> CT[conftest test<br/>-p policy/]
  Rego[policy/securebank.rego<br/>deny rules] --> CT
  CT -->|violations| Rep[conftest-report.json<br/>CI gate: fail]
  CT -->|clean| Pass[conftest-pass.txt<br/>proceed to apply]
  Pass --> K8s[L04-04 admission:<br/>same rules enforced at API time]
```
Policy-as-code shifts enforcement left — the manifest is rejected *before* reaching the cluster, with a machine-readable report instead of a runtime denial.

## 5. Prerequisites
`conftest` binary (or `opa`) — install via `go install github.com/open-policy-agent/conftest@latest`, the release binary, or `brew install conftest`. Python 3.12+ for the grader.

## 6. Starter Environment
- `fixtures/insecure-deployment.yaml`: `latest` tag, `privileged: true`, `runAsNonRoot: false` — all three violations.
- `fixtures/secure-deployment.yaml`: digest-pinned, non-root, read-only rootfs, resource limits — clean.
- `starter/policy/securebank.rego`: the runAsNonRoot rule done; two TODOs.
- `solution/policy/securebank.rego`: all three rules.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant M as K8s manifest
    participant O as OPA/conftest
    participant R as securebank.rego
    Dev->>R: deny rules (runAsNonRoot, digest, caps)
    M->>O: conftest test -p policy
    O->>R: evaluate input vs deny rules
    alt violation
        R-->>O: deny msgs
        O-->>Dev: FAIL with message
    else compliant
        R-->>O: no denies
        O-->>Dev: PASS — deployable
    end
```
Rego `deny contains msg if { ... }` fires once per violation — rules are additive, so three rules produce three findings. `some c in input.spec.template.spec.containers` iterates containers; `sprintf` builds the audit message. The same invariants L04-04 enforces as CEL `ValidatingAdmissionPolicy` live here as Rego — declarative policy is the shared language; the engine differs by enforcement point.

> **Deck variant (lab 05.2):** the deck's "Politiques as code" (2,5 h) — same OPA/Conftest toolchain on the release pipeline.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Stage the policy

- **Target file:** `practice/policy/securebank.rego`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L05-04 2>/dev/null || git switch practice/L05-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"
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


Create `practice/policy/securebank.rego` — copy this code:

```rego
package main

# Deny containers that do not run as non-root.
deny contains msg if {
	some c in input.spec.template.spec.containers
	not c.securityContext.runAsNonRoot
	msg := sprintf("container %q must set securityContext.runAsNonRoot=true", [c.name])
}

# TODO: add a rule denying images not pinned by digest
# TODO: add a rule denying containers with elevated securityContext capabilities
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made file instead of pasting</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/starter/policy/securebank.rego" "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"/
```

</details>

### Task 2 — Add the digest-pin and privileged deny rules

- **Target file:** `practice/policy/securebank.rego`

Complete the two TODOs — paste both rules after the existing `runAsNonRoot` rule:

```rego
deny contains msg if {
	some c in input.spec.template.spec.containers
	not contains(c.image, "@sha256:")
	msg := sprintf("container %q image %q must be pinned by digest (@sha256:)", [c.name, c.image])
}

deny contains msg if {
	some c in input.spec.template.spec.containers
	c.securityContext.privileged
	msg := sprintf("container %q must not set securityContext.privileged=true", [c.name])
}
```

The second rule catches `privileged: true` in the insecure fixture — three violations total on Task 3.

<details>
<summary>Rego version note</summary>

`deny contains msg if` is Rego v1 syntax (conftest ≥0.49, default). On older conftest use `deny[msg] { ... }`. Check `conftest --version` if rules silently don't fire.

</details>

### Task 3 — Prove the policy flags the insecure manifest

- **Target file:** `practice/conftest-report.json`

```bash
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" \
  -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy" --output json \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/conftest-report.json"
```

Expect all three violations in `failures`.

### Task 4 — Prove the secure manifest passes

- **Target file:** `practice/conftest-pass.txt`

```bash
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/secure-deployment.yaml" \
  -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy" \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/conftest-pass.txt"
```

A policy that fails everything teaches nothing — the pass case proves your rules are *selective*.

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/validation/verify.py" --target practice | tee "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why does the lab demand *both* a fail and a pass capture?
2. What does PaC in CI add on top of L04-04's admission-time VAPs?

## 10. BREAK — Controlled Failure
**Step 1 — Back up your policy, then weaken the digest rule so `latest` slips through:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego" /tmp/securebank.rego.bak
sed -i 's/@sha256:/:1.0.0/' "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego"
```

**Step 2 — Re-test the insecure fixture:**

```bash
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"
```

Expected: the image is still `securebank-api:latest` but the digest rule no longer fires → violations drop to 2.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore `@sha256:` from the backup:**

```bash
cp /tmp/securebank.rego.bak "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego"
```

**Step 2 — Re-run both conftest captures:**

```bash
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"   # violations back to 3
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/secure-deployment.yaml" -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"     # still clean
```

**Step 3 — Confirm the grader:**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/validation/verify.py" --target practice
```

Expected: `LAB SCORE: 5/5 PASS`. The lesson: a policy change silently widens what's admissible — treat the rego diff like a security review.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why express these rules in Rego *and* CEL rather than choosing one? What can't conftest see that admission control can (hint: live cluster state, identity, fencing tokens)?

## 13. CHALLENGE — Independent Engineering
Extend the policy: require `resources.limits` on every container and a `data2ai.io/component` label — then wire `conftest test` into the L05-01 workflow so the gate runs in CI.

## 14. SOLUTION — Reference Implementation
`solution/policy/securebank.rego` shows all three rules; the violation messages there are what the report captures. Rule *wording* is yours — the graded property is coverage.

## 15. CLEANUP
```bash
# nothing running — conftest is a one-shot evaluator
```

## 16. Evidence Checklist
- [ ] `practice/policy/securebank.rego` — 3 deny rules
- [ ] `practice/conftest-report.json` — >=1 failures on insecure fixture
- [ ] `practice/conftest-pass.txt` — secure fixture passes
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *Rules don't fire*: Rego v1 requires `if` + `contains` — on old conftest the v0 syntax `deny[msg]` is needed; check version first.
- *YAML parse errors*: conftest infers format from extension — keep `.yaml`.

## 18. GitHub-Hosted VM Validation
**Recorded run — 2026-12-08 (authoring):** grader verified locally — empty `practice/` fails (0/5), `solution/` passes 5/5, `starter/` fails (1/5). VM run: **NOT RUN** — requires conftest binary.

## Definition of Done
Three deny rules; insecure manifest flagged, secure passes; grader 5/5.
