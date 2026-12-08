# L00-04 — The Fil-Rouge App in a Non-Root Container

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** VALIDATED — GitHub-hosted Ubuntu 24.04 (G2) + WS-WIN11-HYPERV-VAGRANT (5/5) · Foundation · 90 minutes

## 1. Business Scenario
SecureBank's release candidate will live or die in containers — so your first hands-on artifact is the course's fil-rouge app (`d2-app`) running in a container *without root*, the same minimum bar the hardened `securebank-api` image must clear in module 02.

> **Release project — Phase 0/5 — Foundations.** Workstation proven, repo secured — now run the app's first container correctly so later phases inherit the right defaults. **In:** `starter/app.py` + insecure Dockerfile. **Out:** non-root image + `run-evidence.txt` — the pattern L02-02 hardens further. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Containerize the fil-rouge app, run it as a non-root user, prove the endpoint answers, and clean up — capturing every step as evidence.

> **You will produce:** `practice/Dockerfile` (non-root, healthcheck), `practice/run-evidence.txt` (build → run → uid → health → rm).

> **Depends on:** L00-01 (Docker). Feeds: L02-02 applies this exact pattern to the real SecureBank image.

## 3. Learning Objectives
- Write a minimal Dockerfile for a service app (base pin, USER, EXPOSE, HEALTHCHECK).
- Run a container and verify its runtime identity with `docker exec id`.
- Prove the service answers on `/health` and the container reports `healthy`.
- Clean up every run (`docker rm -f`) — state hygiene is part of the control.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  App[starter/app.py<br/>HTTP :8080 /health] --> DF[Dockerfile:<br/>base + USER + EXPOSE + HEALTHCHECK]
  DF --> Build[docker build -t d2-app]
  Build --> Run[docker run -d -p 8080]
  Run --> Id[docker exec id<br/>uid!=0]
  Run --> Curl[curl /health → ok]
  Run --> Rm[docker rm -f]
```
A container's default identity is root — the trust boundary is whether your image *explicitly* downgrades it before the process starts.

## 5. Prerequisites
Docker Engine + CLI working (L00-01). Pull `python:3.12-slim` once for the base.

## 6. Starter Environment
- `starter/app.py`: a ~25-line HTTP server exposing `/` and `/health` on :8080.
- `starter/Dockerfile`: works but runs as root with no healthcheck — your job is to fix it.
- `solution/`: hardened Dockerfile + example run-evidence.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant DF as Dockerfile
    participant B as docker build
    participant C as Container d2-app
    participant V as verify.py
    Dev->>DF: USER 10001 + EXPOSE + HEALTHCHECK
    DF->>B: docker build -t d2-app:local
    B->>C: docker run -d -p 8080:8080
    C->>C: process runs as uid=10001
    C-->>Dev: GET /health → {"status":"ok"}
    Dev->>V: run-evidence.txt
    V-->>Dev: 5/5 PASS
```
`USER` is not optional hardening: a root-in-container process that escapes gets root-equivalent capabilities on the host's kernel interface. `HEALTHCHECK` makes "is it alive" observable by the engine, not just by you. Pinning the base by digest (L02-02 does this fully) guarantees the base you audited is the base you run.

> **Deck variant (lab 00.3):** this is the deck's "Application fil rouge en conteneur" (1,5 h) — `d2-app`/`d2-notes` is SecureBank's fil-rouge counterpart; the deck's non-root check is `docker rm -f d2-app` + `id`.

## 8. BUILD — Step-by-Step Tasks

**Docker access gate — run this first.** Every task shells out to the Docker daemon; a `permission denied` on `docker ps` stops everything downstream. If it fails:

```bash
docker ps    # must answer WITHOUT sudo — permission denied? run the block below
sudo groupadd -f docker
sudo usermod -aG docker "$USER"
sudo service docker restart
newgrp docker    # reload group membership in THIS shell — or log out/in
```

### Task 1 — Create the working dir + starter files (copy each code block)

- **Target files:** `practice/app.py`, `practice/Dockerfile`

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L00-04 2>/dev/null || git switch practice/L00-04   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
cd "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge"
mkdir -p practice && cd practice     # stay here for the whole lab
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


Create `app.py` — copy this code:

```python
"""d2-app — the fil-rouge application for module 00."""
from http.server import BaseHTTPRequestHandler, HTTPServer


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body, code = b'{"status":"ok"}', 200
        else:
            body, code = b'{"app":"d2-notes","version":"0.1"}', 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), App).serve_forever()
```

```bash
code app.py   # VS Code: paste → Ctrl+S (or: nano app.py)
```

<details>
<summary>⚡ **Shortcut** — copy the ready-made files instead of pasting</summary>

```bash
cp ../starter/app.py ../starter/Dockerfile .
```

</details>

Now create `Dockerfile` — copy this **starter** version first (runs as root, no healthcheck — you fix it in Task 2):

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY app.py .
CMD ["python", "app.py"]
```

```bash
code Dockerfile   # VS Code: paste → Ctrl+S (or: nano Dockerfile)
```

### Task 2 — Harden the Dockerfile — replace it with this code

- **Target file:** `practice/Dockerfile`

```dockerfile
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
RUN groupadd -r app && useradd -r -g app -u 10001 app
COPY app.py .
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=5s --start-period=2s --timeout=3s --retries=6 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/health')"
CMD ["python", "app.py"]
```

```bash
code Dockerfile   # VS Code: paste → Ctrl+S (or: nano Dockerfile)
```

**What each hardening line does** — the controls you just applied:

| Line | Control |
|---|---|
| `FROM ...@sha256:...` | Pins the base image by digest — the image you audited is the image you run (L02-02 covers pinning fully) |
| `RUN groupadd ... useradd ... -u 10001` | Creates a dedicated non-root user *inside* the image |
| `USER 10001` | The container process never runs as root |
| `EXPOSE 8080` | Documents the listening port |
| `HEALTHCHECK ... /health` | The engine itself reports "alive" — `docker inspect` shows `healthy`/`unhealthy` |

<details>
<summary>Why a numeric UID?</summary>

Kubernetes `runAsNonRoot` verifies a *numeric* UID. `USER app` (a name) doesn't satisfy admission policies; `USER 10001` does.

</details>

<details>
<summary>Compare with the unhardened starter</summary>

The starter `Dockerfile` from Task 1 runs the same app as **root** with no healthcheck — the §10 BREAK rebuilds it (`d2-app:bad`) to prove the difference at runtime.

</details>

### Task 3 — Build, run, prove identity + health

- **Target file:** `practice/run-evidence.txt`

```bash
cd "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice"
docker build -t d2-app:local .
docker run -d --name d2-app -p 8080:8080 d2-app:local
{ docker exec d2-app id; curl -s http://127.0.0.1:8080/health; echo;
  docker inspect -f '{{.State.Health.Status}}' d2-app; } | tee run-evidence.txt
```

Expect `uid=10001` — not `uid=0` — and `{"status":"ok"}` / `healthy`.

### Task 4 — Clean up and capture it

- **Target file:** `practice/run-evidence.txt`

```bash
(set -x; docker rm -f d2-app) 2>&1 | tee -a "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/run-evidence.txt"
```

<details>
<summary>Why `set -x`?</summary>

`docker rm` prints only the container name — the *command* never reaches the evidence file. `set -x` echoes each command (`+ docker rm -f d2-app`), which is what a reviewer needs to replay the run.

</details>

## 9. VALIDATE — Automated Self-Check
```bash
python3 "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice" | tee "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/validation-evidence.txt"
```
Expect `LAB SCORE: 5/5 PASS`.

**Knowledge check** before running:
1. Why must the UID be numeric for K8s `runAsNonRoot` to accept it?
2. What does HEALTHCHECK change operationally vs. just curling manually?

## 10. BREAK — Controlled Failure

**Step 1 — Back up your hardened Dockerfile, then revert `practice/` to the starter** (root, no healthcheck):

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L00-04-container-fil-rouge/practice/Dockerfile" /tmp/Dockerfile.hardened
cp "$R/labs/L00-04-container-fil-rouge/starter/Dockerfile" "$R/labs/L00-04-container-fil-rouge/practice/Dockerfile"
```

**Step 2 — Run the grader — it must fail Task 2:**

```bash
python3 "$R/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$R/labs/L00-04-container-fil-rouge/practice"
```

Expected: `[FAIL] Task 2` — the hardened Dockerfile checks no longer match.

**Step 3 — Observe the runtime symptom directly:**

```bash
docker build -t d2-app:bad "$R/labs/L00-04-container-fil-rouge/starter" && docker run --rm d2-app:bad id
```

Expected: `uid=0(root)` — the container runs as root.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore your hardened Dockerfile:**

```bash
R="$(git rev-parse --show-toplevel)"
cp /tmp/Dockerfile.hardened "$R/labs/L00-04-container-fil-rouge/practice/Dockerfile"
```

**Step 2 — Rebuild and confirm the runtime is non-root:**

```bash
docker build -t d2-app "$R/labs/L00-04-container-fil-rouge/practice"
docker run --rm d2-app id    # expect: uid=10001(appuser)
```

**Step 3 — Re-run the evidence commands and the grader — confirm 5/5:**

```bash
python3 "$R/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$R/labs/L00-04-container-fil-rouge/practice"
```

Expected: `LAB SCORE: 5/5 PASS`. The runtime symptom to recognize in the field: `docker exec <c> id` returning `uid=0`.

## 12. EXPLAIN — Engineering Reasoning
Be ready to defend: why is "it works" not evidence of a secure container? Which of your Dockerfile lines map to which container runtime guarantees?

## 13. CHALLENGE — Independent Engineering
Re-run the hardened image with defense-in-depth flags: `--read-only --cap-drop ALL --security-opt no-new-privileges` — and note which of these the L02-02 lab makes mandatory.

## 14. SOLUTION — Reference Implementation
`solution/Dockerfile` uses the same digest-pinned base as L02-02's solution; `solution/run-evidence.txt` shows the marker lines the grader matches.

## 15. CLEANUP
```bash
docker rm -f d2-app 2>/dev/null; docker rmi d2-app:local d2-app:bad 2>/dev/null || true
```

## 16. Evidence Checklist
- [ ] `practice/Dockerfile` — non-root USER, EXPOSE, HEALTHCHECK
- [ ] `practice/run-evidence.txt` — uid≠0, healthy endpoint, `docker rm`
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Troubleshooting
- *HEALTHCHECK stays `starting`*: give it a few seconds or add `--start-period`; also confirm the app listens on `0.0.0.0`, not `127.0.0.1`.
- *`id` shows root*: the `USER` line must come after any `RUN` that needs root, and before `CMD`.

## 18. GitHub-Hosted VM Validation
**GitHub-hosted runtime evidence:** [Run #2 — L00-04 GitHub VM validation](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578) — PASS on `ubuntu-24.04`. The run proves the starter executes as root, the solution executes as UID 10001, `/health` returns `{"status":"ok"}`, Docker reports `healthy`, read-only rootfs/capability drop/no-new-privileges are active, cleanup succeeds, and the grader accepts hardened practice 5/5 while rejecting the insecure starter (1/5). Clean Ubuntu/Windows workstation VM profiles remain **NOT RUN**.

**Recorded run — 2026-12-08 (M2I-VM verbatim): PASS — grader 5/5 on commit `b1f0378`.** M2i Guacamole guest `devsec`, `practice/L00-04` branch at `origin/main`. README commands run verbatim: starter staged, Dockerfile hardened (`USER 10001`, `EXPOSE 8080`, `HEALTHCHECK` per §14 solution), `docker build -t d2-app:local`, `docker run -d -p 8080:8080` → `uid=10001(app)`, `{"status":"ok"}`, `healthy` teed to `run-evidence.txt`, `(set -x; docker rm -f)` appended. §10 BREAK verified: starter revert → 3/5 FAIL (Task 2 ×2), `docker run --rm d2-app:bad id` → `uid=0(root)`. §11 FIX → 5/5 restored.

**Recorded run — 2026-12-07 (WS-WIN11-HYPERV-VAGRANT): PASS — grader 5/5 PASS on commit `47f652b`.** M2i formateur host, guest `devsec` (Ubuntu 24.04, docker.io Engine 29.1.3). Full learner path in-guest: Dockerfile build (`python:3.12-slim`, `USER 10001`, HEALTHCHECK), non-root runtime evidence, `/health` endpoint, `(set -x; docker rm -f)` cleanup capture. First-run defects found+fixed: Task-4 evidence needed the literal `docker rm` command text (`set -x` pattern added); cwd-anchored paths. Substitutes for WSL2 profile per `docs/real-environment-validation.md` G3.

## Definition of Done
Container runs as non-root, health endpoint verified, cleanup captured, grader 5/5.
