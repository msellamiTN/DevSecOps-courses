# Learner VM — Vagrant + Hyper-V (recommended profile: `WS-WIN11-HYPERV-VAGRANT`)

A disposable Ubuntu 24.04 lab machine, provisioned with the exact pinned toolchain the labs were validated against. One command gets every learner an identical environment; `vagrant snapshot` gives restore points before destructive labs.

## Requirements

| | |
|---|---|
| Hardware | CPU with SLAT (any modern Intel/AMD), 16 GB+ RAM recommended, 30 GB free disk |
| Windows edition | **Pro / Enterprise / Server** for Hyper-V — Windows **Home** has no Hyper-V → use the `virtualbox` provider below instead |
| Software | [Vagrant](https://developer.hashicorp.com/vagrant/install) |

Enable Hyper-V (elevated PowerShell, then reboot):

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All
```

## Bring the lab up

```powershell
cd env/vagrant
vagrant up --provider=hyperv      # elevated terminal (Hyper-V needs admin)
vagrant ssh
git clone https://github.com/msellamiTN/DevSecOps-courses.git
cd DevSecOps-courses
```

Fallbacks:

```powershell
vagrant up --provider=virtualbox  # Windows Home, or where Hyper-V is unavailable
```

## Snapshots (use before destructive labs)

```powershell
vagrant snapshot save clean       # after first provision, before L01/L04 work
vagrant snapshot restore clean    # back to the pristine state
```

## What's inside

`provision.sh` installs and prints `~/toolchain-versions.txt`: Docker + Compose, trivy 0.76.0, cosign 3.1.6, kind 0.27.0, kubectl 1.31.x, terraform 1.10.x, vault 1.20.x, gitleaks 8.24.3, conftest 0.62.0 (+OPA), semgrep/pip-audit venvs.

## Notes

- The repo is deliberately **not** folder-synced (Hyper-V SMB sync needs credentials and is slow) — clone inside the guest.
- `kind` (Kubernetes-in-Docker) works in the guest without nested virtualization for control-plane-only clusters, as used in L04-04.
- This profile supersedes "install tools on Windows/WSL2" for learners who want the fully-isolated path; WSL2 remains a valid lighter-weight alternative.
