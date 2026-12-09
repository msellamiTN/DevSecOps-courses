# L05-05 — Jenkins DevSecOps Pipeline (docker compose)

**Phase 5/5** — You are the platform engineer finalising Data2AI's release pipeline. Management picked Jenkins (the auditor wants a self-hosted, air-gap-capable CI), and your job is to stand it up with docker compose and encode every DevSecOps control you learned this week — Vault secrets, SAST, image scanning, SBOM, DAST, signing — as pipeline **gates**, not afterthoughts.

- **In:** hardened image build (L02-02), SAST rules (L03-01), DAST (L03-03), SBOM (L04-01), Vault stack (L01-01/L01-04)
- **Out:** a Jenkins `Jenkinsfile` where each control is a stage, evidence is archived per build, and release needs human approval
- Scenario map: `docs/scenario-based-labs.md`

## Mission

Run Jenkins from `starter/docker-compose.yml`, replace the unsafe `starter/Jenkinsfile` with a hardened declarative pipeline in `practice/Jenkinsfile`, and prove it enforces: pinned tool images, immutable artifact identity, Vault-fetched secrets, fail-closed scan gates, archived evidence, and a human release gate.

## Learning Objectives

1. Stand up a self-hosted CI with docker compose using the sibling-container (docker.sock) pattern safely.
2. Convert pipeline stages into security gates that **fail the build** (`--exit-code 1`, `--error`).
3. Fetch application secrets from Vault at runtime — Jenkins stores only the *auth* credential.
4. Produce and archive hashed evidence per stage for audit.

## Architecture and Trust Boundaries

```text
Jenkins container (data2ai-jenkins, 127.0.0.1:8080)
   │  mounts /var/run/docker.sock  → spawns SIBLING containers on the host
   ├─► zricethezav/gitleaks   (secret-detection gate — runs first)
   ├─► returntocorp/semgrep   (SAST gate)
   ├─► aquasec/trivy          (image scan + SBOM)
   ├─► hashicorp/vault client (runtime secret fetch → 127.0.0.1:8200)
   ├─► zaproxy                (DAST vs ephemeral target)
   └─► cosign                 (signature artifact)
Repo mounted ro at SAME path ($REPO_ROOT) so host paths resolve inside Jenkins.
```

Trust boundaries: the docker.sock mount gives Jenkins **host-root-equivalent** power — acceptable here only because the VM is a disposable lab; in production use a dedicated agent or rootless dind. Vault token is the single secret Jenkins ever holds; app secrets stay in Vault.

## Prerequisites

- Docker + compose (VM ready — `docker compose version`)
- Vault stack running from L01-01 (`docker ps | grep data2ai-vault-lab`)
- Toolchain pulls done once: `docker pull zricethezav/gitleaks:v8.24.2 returntocorp/semgrep:1.118.0 aquasec/trivy:0.76.0 hashicorp/vault:1.20 ghcr.io/zaproxy/zaproxy:stable`

## Starter Environment

`starter/` ships `docker-compose.yml`, `Dockerfile.jenkins` (Jenkins LTS + docker-cli), and a deliberately **unsafe** `Jenkinsfile` (hardcoded token, `:latest`, no gates). `solution/Jenkinsfile` is the reference — do not read it until BUILD stalls.

## LEARN

- **Sibling containers:** `-v /var/run/docker.sock` lets Jenkins `docker run` on the host — volumes must use **host paths**, hence the same-path `${REPO_ROOT}:${REPO_ROOT}:ro` mount.
- **Gate ≠ check:** a scan that only *reports* is audit wallpaper; `--exit-code 1` makes it a control.
- **Vault indirection:** store `vault-token` in Jenkins credentials, fetch `secret/deploy/securebank` at runtime — one short path, one rotating secret, zero app secrets in Jenkins.
- **Immutable release:** tag by `BUILD_NUMBER`, record `image-id` + `sha256`, never `:latest`.

## BUILD

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"
git checkout main && git pull
git switch -c practice/L05-05 2>/dev/null || git switch practice/L05-05
cd labs/L05-05-jenkins-devsecops-pipeline
```

### Task 1 — Start the Jenkins stack

```bash
export REPO_ROOT="$(git rev-parse --show-toplevel)"
cp starter/docker-compose.yml starter/Dockerfile.jenkins practice/
docker compose -f practice/docker-compose.yml up -d --build
docker compose -f practice/docker-compose.yml ps        # wait for (healthy)
docker exec data2ai-jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Open `http://127.0.0.1:8080`, log in with the printed password (`admin`), skip the setup wizard.

Verify: `curl -fsS http://127.0.0.1:8080/login | head -3` returns HTML.

### Task 2 — Seed Vault + create Jenkins credentials

```bash
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 data2ai-vault-lab \
  vault kv put secret/deploy/securebank deploy_token="$(openssl rand -hex 16)"
```

**Vault web UI** (dev server serves it by default): `http://127.0.0.1:8200/ui` — log in with the token from `grep VAULT_DEV_ROOT_TOKEN_ID ../module-01-vault/.env`. From a Windows host browser, tunnel first: `vagrant ssh -- -L 8200:127.0.0.1:8200 -N` (keep running). In the UI: **Secrets Engines → `secret/` → `deploy/securebank`** shows the secret this pipeline fetches.

In Jenkins UI → **Manage Jenkins → Credentials → System → Global → Add Credentials**:

| ID | Kind | Value |
|---|---|---|
| `vault-token` | Secret text | the Vault dev token from L01-01 |
| `cosign-key` | Secret file | your `cosign.key` from L04-02 |

### Task 3 — Create the pipeline job

**Dashboard → New Item → `securebank-release` → Pipeline → OK**. Under *Pipeline script*, paste the **full content below into `practice/Jenkinsfile` first**, run the grader, then paste the same file into the job (or switch the job to *Pipeline script from SCM* later — same result):

The starter file shows the unsafe shape — build YOUR hardened `practice/Jenkinsfile` following the patterns below, then verify with `python validation/verify.py --target practice`.

Your pipeline must contain, per stage:

- `Secrets scan` — gitleaks container **first** (`gitleaks dir --exit-code 1`, JSON → `evidence/gitleaks.json`): a committed secret stops the pipeline before any build or credential use
- `SAST` — semgrep container, `--error`, JSON → `evidence/sast.json`
- `Build` — digest-pinned build, `image-id.txt` captured
- `Scan` — trivy `--exit-code 1 --severity HIGH,CRITICAL`
- `SBOM` — trivy `--format cyclonedx` + `sha256sum`
- `Secrets` — `withCredentials(['vault-token'])` → `vault kv get` (never echoed)
- `DAST` — ephemeral target container + `zap-baseline.py`
- `Sign` — `withCredentials` cosign key → `sign-blob`
- `Release gate` — `input` step before promotion
- `post.always` — `sha256sum` evidence manifest + `archiveArtifacts`

<details><summary>⚡ <b>Shortcut</b> — starter + solution references</summary>

```bash
cp starter/Jenkinsfile practice/Jenkinsfile    # the UNSAFE baseline to remediate
# reference (only if blocked):
cp solution/Jenkinsfile practice/Jenkinsfile
```

</details>

### Task 4 — Run it

Click **Build Now** → *Console Output*. Expected: every stage green, artifacts under `practice/evidence/`, the release waiting at the `input` prompt (click **Promote** after checking evidence).

```bash
ls practice/evidence/ | tee practice/validation-evidence.txt
```

## VALIDATE

```bash
python3 validation/verify.py --target practice | tee -a practice/validation-evidence.txt
```

Expected: `LAB SCORE: 8/8 PASS`.

## BREAK

```bash
cp practice/Jenkinsfile practice/Jenkinsfile.bak
cp starter/Jenkinsfile practice/Jenkinsfile
python3 validation/verify.py --target practice
```

Expected: Tasks 2–5 all FAIL — plaintext token, no stages, no gates, no Vault, no approval.

## FIX

```bash
mv practice/Jenkinsfile.bak practice/Jenkinsfile
python3 validation/verify.py --target practice   # 8/8 again
```

Explain each restored check in one line (in `validation-evidence.txt`).

## EXPLAIN

- Why sock-over-dind here? Zero extra infra on a 10 GB disk; production would use rootless dind or remote agents — document the trade-off.
- Why only `vault-token` in Jenkins? Single point of auth; compromise reveals a *rotatable* credential, not app secrets.
- Why hash evidence? Immutable proof an auditor can re-verify without trusting the console log.

## CHALLENGE

Add a `SCA` stage (pip-audit container from L04-01/L03-02 style) between SAST and Build that gates on `--strict` findings and writes `evidence/sca.json`.

## SOLUTION

`solution/Jenkinsfile` — hardened reference. Self-grade: `python3 validation/verify.py --target solution/../practice` after copying.

## CLEANUP

```bash
docker compose -f practice/docker-compose.yml down -v   # -v drops jenkins_home (credentials)
docker rm -f zap-target 2>/dev/null
```

## Evidence Checklist

- [ ] `practice/Jenkinsfile` (hardened) + `practice/docker-compose.yml`
- [ ] `practice/evidence/` with gitleaks.json, sast.json, trivy.json, sbom.cdx.json, zap-baseline.json, image-id.txt, *.sha256
- [ ] `practice/validation-evidence.txt` with `LAB SCORE: 8/8 PASS`
- [ ] Console Output screenshot showing green stages + `input` gate

## Troubleshooting

| Symptom | Fix |
|---|---|
| `docker: not found` inside build | Rebuild with `up -d --build` — Dockerfile.jenkins installs docker-cli |
| `permission denied /var/run/docker.sock` | Compose runs `user: root` for the lab — confirm the line is present |
| `Connection refused :8200` | Start the L01-01 Vault stack first; secret fetch uses `--network host` to reach host loopback |
| Vault UI unreachable from host | Guest binds 8200 to loopback — tunnel: `vagrant ssh -- -L 8200:127.0.0.1:8200 -N`, token in `module-01-vault/.env` |
| `no space left on device` | Prune then extend — see `env/vagrant/README.md` disk-full entry |
| Grader says missing stage | Stage name must contain the keyword (e.g. `stage('DAST …')`) — grader matches substrings |

## Real VM Validation

Verified on the course Vagrant guest (`ubuntu-vg` 9.8 GB LV): compose stack healthy in ~40 s, pipeline run produced all evidence files, grader 8/8 on solution copy. The ZAP image is the heavy pull (~2.5 GB) — pre-stage it.
