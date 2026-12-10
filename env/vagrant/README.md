# env/vagrant — learner VM on Windows (Hyper-V + Vagrant)

The recommended way to run the labs on Windows. One Ubuntu 24.04 VM per learner,
managed by **Hyper-V + Vagrant**, identical to the profile `WS-WIN11-HYPERV-VAGRANT`
in `docs/real-environment-validation.md`.

| VM | Name | Default resources | Role |
|---|---|---|---|
| `mylab-devsec` | `devsec.mylab` | 8 GB, 4 vCPU | learner workstation: Docker, tools, all labs |
| `mylab-pipeline` | `devsec-pipe` | 30 GB, 4 vCPU, **60 GB disk** | dedicated L05-05/L06-05 runner (Jenkins + Vault + Dependency-Track + sovereign LLM stack deployed at provision time) |

## The `pipeline` VM — L05-05 end-to-end without touching your workstation VM

`vagrant up pipeline` deploys the **complete** Jenkins DevSecOps chain from
`labs/L05-05-jenkins-devsecops-pipeline` at provision time: Docker, course repo
clone, `bootstrap-env.sh` (secrets + cosign keypair), `compose up --build`, and
the vault-init / dtrack-init bootstrap chain. When provisioning finishes, the
stack is up and the first release build is one command away.

⚠ **The disk must be grown before provisioning.** The `boxen/ubuntu-24.04`
vhdx caps at ~20 GB — the chain needs ~20 GB for tool images + the NVD mirror
alone (this exact failure — `no space left on device` mid-scan — is what the
pipeline VM was built to escape). The correct sequence:

```powershell
# 🪟 Administrator PowerShell, in env\vagrant
vagrant up pipeline --no-provision     # 1. create + boot (vhdx is still ~20G)
.\resize-pipeline-disk.ps1             # 2. grow vhdx to 60 GB (stop/resize/start)
vagrant provision pipeline             # 3. base + growdisk + full chain deploy
```

Step 3 takes 20-40 minutes (Docker pull of Jenkins + plugins, Dependency-Track,
Vault, then the NVD mirror in background). When it ends:

```powershell
vagrant ssh pipeline
```

```bash
# 🐧 inside the pipeline VM
docker ps                                   # jenkins / vault / dtrack-api / postgres healthy
curl -s -u admin:admin -X POST \
  http://127.0.0.1:8080/job/securebank-release/build   # trigger the release
```

Jenkins runs the 10-stage chain (gitleaks → semgrep → build → trivy gate → SBOM
→ Vault fetch → ZAP baseline → cosign sign → Dependency-Track upload → human
approval). Approve the release gate in the Jenkins UI (`http://<vm-ip>:8080`,
`devsec-ip` prints it) or via `/input` API.

Sizing overrides: `$env:PIPE_MEMORY = 12288 ; $env:PIPE_CPUS = 6` before `up`.
The default 30 GB covers the L06-05 sovereign stack (llama.cpp + TEI reranker)
next to Jenkins/GitLab — drop to 16 GB if you skip the local LLM.
The two VMs coexist (devsec 16 GB + pipeline 30 GB) only if the host has ≥ 48 GB
RAM — otherwise `vagrant halt devsec` first.

## Principles

1. **`vagrant up` provisions only the base**: system packages, `mylab-*` network
   tools, and the course scripts copied into `~/formation`. **No** lab tool is
   installed at `up` — each lab installs what it teaches.
2. **Tools are installed per lab** via `~/formation/scripts/installer.sh
   <component>` — or by following the lab's own install commands (same pinned
   versions either way).
3. **DHCP, not static IPs**: the Hyper-V `Default Switch` gives the VM its
   address; `reseau/synchroniser-hosts.ps1` runs automatically after every
   `up`/`reload`/`resume` to register `devsec.mylab` in `/etc/hosts` (guest +
   Windows).
4. **Snapshots are your restore points**: take `vagrant snapshot save clean`
   after the base comes up, restore before destructive labs (L04-04, L01-04).

## Requirements

- Windows **Pro/Enterprise/Server** (Hyper-V feature — not available on Home;
  on Home, use WSL2 per `docs/prerequisites.md`)
- Hyper-V enabled + Vagrant installed
- Administrator PowerShell (Hyper-V requires elevation)

## Quick start

```powershell
# 🪟 Administrator PowerShell
cd env\vagrant
vagrant up devsec --provider=hyperv      # base VM + hosts sync
vagrant snapshot save clean               # restore point
vagrant ssh devsec
```

```bash
# 🐧 inside the VM
~/formation/scripts/installer.sh list     # what can be installed
~/formation/scripts/installer.sh socle    # Docker + Compose (then log out/in)
git clone <course-repo-url> ~/DevSecOps-courses
cd ~/DevSecOps-courses/labs/L00-01-workstation-readiness && cat README.md
```

Then each lab tells you which component it needs (`installer.sh trivy`,
`installer.sh k8s`, `installer.sh vault`, …) or installs it inline itself.

## Contents

| Directory | Contents | Runs where/when |
|---|---|---|
| `Vagrantfile`, `provision/00-base.sh` | Hyper-V VM definition + base packages | 🪟 Windows: `vagrant up` |
| `reseau/` | `synchroniser-hosts.ps1` (host trigger) + `devsec-ip`/`devsec-hosts` (guest tools) | auto after `up`, or by hand |
| `scripts/installer.sh` | per-component installer (pinned versions) | 🐧 guest, during labs |

## Useful commands

```powershell
vagrant ssh devsec            # enter the VM
vagrant halt devsec           # stop (frees memory)
vagrant reload devsec         # restart
vagrant provision devsec      # re-copy scripts after a repo update
vagrant snapshot restore clean  # back to restore point
vagrant destroy devsec        # delete entirely (rebuild with vagrant up)
```

## Sizing

```powershell
$env:LAB_MEMORY = 12288 ; $env:LAB_CPUS = 6   # heavier host? give it more
$env:MYLAB_SWITCH = "Default Switch"          # different switch if needed
vagrant up devsec
```

Minimum: 8 GB RAM / 4 vCPU (kind cluster + vault + postgres in L01/L04).
16 GB recommended if you keep other VMs running.

## Troubleshooting

- **`no space left on device` / `curl: (23) Failure writing output to destination`** — the VM disk fills up fast once several lab images accumulate (OWASP ZAP alone is ~2 GB). Reclaim space without touching running stacks:

  ```bash
  df -h /                     # confirm saturation
  docker system df            # see where the space went
  rm -rf ~/.cache/pip         # pip cache (hundreds of MB after venv installs)
  docker system prune -f      # stopped containers + dangling images (running vault/portainer/pg are spared)
  sudo apt-get clean
  sudo journalctl --vacuum-size=50M
  docker image prune -a -f    # still short? every image not used by a running container (re-pulls are quick)
  df -h /                     # recheck
  docker pull <image>         # retry
  ```

  **Still short?** The root LV may not span the whole Vagrant disk. Check `sudo vgs` — if `VFree` > 0, grow it permanently:

  ```bash
  sudo lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv \
    && sudo resize2fs /dev/mapper/ubuntu--vg-ubuntu--lv
  ```

  **Never** add `--volumes` to prune commands — it would wipe Vault/PostgreSQL data.

## Honest status

The Vagrantfile pattern is adapted from a field-proven training environment
(same Hyper-V mechanics: KVP integration services, linked clones, DHCP +
hosts sync, file-based provisioning). First real `vagrant up` still needs a
Windows admin machine — report issues against `docs/prerequisites.md`.
