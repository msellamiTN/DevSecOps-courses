# L05-06 — GitLab CI DevSecOps Pipeline (SecureBank)

The same release pipeline as **L05-05**, re-implemented in **GitLab CI**:
a self-hosted GitLab CE + runner on the VM, and a `.gitlab-ci.yml` that
runs the full DevSecOps chain — secrets scan → SAST → build → image gate
→ SBOM → Vault fetch → DAST → signature → Dependency-Track → **human
release gate**.

> Twin lab of `L05-05-jenkins-devsecops-pipeline`. Do that one first —
> this lab compares orchestrators, not tools.

## Mission

SecureBank's release team is evaluating GitLab CI as a Jenkins
alternative. Port the hardened pipeline: every gate must still exist,
evidence must still flow, and a human must still approve the digest
before promotion. The tools are identical — only the orchestration
vocabulary changes.

## Objectives

- Deploy a self-contained GitLab CE + runner stack on the VM
- Express the 9 security controls as GitLab stages/jobs
- Use masked & file-type **CI/CD variables** instead of Jenkins credentials
- Wire a **`when: manual`** release gate (GitLab's `input` step)
- Emit the same evidence bundle via **job artifacts**

## Jenkins ↔ GitLab mapping

| Jenkins (L05-05) | GitLab CI (this lab) |
|---|---|
| `Jenkinsfile`, declarative stages | `.gitlab-ci.yml`, `stages:` + jobs |
| `agent any` + mounted `docker.sock` | runner `docker` executor + socket volume |
| `credentials('vault-token')` | masked **CI/CD variable** `VAULT_TOKEN` |
| `credentials('cosign-key')` | **file-type** variable `COSIGN_KEY` |
| `input ok:'Promote'` | `when: manual` job |
| `archiveArtifacts 'evidence/**'` | `artifacts: paths: [evidence/]` (flows downstream) |
| `post { always { … } }` | `after_script:` + `artifacts: when: always` |
| `pollSCM` | push triggers a pipeline natively |

## Pipeline design

`secrets-scan → sast → build → scan → sbom → secrets → dast → sign → publish → release-gate`

Same invocations, same evidence names (`gitleaks.json`, `sast.json`,
`image-id.txt`, `trivy.json`, `sbom.cdx.json`, `vault-read.json`,
`zap-baseline.json`, `image.sig`, `dtrack-upload.json`,
`evidence.sha256`) — the L05-05 per-stage guide applies verbatim to the
tool calls.

## Prerequisites

- The **`pipeline` VM** (L05-05 runbook — `vagrant up pipeline
  --no-provision` → `resize-pipeline-disk.ps1` → `vagrant provision
  pipeline`). ≥ 10 GB RAM: GitLab CE alone wants ~3–4 GB.
- The **L05-05 platform services up** (Vault `:8200`, Dependency-Track
  `:8081/8082`) — the GitLab jobs reach them at `127.0.0.1` via the
  runner's `network_mode = host`, exactly like the Jenkins siblings.

## BUILD

### Step 0 — enter the VM and set up

```bash
vagrant ssh pipeline
cd ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline
cp starter/docker-compose.yml practice/docker-compose.yml
cp starter/.env.example practice/.env
mkdir -p practice/init && cp starter/init/gitlab-init.sh practice/init/
cp starter/.gitlab-ci.yml practice/
```

### Task 1 — bring the GitLab stack up

```bash
cd practice && docker compose up -d
docker logs -f data2ai-gitlab-init     # wait for "[gitlab-init] done"
```

GitLab needs **3–10 min** to boot (Omnibus). `gitlab-init` then:
creates the root PAT → project `securebank-api` → registers an instance
runner (docker executor, socket, host network) → seeds masked CI
variables `VAULT_TOKEN` / `DTRACK_API_KEY` / `COSIGN_KEY` pulled from the
L05-05 platform.

Open `http://<vm-ip>:8929` — login `root` / `GITLAB_ROOT_PASSWORD`.
Check **Admin → CI/CD → Runners**: your `docker-sock` runner is green,
and **securebank-api → Settings → CI/CD → Variables** shows the three
masked vars.

### Task 2 — push the unsafe starter, watch it "pass"

```bash
git clone http://<vm-ip>:8929/root/securebank-api.git   # user root / your password or PAT
cd securebank-api
mkdir -p app rules
cp -r ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/observability/securebank-api/* app/
cp ~/DevSecOps-courses/labs/L03-01-sast-semgrep/rules/python-security.yml rules/
cp ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline/starter/.gitlab-ci.yml .
git add -A && git commit -m "starter pipeline" && git push
```

Open **Build → Pipelines** — the push triggered a run. It goes **green**
with a hardcoded token, a `:latest` tag and zero gates. List every
missing control before Task 3.

### Task 3 — rebuild `.gitlab-ci.yml` stage by stage

Edit, commit, push — every push re-runs the pipeline (instant feedback
loop, faster than Jenkins' restart seed). The starter's flaws → the
hardened pattern:

| Flaw | Hardened GitLab pattern |
|---|---|
| `DEPLOY_TOKEN` plaintext in `variables:` | masked CI variable, referenced as `$NAME` only |
| `securebank-api:latest` | `TAG: b$CI_PIPELINE_IID` — immutable per pipeline |
| one job echoing the secret | 10 stages, each a job with its own `image:` |
| failure tolerated (`|| true`) | `--exit-code 1` / `--error` hard gates |
| nothing persisted | `artifacts: paths: [evidence/]` on every job |

The per-invocation detail is identical to L05-05 — reuse its **stage-by-
stage build guide**; only the wrapper changes (`image:` per job instead
of `$DOCKER_RUN`, CI variables instead of `withCredentials`).

### Task 4 — run and approve the gate

Push the hardened `.gitlab-ci.yml`. Watch **Build → Pipelines → your
run**: jobs go green in stage order until the pipeline **pauses on
`release-gate`** (manual job — play button ▶). Click it → approve →
pipeline completes. Download the artifacts of `seal-evidence` and verify
`evidence.sha256` — the same sealed bundle as L05-05.

A real run of the hardened pipeline, end to end:

![Pipeline history — hardened runs go green after the debugging rounds](assets/l05-06-pipelines-history.png)
![Pipeline #8 — all ten stages green in DAG order](assets/l05-06-pipeline8-stages.png)
![Jobs — release-gate paused as a manual job (play button), then approved](assets/l05-06-jobs-manual-gate.png)

## VALIDATE

```bash
cp /path/to/your/.gitlab-ci.yml ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline/practice/
cd ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline
python3 validation/verify.py --target practice    # → LAB SCORE: 10/10 PASS
```

Then revert to the starter skeleton, re-grade, and confirm it **fails** —
a green pipeline is not evidence of a secure release.

## Troubleshooting

- **GitLab never finishes booting** — normal up to ~10 min; if longer,
  check RAM (`free -g` — GitLab wants ≥ 3 GB free).
- **Pipeline stuck "pending"** — runner unregistered or offline: `docker
  exec data2ai-gitlab-runner gitlab-runner verify` and re-run
  `gitlab-init`.
- **`fatal: could not read Username`** on clone — use `root` +
  `GITLAB_ROOT_PASSWORD`, or `oauth2:$GITLAB_PAT` as user.
- **Job can't reach `127.0.0.1:8200`/`:8081`** — runner needs
  `network_mode = host` (init sets it); confirm in Admin → Runners →
  runner details, or `/etc/gitlab-runner/config.toml` in the container.
- **Masked variable "not masked"** — GitLab refuses masking for values
  with whitespace/newlines; use a file-type variable instead.
- **`gitlab/gitlab-ce:17.5.2-ce.0` pull fails** — pin any real CE tag;
  the init flow only needs GitLab ≥ 16.0.

## EXPLAIN

1. Why is a mounted docker socket on the runner equivalent to Jenkins'
   sibling-container model — and what does it imply about isolation?
2. GitLab masked variables vs Jenkins credentials — same scoping
   guarantees? Where does masking actually apply?
3. Why does `when: manual` pause a pipeline but not block the queue the
   way Jenkins' `input` holds an executor?
4. Artifacts flow downstream automatically — what does that change
   versus `$EVIDENCE` on a shared host path?

## CHALLENGE

Add `needs:` between jobs to parallelize independent stages (sbom ∥
trivy-gate, sign ∥ dast) while keeping the trust order for the gates.
