# L00-01 — Workstation Readiness and Docker Preflight

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · **Level:** Foundation · **Duration:** 30–45 minutes (to be measured)

## 1. Business Scenario

A learner joins a DevSecOps engineering team. Before running security tooling, the team requires a reproducible workstation baseline. An undocumented or partially working environment creates misleading security results and wastes lab time.

> **Release project — Phase 0/5 — Foundations.** First day on the SecureBank release team: before any security tool runs, your workstation must be a documented, reproducible baseline. **In:** a clean OS install. **Out:** `readiness-report.txt` proving CLI *and* daemon — the trusted base every later phase runs on. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission

Inspect the local workstation, prove that the required command-line tools are available, verify that the Docker daemon is reachable, and produce a readiness report.

> **You will produce:** `practice/readiness-report.txt` (sanitized preflight evidence), `practice/preflight-custom.sh` (your own tool check), `practice/validation-evidence.txt` (recorded grader output).

## 3. Learning Objectives

By the end of this lab, you can:
- distinguish a Docker CLI installation from a reachable Docker daemon;
- verify Git and Docker Compose availability;
- capture environment evidence without exposing secrets;
- diagnose a missing executable or unavailable Docker service;
- explain why preflight checks precede security exercises.

## 4. Architecture

```mermaid
flowchart LR
  Learner[ Learner workstation ] --> Shell[Shell / Terminal]
  Shell --> Git[Git CLI]
  Shell --> DockerCLI[Docker CLI]
  DockerCLI --> Daemon[Docker Engine]
  Shell --> Report[Readiness evidence]
```

No cloud account, external target or production identity is required.

## 5. Prerequisites

- A supported lab environment — recommended: **`env/vagrant/` (Ubuntu 24.04 guest on Windows Hyper-V)**; alternatives: WSL2, Linux or macOS.
- Bash 4+ or a compatible shell.
- Git installed.
- Docker Engine or Docker Desktop with Linux containers.
- Docker Compose v2 plugin.
- Repository cloned locally.

> **Clean machine?** If Docker is not installed yet, start with **Task 0** below — it provisions Docker Engine and the Compose v2 plugin on a clean Ubuntu host, then continue with Task 1. If you already have a working Docker setup, skip Task 0.

## 6. Starter Environment

### Lab VM bootstrap — recommended path (Windows + Hyper-V + Vagrant)

All labs in this course run **inside the `devsec` Ubuntu guest**, not on the Windows host. Bring it up once — it stays your workstation for the whole course.

🪟 **Administrator PowerShell** (Windows host, at the repository root):

```powershell
cd env\vagrant
vagrant up devsec --provider=hyperv    # creates the Ubuntu 24.04 guest + syncs hosts
vagrant snapshot save clean            # restore point — take it now, before any lab
vagrant ssh devsec                     # open a shell inside the guest
# equivalent once hosts are synced: ssh vagrant@devsec.mylab
```

**Refresh after a `git pull` on the host** — re-upload `scripts/` + `reseau/` and re-copy `~/formation` in the guest (picks up fixes like an updated `installer.sh` without rebuilding):

```powershell
vagrant provision devsec
```

💻 **VS Code Remote-SSH** — work inside the guest from your IDE (recommended for all labs):

```powershell
vagrant ssh-config | Out-File -Append -Encoding ascii $HOME\.ssh\config   # registers host `devsec`
```

> `vagrant ssh-config` emits an OpenSSH stanza (`Host devsec`, VM IP, generated key). `Out-File -Encoding ascii` avoids the UTF-16 file that plain `>>` produces on PowerShell 5.1 — OpenSSH cannot parse UTF-16. Re-run it if the guest IP ever changes (`vagrant reload` / DHCP).

Then in VS Code: **F1 → `Remote-SSH: Connect to Host…` → `devsec`** → accept the host key → open folder `~/DevSecOps-courses`. The integrated terminal and every lab command run inside the guest.

🐧 **Inside the guest** (`vagrant@devsec`):

```bash
~/formation/scripts/installer.sh socle                 # Docker Engine + Compose v2 — then log out/in once so the docker group applies
git clone https://github.com/msellamiTN/DevSecOps-courses.git ~/DevSecOps-courses   # or `git pull` inside ~/DevSecOps-courses if already cloned
cd ~/DevSecOps-courses
```

Your repo checkout lives at `~/DevSecOps-courses` — every lab's commands run from there. Take `vagrant snapshot save <name>` between modules as rollback points (required before L01-04 and L04-04). Full VM details: [`env/vagrant/README.md`](../../env/vagrant/README.md).

### Practice branch

Initialize a dedicated practice branch and inspect the starter files:

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L00-01 2>/dev/null || git switch practice/L00-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice"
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


Key files:
- `validation/preflight.sh` — read-only baseline workstation check.
- `practice/` — your working directory (`readiness-report.txt`, `preflight-custom.sh`).
- `broken/simulate-missing-docker.sh` — controlled failure helper.
- `validation/verify.py` — automated local self-grader.

Do not add credentials or personal data to any report.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant L as Learner
    participant H as Windows Host
    participant G as devsec Guest
    participant D as Docker Daemon
    L->>H: vagrant up devsec --provider=hyperv
    H->>G: provision base + scripts
    L->>G: installer.sh socle
    G->>D: install docker.io + compose v2
    L->>D: docker ps (docker group, no sudo)
    D-->>L: permission granted
    L->>G: preflight.sh → readiness-report.txt
    G-->>L: PREFLIGHT: PASS
```

A successful `docker --version` proves only that a CLI binary can be invoked. It does not prove that the daemon is running or that the current user can access it. This lab checks both the client and server sides.

## 8. BUILD — Step-by-Step Tasks

### Task 0 — Install and configure Docker Engine (clean Ubuntu only)

- **Working directory:** any
- **Target file:** none — this task configures the host
- **Goal:** Install Docker Engine and the Compose v2 plugin, then grant your user daemon access without `sudo`.
- **Skip when:** `docker info` already succeeds as your user (WSL2 learners using Docker Desktop: enable the WSL integration in Docker Desktop settings instead).

1. On the `devsec` guest, run the course installer — it installs `docker.io` + `docker-compose-v2`, adds you to the `docker` group and starts the service in one shot (the §6 bootstrap already ran it):

   ```bash
   ~/formation/scripts/installer.sh socle
   newgrp docker    # or log out and back in — group membership applies to new sessions only
   ```

   Still `permission denied` on `docker ps`? Re-apply the group explicitly, then re-check:

   ```bash
   sudo groupadd -f docker            # -f: no error when the group already exists
   sudo usermod -aG docker "$USER"
   sudo service docker restart
   newgrp docker                      # reload group membership in THIS shell
   docker ps                          # must answer without sudo now
   ```

   <details>
   <summary>No `~/formation/scripts/installer.sh`? Manual equivalent on any clean Ubuntu host</summary>

   ```bash
   sudo apt-get update
   sudo apt-get install -y ca-certificates curl
   sudo install -m 0755 -d /etc/apt/keyrings
   sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
   sudo chmod a+r /etc/apt/keyrings/docker.asc
   echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
     | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
   sudo apt-get update
   sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
   sudo usermod -aG docker "$USER"
   newgrp docker
   ```

   </details>

2. **Verify Task 0:** Prove the daemon is reachable and Compose v2 is installed:

   ```bash
   docker info --format 'Server {{.ServerVersion}}'
   docker compose version
   docker run --rm hello-world
   ```

   Expected output:
   ```text
   Server 29.x.x
   Docker Compose version v2.x.x  (or v5.x.x)
   Hello from Docker!
   ```

<details>
<summary>Hint — Windows and macOS workstations</summary>

On Windows 11, install **Docker Desktop** and enable *Settings → Resources → WSL integration* for your Ubuntu distro, then run all lab commands inside WSL2. On macOS, install Docker Desktop or an equivalent engine. The apt steps above target the Ubuntu lab VM and Debian-family hosts only.

</details>

### Task 1 — Run the baseline preflight and capture `practice/readiness-report.txt`

- **Working directory:** repository root
- **Target file:** `labs/L00-01-workstation-readiness/practice/readiness-report.txt` (create)
- **Goal:** Verify Git, Docker client, Docker daemon, Docker Compose v2, and disk space, and save sanitized evidence.

1. Run the preflight script and save its output:

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/validation/preflight.sh" \
     | tee "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/readiness-report.txt"
   ```

2. **Verify Task 1:** Confirm `PREFLIGHT: PASS` appears at the bottom of the file:

   ```bash
   tail -n 3 "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/readiness-report.txt"
   ```

   Expected output:
   ```text
   == Result ==
   PREFLIGHT: PASS
   ```

### Task 2 — Create a custom preflight check script in `practice/`

- **Working directory:** `labs/L00-01-workstation-readiness/practice`
- **Target file:** `labs/L00-01-workstation-readiness/practice/preflight-custom.sh` (create)
- **Goal:** Add a non-invasive check for `python3` (or `python`) and `curl` that prints versions and exits non-zero if missing.

1. Create `preflight-custom.sh` — copy this code:

   ```bash
   #!/usr/bin/env bash
   set -Eeuo pipefail

   for tool in curl openssl; do
     if command -v "$tool" >/dev/null 2>&1; then
       printf 'PASS  %s: %s\n' "$tool" "$("$tool" --version | head -n 1)"
     else
       printf 'FAIL  %s is missing from PATH\n' "$tool" >&2
       exit 1
     fi
   done
   printf 'CUSTOM PREFLIGHT: PASS\n'
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh")
   chmod +x "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   <details>
   <summary>Paste-free alternative — one-shot heredoc</summary>

   ```bash
   cat <<'EOF' > "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   #!/usr/bin/env bash
   set -Eeuo pipefail
   for tool in curl openssl; do
     command -v "$tool" >/dev/null 2>&1 || { printf 'FAIL  %s missing\n' "$tool" >&2; exit 1; }
     printf 'PASS  %s: %s\n' "$tool" "$("$tool" --version | head -n 1)"
   done
   printf 'CUSTOM PREFLIGHT: PASS\n'
   EOF
   chmod +x "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   </details>

2. **Verify Task 2:** Run your script:

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   Expected output (versions vary by OS):
   ```text
   PASS  curl: curl 8.x.x ...
   PASS  openssl: OpenSSL 3.x.x ...
   CUSTOM PREFLIGHT: PASS
   ```

<details>
<summary>Hint — PowerShell / Windows WSL2</summary>

On Windows, run this inside your Ubuntu WSL2 shell so `bash`, `curl`, and `openssl` behave identically to Linux CI.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. What does `docker --version` prove, and what does it *not* prove?
2. Which line in your `readiness-report.txt` distinguishes a working CLI from a reachable daemon?

Run the local grader against your `practice/` directory:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — readiness-report.txt exists and passed preflight
[PASS] Task 1 — readiness-report.txt contains no sensitive tokens
[PASS] Task 2 — preflight-custom.sh has shebang, tool check, and exit status
LAB SCORE: 3/3 PASS
```

A successful run must also show in `readiness-report.txt`:
- Git version, Docker client version, Docker server/daemon info, Docker Compose version, OS/architecture, and `PREFLIGHT: PASS`.

## 10. BREAK — Controlled Failure

**Break A — missing CLI (PATH-only, fully safe).** Run the preflight with an empty-directory PATH for that one invocation only:

```bash
PATH="/usr/local/sbin" /usr/bin/bash "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/validation/preflight.sh"; echo "exit=$?"
```

Invoke bash by absolute path: with `PATH=... bash` the lookup of `bash` itself uses the new PATH and fails (exit 127) before the script runs.

Expected: the script runs under the broken PATH, reports `git`/`docker` (and other tools) as missing and exits non-zero (`PREFLIGHT: FAIL`). Your own shell is unaffected — PATH changed only for that command.

**Break B — CLI present, daemon unreachable.** Point the client at a nonexistent socket (does not touch the real engine):

```bash
DOCKER_HOST=unix:///nonexistent.sock docker info 2>&1 | tail -3; echo "exit=$?"
```

Expected: `Cannot connect to the Docker daemon at unix:///nonexistent.sock. Is the docker daemon running?` — this is the *client exists / engine unreachable* failure mode, distinct from Break A.

Do not uninstall Docker, modify system services or change host permissions for this exercise.

## 11. FIX — Diagnosis

Use the required troubleshooting chain:

**SYMPTOM → EVIDENCE → DIAGNOSIS → ROOT CAUSE → FIX → VALIDATION → PREVENTION**

Examples:
- `docker: command not found` indicates a CLI/PATH problem.
- A daemon connection error indicates the client exists but the engine is unavailable or inaccessible.
- A missing Compose subcommand indicates the Compose v2 plugin is absent or not discoverable.

Both breaks above are invocation-scoped — nothing persists to restore. Prove recovery by rerunning in your normal shell:

```bash
unset DOCKER_HOST   # if it leaked into your session
docker info --format 'Server {{.ServerVersion}}'
bash "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/validation/preflight.sh" | tail -3   # expect PREFLIGHT: PASS
```

## 12. EXPLAIN — Engineering Reasoning

In your lab report, explain:
1. Why does `docker --version` not prove Docker is operational?
2. What is the difference between the Docker client and daemon?
3. Why should a training team collect environment evidence before starting a lab?
4. Which environment details should be recorded, and which sensitive details must be excluded?

## 13. CHALLENGE — Independent Engineering

Extend the preflight report with one additional non-invasive check relevant to your operating system. The extension must:
- fail with a clear message if the prerequisite is missing;
- print the detected version or state when available;
- avoid printing environment secrets;
- preserve meaningful exit codes;
- include a short explanation in your report.

Do not modify the reference solution before submitting your implementation.

## 14. SOLUTION — Reference Implementation

The reference preflight is the script in `validation/preflight.sh`. The independent challenge solution is instructor-owned and is not provided in the learner path.

## 15. CLEANUP

This lab creates no cloud resources, containers, images or credentials. Remove any temporary PATH override and restore the normal shell session.

## 16. Evidence Checklist

- [ ] OS and architecture recorded.
- [ ] Git version recorded.
- [ ] Docker client and server verified.
- [ ] Docker Compose v2 verified.
- [ ] Controlled failure reproduced safely.
- [ ] Root cause and remediation documented.
- [ ] Independent extension completed.
- [ ] No credentials or sensitive values included.

## 17. Troubleshooting

| Symptom | Evidence | Likely cause | Next action |
|---|---|---|---|
| Docker CLI missing | `command -v docker` returns nothing | Docker not installed or PATH issue | Install supported Docker distribution or repair PATH |
| Cannot connect to daemon | `docker info` reports connection failure | Engine stopped or access unavailable | Start Docker Engine/Desktop and retry |
| Compose missing | `docker compose version` fails | Compose v2 plugin unavailable | Install/enable Compose v2 |
| Permission denied | Daemon socket access error | User/session lacks access | Follow platform-specific Docker access guidance; do not use broad permission changes |

## 18. Real VM Validation — GitHub-hosted and clean workstation profiles

**G2 — GitHub-hosted runtime:** [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) executed the preflight against the runner Docker Engine, exercised controlled failure/recovery and uploaded sanitized evidence. This proves the recorded GitHub-hosted profile only.

**G3 — clean workstation matrix: NOT RUN.** Execute on both clean snapshots:

| Profile | Required execution |
|---|---|
| WS-LINUX-2404 | Run `bash `labs/L00-01-workstation-readiness/validation/preflight.sh`, controlled failure/recovery tests, then `capture-vm-evidence.sh` |
| WS-WIN11-WSL2 | Run `capture-vm-evidence.ps1` from PowerShell; open the WSL2 distro and run the Bash preflight and controlled failure/recovery tests against the Docker Desktop engine |

Linux evidence command:

~~~bash
bash "$(git rev-parse --show-toplevel)/labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh" /tmp/data2ai-evidence/L00-01/WS-LINUX-2404
~~~

Windows evidence command (from repository root in PowerShell):

~~~powershell
.\labs\L00-01-workstation-readiness\validation\capture-vm-evidence.ps1 -OutputDirectory "$env:TEMP\data2ai-evidence\L00-01\WS-WIN11-WSL2"
~~~

The Windows helper checks Windows 11, Git, Docker CLI, Compose v2, Docker daemon reachability and at least one WSL2 distribution. Run the Bash preflight inside that WSL2 distribution as well. Preserve the exact commit, snapshot ID, commands, results, cleanup proof and SHA-256 manifest. Review host metadata before sharing.

**Acceptance:** both profiles must pass positive preflight, controlled failure, recovery and cleanup. A GitHub Actions runner does not substitute for either clean workstation snapshot. Record PASS/FAIL/BLOCKED/NOT RUN honestly; until both snapshots pass, this lab remains BUILDING.
### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L00-01/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

**WS-WIN11-HYPERV-VAGRANT (M2i formateur host, Windows + Hyper-V + Vagrant 2.4.9, `boxen/ubuntu-24.04` guest `devsec`, 4 vCPU/8 GB): PASS — grader 3/3 PASS on commit `5258717`+; re-validated verbatim on `b41ea6e`.** Full learner path in-guest: `installer.sh socle` → docker.io Engine 29.1.3, `validation/preflight.sh` → `practice/readiness-report.txt`, learner `preflight-custom.sh`, `verify.py --target practice` → `LAB SCORE: 3/3 PASS`. BREAK executed verbatim: Break A `PREFLIGHT: FAIL (4 mandatory check(s) failed)` exit=1 (README corrected to `/usr/bin/bash` invocation — `PATH=... bash` fails lookup with exit 127); Break B `failed to connect to the docker API at unix:///nonexistent.sock`; FIX recovered `Server 29.1.3` + `PREFLIGHT: PASS`. Substitutes for the WSL2 profile per `docs/real-environment-validation.md` G3 — inside the guest it is a full Linux environment.

## Definition of Done

The learner proves workstation readiness, safely reproduces and diagnoses one controlled failure, restores the environment, completes the challenge and submits a redacted evidence report.
