# L02-03 — Scan Terraform and Kubernetes IaC

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Practitioner** · **150 minutes**

## 1. Business Scenario

SecureBank's infrastructure repository contains broad network exposure and a workload configured with excessive privileges. An `0.0.0.0/0` ingress rule and a `privileged: true` pod spec are typical code-review escapes that a scanner catches before deployment.

> **Release project — Phase 2/5 — Build & harden.** The image is only half the blast radius: the Terraform network (`0.0.0.0/0`) and privileged pod must meet the same bar before deploy. **In:** insecure TF + K8s fixtures. **Out:** remediated `main.tf` + `deployment.yaml` — the manifests Phase 4's cluster will enforce. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Use Trivy configuration scanning on local synthetic fixtures, remediate the Terraform and Kubernetes definitions and prove the intended properties.

> **You will produce:** `practice/terraform/main.tf` + `practice/kubernetes/deployment.yaml` (remediated IaC), `practice/validation-evidence.txt` (grader output), plus before/after scan reports.

> **Depends on:** L02-01 (Trivy v0.76.0). Feeds: the admission model these controls approximate is enforced live in L04-04.

## 3. Learning Objectives

- Explain IaC scanning and its limits.
- Scan Terraform and Kubernetes before deployment.
- Remediate public network exposure and privileged workloads.
- Apply Kubernetes pod security context controls.
- Distinguish static findings from runtime posture.

## 4. Architecture and Trust Boundaries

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

## 5. Prerequisites

- Trivy pinned to the course toolchain (see L02-01 prerequisites — v0.76.0).
- **Terraform CLI** from the official HashiCorp apt repository:

  ```bash
  sudo apt-get install -y gnupg software-properties-common
  curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(. /etc/os-release && echo "$VERSION_CODENAME") main" \
    | sudo tee /etc/apt/sources.list.d/hashicorp.list
  sudo apt-get update && sudo apt-get install -y terraform
  terraform version   # verified with v1.17.x
  ```

- **kubectl client** (used only as a manifest sanity tool — no cluster needed):

  ```bash
  curl -fsSL "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" -o /tmp/kubectl
  sudo install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl
  kubectl version --client
  ```

- Local synthetic fixtures only. No cloud credentials or cluster are required.

## 6. Starter Environment

- `starter/terraform/main.tf` — security group with `0.0.0.0/0` ingress.
- `starter/kubernetes/deployment.yaml` — privileged, non-root-less workload.
- `practice/` — your working copies.
- `solution/` — instructor reference (inspect only after the grader passes).
- `validation/verify.py` — local self-grader.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant TF as main.tf
    participant K8s as deployment.yaml
    participant T as trivy config
    Dev->>TF: insecure SG (0.0.0.0/0)
    Dev->>K8s: privileged container
    TF->>T: scan
    K8s->>T: scan
    T-->>Dev: AVD findings (open ingress, privileged)
    Dev->>TF: narrow CIDR
    Dev->>K8s: runAsNonRoot + drop caps
    TF->>T: rescan → clean
```

Static scanners inspect declared configuration. They do not prove effective cloud permissions, runtime reachability, admission-controller behavior or drift. A scan does not replace plan review, cloud policy or runtime posture management.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Copy starter IaC to `practice/` and scan baseline

- **Working directory:** repository root
- **Target files:** `labs/L02-03-iac-security/practice/terraform/main.tf`, `practice/kubernetes/deployment.yaml` (create from `starter/`)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L02-03 2>/dev/null || git switch practice/L02-03   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes"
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


Create `practice/terraform/main.tf` — copy this code (intentionally insecure — you scan, then fix it):

```hcl
terraform {
  required_version = ">= 1.5.0"
}

# Intentionally insecure training fixture. Never apply this configuration.
resource "aws_security_group" "training_api" {
  name        = "securebank-training-api"
  description = "Intentionally insecure local scanning fixture"
  vpc_id      = "vpc-00000000"

  ingress {
    description = "SSH exposed to the internet (training anti-pattern)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform/main.tf"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform/main.tf")
```

Create `practice/kubernetes/deployment.yaml` — copy this code (privileged container — you fix it in Task 3):

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: securebank-training-api
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels:
      app: securebank-training-api
  template:
    metadata:
      labels:
        app: securebank-training-api
    spec:
      containers:
        - name: api
          image: securebank-api:training
          securityContext:
            privileged: true
            allowPrivilegeEscalation: true
            runAsUser: 0
          ports:
            - name: http
              containerPort: 8080
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes/deployment.yaml"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes/deployment.yaml")
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made fixtures instead of pasting</summary>

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/starter/terraform" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"/
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/starter/kubernetes" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"/
```

</details>

```bash
trivy config --format table "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"
```

### Task 2 — Remediate `practice/terraform/main.tf`

- **Target file:** `labs/L02-03-iac-security/practice/terraform/main.tf` (edit)
- **Goal:** Replace `0.0.0.0/0` ingress with a narrow private CIDR (e.g. `10.20.0.0/16`) and ensure `terraform fmt -check -recursive` + `terraform validate` pass.

### Task 3 — Remediate `practice/kubernetes/deployment.yaml`

- **Target file:** `labs/L02-03-iac-security/practice/kubernetes/deployment.yaml` (edit)
- **Goal:** Set `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, drop `ALL` capabilities, remove `privileged: true`, and define `resources.requests` and `resources.limits`.

<details>
<summary>Hint — Validating Terraform locally without cloud credentials</summary>

Run `terraform -chdir=`labs/L02-03-iac-security/practice/terraform` init -backend=false` before `terraform validate`. No cloud account is needed.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. `terraform validate` passed — why does that not prove the configuration is secure?
2. Which pod `securityContext` field stops a compromised process from gaining root?

Run the local grader, Terraform validation, and Trivy rescan against `practice/`:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/validation/verify.py" --target practice   | tee "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/validation-evidence.txt"
terraform -chdir="$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform" fmt -check -recursive
trivy config --format table "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"
```

Expected grader output:

```text
[PASS] Task 1 — Terraform main.tf removes 0.0.0.0/0 public ingress
[PASS] Task 2 — Kubernetes Deployment enforces runAsNonRoot & no privilege escalation
[PASS] Task 2 — Kubernetes Deployment enforces readOnlyRootFilesystem & resource limits
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Copy your remediated files so they stay intact:**

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice" /tmp/iac-broken
```

**Step 2 — Reintroduce one weakness at a time in the copy:**

```bash
# Break A — broad CIDR back to world-open:
sed -i 's#10.20.0.0/16#0.0.0.0/0#' /tmp/iac-broken/terraform/main.tf

# Break B — re-elevate the pod:
sed -i 's/privileged: false/privileged: true/; s/runAsNonRoot: true/runAsNonRoot: false/'   /tmp/iac-broken/kubernetes/deployment.yaml
```

**Step 3 — Rescan the broken copy:**

```bash
trivy config --format table /tmp/iac-broken; echo "exit=$?"
```

Expected: HIGH/CRITICAL findings reappear (public ingress AVD-*, privileged container KSV-*). Rule coverage varies by release; if no scanner rule detects a condition, document the gap and add a static assertion. Never claim detection without report evidence.

## 11. FIX — Diagnosis and Remediation

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

**Step 1 — Restore each control** — copy your remediated `practice/` back over `/tmp/iac-broken/` (or fix the copy in place):

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/"* /tmp/iac-broken/
```

**Step 2 — Rescan and compare before/after:**

```bash
trivy config --format table /tmp/iac-broken   # expect: 0 HIGH/CRITICAL
python3 "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/validation/verify.py" --target practice
```

Retain broken and fixed reports.

## 12. EXPLAIN — Engineering Reasoning

Explain why Terraform validate is not security validation, why static scan cannot prove runtime exposure, how admission controls complement repository scanning, and how exceptions avoid suppressing unrelated findings.

## 13. CHALLENGE — Independent Engineering

Design a secure Terraform network rule and Kubernetes workload for a new service. State trust boundary, ingress requirement, identity, runtime context, resource limits and evidence required before deployment. Include positive and negative tests.

## 14. SOLUTION — Reference Implementation

Instructor reference Terraform and Kubernetes files are under `solution/`; complete the challenge independently before inspecting them.

## 15. CLEANUP

No cloud resources are created. Remove generated files and local state: `rm -rf reports `labs/L02-03-iac-security/solution/terraform/.terraform`.

## 16. Evidence Checklist

- [ ] Trivy version and DB metadata.
- [ ] Starter scan and remediated scan reports.
- [ ] Terraform formatting and validation.
- [ ] Kubernetes security-context review.
- [ ] Break/Fix and scanner coverage-gap evidence.
- [ ] Cleanup verified.

## 17. Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| No findings | Rule coverage or parser differs | Inspect supported file types; use static assertions |
| Terraform validation fails | Providers not initialized or syntax invalid | Init with backend disabled; inspect diagnostics |
| Kubernetes schema warning | API version/field mismatch | Verify API schema |
| Scan fails | DB/network issue | Approved DB cache and provenance |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L02-03/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Learner identifies insecure IaC, remediates controls, validates scanner output and independent assertions, and explains static-scan limitations.
