# L02-02 — Harden the SecureBank Container

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Practitioner** · **150 minutes**

## 1. Business Scenario

The SecureBank API image uses a broad base, elevated identity and unnecessary build tools. A container that runs as root with a writable filesystem expands the blast radius of any application vulnerability.

> **Release project — Phase 2/5 — Build & harden.** The scan showed a root-running fat image. Rebuild it to least privilege — this produces the release artifact itself. **In:** L02-01 scan + Trivy. **Out:** `securebank-api:hardened-ci` (uid 10001, read-only, digest-pinned base) — exported to `reports/securebank-image.tar` for all of Phase 4. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Inspect and harden the starter Dockerfile. Build a non-root runtime image, reduce attack surface and validate operation under restricted runtime settings.

> **You will produce:** `practice/Dockerfile` (hardened, digest-pinned), `practice/app.py`, `practice/validation-evidence.txt` (grader output), plus runtime proof (`uid=10001`, read-only rootfs, `/health` OK).

> **Depends on:** L02-01 (image scanning). Feeds: this image becomes `securebank-api:hardened-ci` used by L04-01 SBOM, L04-02 signing, L04-04 admission and L05-02 capstone.

## 3. Learning Objectives

- Identify Dockerfile and image-layer risks.
- Apply multi-stage builds where useful.
- Set a dedicated non-root UID/GID.
- Minimize packages and writable paths.
- Validate runtime behavior, not only Dockerfile syntax.

## 4. Architecture and Trust Boundaries

```mermaid
flowchart LR
  Source[Application source] --> Builder[Build stage]
  Builder --> Artifact[Application artifact]
  Runtime[Minimal runtime base] --> Final[Final image]
  Artifact --> Final
  Final --> Scan[Trivy scan]
  Final --> Run[Restricted runtime]
  Run --> Test[Health and identity tests]
```

The runtime flags (`--read-only`, `--cap-drop`, non-root `USER`) are the enforcement boundary — the Dockerfile alone only *requests* least privilege; the runtime *proves* it.

## 5. Prerequisites

Docker Engine, Trivy pinned by the course toolchain (see L02-01), Python 3.12 and L02-01 completed.

## 6. Starter Environment

- `starter/Dockerfile` — intentionally broad image (root, slim base with extras).
- `starter/app.py` — minimal `/health` HTTP server.
- `broken/Dockerfile.root` — root-user regression fixture for BREAK.
- `solution/Dockerfile` — instructor reference (do not inspect until the grader passes).
- `practice/` — your working directory.
- `validation/verify.py` — local self-grader.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Reg as Registry
    participant DF as Dockerfile
    participant Img as Image
    participant T as Trivy
    Dev->>Reg: docker pull python:3.12-slim
    Reg-->>Dev: digest sha256:…
    Dev->>DF: pin FROM @sha256 + non-root USER
    DF->>Img: docker build
    Img->>T: rescan
    T-->>Dev: fewer findings + reproducible base
```

Use supported minimal bases, digest pinning, multi-stage builds, non-root users, explicit writable paths and health checks. Keep secrets out of build args, environment variables and image layers. Non-root alone is not sufficient: consider capabilities, seccomp/AppArmor, network exposure, writable mounts and kernel attack surface.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Copy starter files to `practice/` and pin the base image by digest

- **Working directory:** repository root
- **Target file:** `labs/L02-02-container-hardening/practice/Dockerfile` (create & edit)

1. Create your practice branch and working dir:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L02-02 2>/dev/null || git switch practice/L02-02   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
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


   Create `practice/Dockerfile` — copy this code:

   ```dockerfile
   FROM python:3.12-slim
   WORKDIR /app
   COPY app.py /app/app.py
   EXPOSE 8080
   CMD ["python", "/app/app.py"]
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile")
   ```

   Create `practice/app.py` — copy this code:

   ```python
   from http.server import BaseHTTPRequestHandler, HTTPServer

   class Handler(BaseHTTPRequestHandler):
       def do_GET(self):
           if self.path != "/health":
               self.send_error(404)
               return
           body = b'{"status":"ok"}'
           self.send_response(200)
           self.send_header("Content-Type", "application/json")
           self.send_header("Content-Length", str(len(body)))
           self.end_headers()
           self.wfile.write(body)

       def log_message(self, fmt, *args):
           # Keep the training service's access logs free of request content.
           return

   if __name__ == "__main__":
       HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py")
   ```

   <details>
   <summary>⚡ **Shortcut** — copy the ready-made files instead of pasting</summary>

   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"
   cp "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/app.py" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py"
   ```

   </details>

2. Pull `python:3.12-slim` and inspect its immutable digest, then update line 1 of `practice/Dockerfile` to `FROM python:3.12-slim@sha256:<digest>`:

   ```bash
   docker pull python:3.12-slim
   docker inspect --format='{{index .RepoDigests 0}}' python:3.12-slim
   ```

   <details>
   <summary>⚡ **Shortcut** — generate the fully hardened `practice/Dockerfile` (digest pinned + non-root + healthcheck, covers Tasks 1–3)</summary>

   ```bash
   DIGEST="$(docker inspect --format='{{index .RepoDigests 0}}' python:3.12-slim | cut -d@ -f2)"
   sed "s|@sha256:[a-f0-9]*|@${DIGEST}|" \
     "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/solution/Dockerfile" \
     > "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"
   cat "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"   # check the pinned digest matches the pull above
   ```

   Then jump straight to the build/run block in Task 3.

   </details>

### Task 2 — Configure non-root UID/GID (`10001:10001`) and explicit ownership

- **Target file:** `labs/L02-02-container-hardening/practice/Dockerfile` (edit)
- **Goal:** Add `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1`, `COPY --chown=10001:10001 app.py /app/app.py`, and `USER 10001:10001`.

### Task 3 — Add `HEALTHCHECK`, `ENTRYPOINT`, build, and run with restricted runtime

- **Target file:** `labs/L02-02-container-hardening/practice/Dockerfile` (edit)

1. Add `HEALTHCHECK` probing `http://127.0.0.1:8080/health` and switch `CMD` to `ENTRYPOINT ["python", "/app/app.py"]`.
2. Build and test your `practice/Dockerfile` under restricted runtime flags:

   ```bash
   docker build -t securebank-api:practice -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
   docker image inspect securebank-api:practice --format '{{.Config.User}}'
   docker run --rm -d --name sb-practice --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cap-drop ALL --security-opt no-new-privileges:true -p 127.0.0.1:8080:8080 securebank-api:practice
   for i in $(seq 1 15); do curl -sf http://127.0.0.1:8080/health && break; sleep 1; done   # docker-proxy resets connections until python binds — retry, don't curl once
   docker inspect --format 'health={{.State.Health.Status}}' sb-practice
   docker stop sb-practice
   ```

<details>
<summary>Hint — Running `practice/` vs `broken/`</summary>

To test the root regression in `BREAK`, build `labs/L02-02-container-hardening/broken/Dockerfile.root` and check `docker image inspect ... --format '{{.Config.User}}'`.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why is `USER 10001` alone insufficient without `--read-only`/`--cap-drop` at runtime?
2. What does `@sha256:` pinning prevent that a `3.12-slim` tag does not?

Run the local grader against your `practice/Dockerfile` (do not inspect `solution/Dockerfile` until this passes):

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — Base image pinned by @sha256 digest
[PASS] Task 2 — Non-root USER configured
[PASS] Task 2 — COPY sets explicit non-root ownership (--chown)
[PASS] Task 3 — HEALTHCHECK instruction defined
[PASS] Task 3 — No embedded secret ENV/ARG values
LAB SCORE: 5/5 PASS
```

## 10. BREAK — Controlled Failure

**Step 1 — Build the intentionally weakened variant:**

```bash
docker build -t securebank-api:root-regression \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken/Dockerfile.root" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken" 2>/dev/null || \
  docker build -t securebank-api:root-regression \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken/Dockerfile.root" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
docker image inspect securebank-api:root-regression --format 'User={{.Config.User}}'
```

Expected: `User=` empty (defaults to root).

**Step 2 — Reintroduce one weakness at a time in your `practice/Dockerfile`** — remove `USER`, add a broad capability, or an unnecessary package — and capture which grader check detects each regression.

## 11. FIX — Diagnosis and Remediation

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

**Step 1 — Restore hardened settings** in `practice/Dockerfile` (re-add `USER`/`chown`/digest pin — Task 2 content), explaining the property each change restores.

**Step 2 — Rebuild and prove functional behavior remains correct:**

```bash
docker build -t securebank-api:practice -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
docker image inspect securebank-api:practice --format 'User={{.Config.User}}'   # expect 10001:10001
docker run --rm --read-only --cap-drop ALL securebank-api:practice id 2>/dev/null || \
  docker run --rm --read-only --cap-drop ALL --entrypoint /bin/sh securebank-api:practice -c id
python3 "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/validation/verify.py" --target practice
```

## 12. EXPLAIN — Engineering Reasoning

Discuss digest pinning vs tags, base-image update cadence, multi-stage trade-offs, non-root identity, read-only filesystem vs persistent data, and why static and runtime checks are both needed.

## 13. CHALLENGE — Independent Engineering

Harden a second local service: non-root, no embedded secrets, read-only root filesystem, dropped capabilities unless justified, health check, reproducible image identity and documented update policy. Submit Dockerfile, digest, scan report and runtime evidence.

## 14. SOLUTION — Reference Implementation

Instructor reference Dockerfile and rationale are maintained separately.

## 15. CLEANUP

Stop the container (`docker stop sb-practice`), then:

```bash
docker image rm securebank-api:practice securebank-api:root-regression securebank-api:starter 2>/dev/null || true
```

## 16. Evidence Checklist

- [ ] Starter risk review and hardened Dockerfile.
- [ ] Non-root runtime identity.
- [ ] Read-only runtime and health validation.
- [ ] Image digest and Trivy report.
- [ ] Break/Fix evidence and cleanup.

## 17. Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| Permission denied | App writes to root-owned path | Identify exact path; use dedicated writable mount |
| Health check fails | Wrong port/path or app not ready | Inspect process and logs without exposing secrets |
| Read-only error | App writes outside tmpfs/volume | Make writes explicit and narrow |
| Non-reproducible build | Mutable tag or unpinned dependency | Pin inputs and record provenance |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** Use the relevant Academy Quality or module integration workflow linked from `docs/lab-catalogue.md`. Record the exact workflow run, commit SHA, runner image, tool versions, positive/negative execution, operational state and cleanup evidence. Treat this as GitHub-hosted runtime evidence only.

**G3 — clean workstation matrix: NOT RUN.** Execute the complete learner path from a clean Ubuntu 24.04 snapshot and a clean Windows 11 + WSL2 + Docker Desktop snapshot. Restore the baseline between profiles. Run the lab's actual services and commands, exercise its controlled failure and recovery path, verify host/container networking and permissions, and confirm all lab-created containers, volumes, processes, credentials and cloud resources are removed. Capture OS/build, architecture, snapshot ID, exact commit, tool versions, command results and SHA-256 evidence using the L00-01 evidence helpers where applicable.

A GitHub-hosted runner does not substitute for either clean workstation snapshot. Record unsupported platform-specific behavior as a bounded limitation; do not mark the cross-platform gate PASS without evidence or an approved exception. Until both profiles and operational cleanup pass, keep this lab BUILDING.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 5/5 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L02-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done

Final image runs non-root under restricted runtime settings, passes functional health validation and has evidence-backed hardening rationale.
