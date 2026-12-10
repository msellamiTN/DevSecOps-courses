# Data2AI Academy — GitHub-Hosted VM Validation Protocol

**Applies to every module, lab and integrated capstone.** GitHub-hosted Actions runners are the course's disposable execution VMs. No learner-owned VM or self-hosted runner is required for the course validation baseline.

## 1. Validation gates

| Gate | Environment | Meaning |
|---|---|---|
| G0 — Static | Exact repository checkout | Schemas, formatting, source and documentation checks |
| G1 — Automated CI | GitHub Actions | Unit tests, deterministic fixtures, security and policy checks |
| G2 — Runtime VM | GitHub-hosted `ubuntu-24.04` or applicable Windows runner | Actual commands, processes, containers, APIs and ephemeral services |
| G3 — Operational | GitHub-hosted VM plus required ephemeral services | End-to-end behavior, Break/Fix, recovery, idempotency and verified cleanup |
| G4 — Cohort | Instructor/learner pilot | Pedagogy, timing, reproducibility and feedback; required for READY |

A GitHub-hosted runner is a real VM for G2/G3 when the lab executes its actual commands and services. A mocked unit test is G1 only. A Windows runner proves only the Windows components actually exercised; it does not imply Windows 11 + WSL2 + Docker Desktop compatibility. Use the runner profile declared by each lab.

## 2. Supported GitHub-hosted runner profiles

| Profile | Intended use | Constraints |
|---|---|---|
| WS-LINUX-2404 | Clean Ubuntu 24.04 VM | OS release, kernel, CPU/RAM/disk, Git, Docker Engine, Compose, required lab tools and daemon readiness |
| WS-WIN11-WSL2 | Clean Windows 11 VM with WSL2 and Docker Desktop | Windows build, WSL version/status, distro release, Docker Desktop/client/server, Compose, Git, PowerShell policy and host↔WSL↔container networking |
| WS-WIN11-HYPERV-VAGRANT | Windows with Hyper-V + Vagrant guest (`env/vagrant/`, `boxen/ubuntu-24.04`) | Vagrant/provider versions, box version, VM CPU/RAM, guest OS release, `~/toolchain-versions.txt` contents, snapshot/restore behavior. May substitute for WS-WIN11-WSL2 — inside the guest it is a full Linux env; record which profile ran. **Recorded 2026-12-07**: `vagrant up` succeeded on two M2i formateur hosts (Vagrant 2.4.9, Hyper-V, Default Switch DHCP). Guest `devsec` (Ubuntu 24.04, `devsec.mylab` via devsec-hosts, `~/formation` scripts). `installer.sh socle` → docker.io Engine 29.1.3 + compose; `hello-world` pulled+ran; repo cloned in-guest. First-run defects found+fixed: boxen box (generic has no hyperv build), provisioner paths, ps1 cp1252 parse. Snapshot/restore: not yet exercised |
| `ubuntu-24.04` | Docker, Vault, Terraform, Trivy, Semgrep, pip-audit, ZAP, Kind and PostgreSQL integration | Record runner image/build, architecture, CPU/memory/disk and tool versions |
| `windows-latest` / `windows-2022` | Windows-specific scripts, cross-platform Python tests and policy validators | Do not claim WSL2 or Docker Desktop unless explicitly installed and tested |

Use disposable services and synthetic identities. Cloud labs may use only short-lived GitHub OIDC identity into a dedicated sandbox account with least privilege, budgets and cleanup controls. If cloud credentials are unavailable, mark that cloud-specific criterion BLOCKED—not PASS.

## 3. Mandatory execution sequence for every lab

1. Checkout the exact commit SHA and record the workflow run URL.
2. Record runner label, OS image/build, architecture, CPU, memory, disk and network profile.
3. Install or verify exact pinned tool versions; verify downloaded tool checksums where practical.
4. Follow the learner README from the first command. Do not use instructor-only shortcuts or pre-existing state.
5. Execute the positive path against actual local services, containers or APIs—not only mocks.
6. Execute every controlled Break/Fix case and assert the expected rejection reason.
7. Apply remediation and rerun the positive path.
8. Verify runtime state and operational invariants, not only process exit codes.
9. Repeat critical operations when idempotency or recovery is part of the lab.
10. Remove processes, containers, volumes, temporary credentials and test resources; verify cleanup.
11. Upload sanitized evidence with bounded retention and record SHA-256 hashes.

## 4. Evidence contract

Each run should retain an artifact named:

~~~text
data2ai-evidence-<lab-id>-<runner-profile>-<commit-short-sha>
~~~

Recommended contents:

~~~text
manifest.txt
preflight.txt
commands.log
runtime-state/
break-fix/
cleanup.txt
SHA256SUMS
~~~

The manifest records lab ID, repository, branch, full commit SHA, UTC timestamps, workflow/run URL, runner label/image, OS/build, architecture, CPU/RAM/disk, tool versions, command exit codes, acceptance results, cleanup outcome and limitations.

Never upload `.env`, credential stores, tokens, passwords, private keys, unrestricted shell history, personal data or confidential client data. Redact sensitive host/network details. Hash retained evidence with SHA-256.

## 5. Safety and reliability

- Use synthetic data, disposable identities and ephemeral services.
- Never run exploit, DAST or destructive exercises against production or shared infrastructure.
- Use least privilege and bounded workflow timeouts.
- Pin actions and security-sensitive tool versions.
- Every created resource needs an owner and cleanup step. Cleanup failure means FAIL.
- Never use persistent production credentials on public-repository runners.
- GitHub-hosted runner state is disposable; sanitized workflow artifacts are the retained evidence.

## 6. Acceptance record

~~~json
{
  "lab_id": "LXX-YY",
  "commit": "<full-git-sha>",
  "runner": {
    "label": "ubuntu-24.04",
    "os_image": "<observed-image>",
    "architecture": "<observed-architecture>",
    "run_url": "<workflow-url>"
  },
  "gates": {
    "static": "NOT_RUN",
    "ci": "NOT_RUN",
    "runtime_vm": "NOT_RUN",
    "operational": "NOT_RUN",
    "cohort": "NOT_RUN"
  },
  "criteria": [
    {
      "id": "AC-01",
      "description": "Observable functional or security requirement",
      "result": "NOT_RUN",
      "evidence": null
    }
  ],
  "cleanup": "NOT_RUN",
  "limitations": []
}
~~~

Use only observed values. Never pre-fill PASS. A mocked test cannot be reported as runtime VM evidence.

## 7. GitHub-hosted execution matrix

These results are tied to the cited workflow runs; the current integration-head rerun must also pass before the consolidated release gate is closed.

| Module | Lab | Runner | Recorded result | Operational evidence |
|---|---|---|---|---|
| 00 | L00-01 | ubuntu-24.04 | PASS — [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) | Docker runtime, Break/Fix, recovery and evidence |
| 00 | L00-02 | ubuntu-24.04 | PASS — [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) | STRIDE model and negative fixture |
| 00 | L00-03 | ubuntu-24.04 | PASS — [Run #47934335396](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934335396) | Custom Data2AI secret rule, clean rescan, pre-commit block, signed commit, grader 4/4 |
| 00 | L00-04 | ubuntu-24.04 | PASS — [Run #47934924578](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578) | Non-root UID 10001, healthy endpoint, restricted runtime, cleanup, grader 5/5 |
| 01 | L01-01..03 | ubuntu-24.04 | PASS — [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) | Vault, AppRole and application secret retrieval |
| 02 | L02-01..03 | ubuntu-24.04 | PASS — [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) | Trivy, hardened container, Terraform and Kubernetes IaC |
| 03 | L03-01..03 | ubuntu-24.04 | PASS — [Run #47830555873](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47830555873) | Semgrep, pip-audit and ZAP passive scan |
| 04 | L04-01..03 | ubuntu-24.04 | Technical jobs PASS — [Run #47832093028](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832093028); full Academy run had a documentation-link failure, corrected and rerun pending | SBOM, Cosign, provenance, VEX and PostgreSQL checks |
| 04 | L04-04 admission/RBAC | ubuntu-24.04 + Kind 1.30 | PASS — [Run #47832092716](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092716) | CEL, admission allow/deny, scale denial and RBAC |
| 04 | L04-04 PostgreSQL effect | ubuntu-24.04 + PostgreSQL 16 + Kind 1.30 | PASS — [Run #47832092958](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47832092958) | Response-loss recovery, effect replay, stale-token rejection, resourceVersion patch and cleanup |
| 05 | L05-01 | ubuntu-24.04 | PASS — [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610) | Workflow policy positive/negative checks |
| 05 | L05-02 | ubuntu-24.04 | PASS — [Run #47828759617](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759617) | Evidence integrity and fail-closed CLI |
| 05 | L05-05 Jenkins pipeline | WS-WIN11-HYPERV-VAGRANT (`pipeline` VM) | PASS — recorded 2026-12-10, builds #7–#9 `Finished: SUCCESS` incl. UI-driven #8 (Promote at release gate) | Full chain gitleaks→semgrep→build→trivy→SBOM→Vault→ZAP→cosign→DTrack→human gate; screenshots in `labs/L05-05-jenkins-devsecops-pipeline/assets/` |
| 05 | L05-06 GitLab CI pipeline | WS-WIN11-HYPERV-VAGRANT (`pipeline` VM) | PASS — recorded 2026-12-10, pipeline #7 `success` (11/11 jobs incl. `when: manual` release gate played via API); grader 10/10 | Same SecureBank chain as L05-05 on gitlab-ce 17.5.2 + docker-executor runner; fixed live: pipefail, sibling-mount docker cp, Rekor egress, per-image uid |
| 06 | L06-05 Secure AgentOps | WS-WIN11-HYPERV-VAGRANT (`pipeline` VM) | PASS — recorded 2026-12-10, compose stack live; `verify.py` PASS (17 required files, 28/28 unit tests) | Allowed/denied/401 runs, full approval flow (403 self-approve → supervisor approve → simulated → replay denied), `agent_*` metrics, traces in Tempo via OTel collector; fixed live: internal-network port publishing, host port 8080 collision, OTel contrib tag, Tempo 3.x config, OTLP receiver endpoints. **Real-agent stack rerun (commit `4e0abfa`+)**: Vault KV `secret/agent/*` seeds api-tokens + gitlab PAT + llm creds (`vault-init` one-shot, `agent-read` policy, scoped token via `agent-token` volume); `healthz` reports `secrets:vault`, `memory:sqlite`, `mode:llm`; bearer auth resolved from Vault; `gitlab.pipeline_status` real REST call → `root/securebank-api` pipeline #8 `success` via `host.docker.internal:8929`; `/agent/memory` durable run history survives `docker restart`; pending approval issued pre-restart still approved post-restart (SqliteApprovalStore); `AGENT_PLANNER=llm` → OpenAI-compatible `chat/completions` mock proposed `balance.read`, gateway authorized, tool executed. **Sovereign stack rerun (commit `21c9166`+, fully zero external APIs)**: `model-init` one-shot downloaded `unsloth/Qwen3-0.6B-GGUF` `Qwen3-0.6B-Q4_K_M.gguf` (378 MB) via `agentops-edge` egress; `llama.cpp:server` (CPU) loaded it → `data2ai-agent-llm` **healthy**, OpenAI-compatible `/v1/chat/completions` on `127.0.0.1:8799`; HF TEI `cpu-1.10` downloaded ONNX weights for `BAAI/bge-reranker-base` (~40 s) → `data2ai-agent-ranker` **Ready** on `ranker:80`; `healthz` → `{"status":"ok","mode":"llm","secrets":"vault","memory":"sqlite","ranker":"tei"}`; sovereign run `POST /agent/run` (*"what is the balance of account ACCT-1001 please"*, no regex pattern) → **200**, Qwen3-0.6B produced `balance.read` plan, `tool_gateway_decision:"allowed"`, tool returned 1250 TND; direct `POST /rerank` → **200** scores 0.9987/0.9646. Fixed live: `LLMPlanner` default timeout 15 s → 60 s (`49d4174`, `LLM_TIMEOUT_SECONDS`) — 15 s timed out under CPU saturation (fail-closed `denied: llm_unreachable` worked correctly); later raised 60 s → 180 s (`2680799`) — Qwen3-0.6B needs 90-120 s end-to-end at ~4-5 tok/s. VM sizing note: 9.7 GiB RAM / 0 swap was tight with TEI+llama.cpp+GitLab+Jenkins (load ~60 during warmup; dockerd stalls several minutes — wait, don't interrupt); ranker re-downloads weights on recreate if the `ranker-cache` volume is dropped. **Post-validation**: VM resized to 30 GB (`Set-VMMemory`; Vagrantfile `PIPE_MEMORY` default 10240→30720, commit `cc8ef5c`) — real reboot verified: all `unless-stopped` containers auto-recovered, `healthz` green (`mode:llm`, `ranker:tei`), llm served `/v1/models` with no re-download (GGUF + TEI weights persisted in `agent-models`/`ranker-cache` volumes) |
| 05 | Integrated capstone | ubuntu-24.04 | IN PROGRESS | Aggregate release decision and evidence artifact |

VEX tests also have Windows runner coverage in the Academy workflow. This does not claim that Docker/Kubernetes labs have been executed on Windows.

## 8. VALIDATED and READY status gates

A lab is **VALIDATED** when G0, G1, G2 and applicable G3 checks pass on its declared GitHub-hosted runner profile, with retained sanitized evidence and successful cleanup. Do not infer Windows support from Linux results or vice versa.

A module is **READY** only after instructor review, learner challenge review, security review and cohort pilot (G4). A green CI workflow alone does not make a module READY.

## 9. Continuous progression

A failure must be diagnosed and corrected, then rerun on a fresh GitHub-hosted VM at a new exact commit. Continue independent module work while blocked integration work is repaired. Keep PRs in their intended state; do not merge before all release gates pass.
