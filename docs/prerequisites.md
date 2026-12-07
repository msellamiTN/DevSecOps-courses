# Learner Prerequisites and Environment Readiness

## Required foundations

- Linux shell navigation, files, processes and environment variables.
- Git clone, branch, commit and pull request workflow.
- HTTP request/response basics.
- Basic programming and dependency management.
- Docker images, containers, ports, volumes and networks.
- CI/CD concepts: source, build, test, artifact and deployment.

Kubernetes fundamentals are recommended for the extension labs, not required for the initial local pathway.

## Workstation

A supported workstation must provide:
- a current Docker Engine or Docker Desktop installation;
- Docker Compose plugin;
- Git;
- a POSIX-compatible shell or documented PowerShell alternative;
- a browser;
- sufficient memory and disk for the selected lab profile.

Exact resource sizing and tested versions will be published in the toolchain manifest after pilot validation.

## Readiness check

Learners must demonstrate:
1. Git can clone the course repository.
2. Docker daemon is reachable.
3. Docker Compose is available.
4. Required local ports are free.
5. The learner can build and run a simple container.
6. No production credentials or sensitive data are present in the lab environment.

## Environment profiles

- **Vagrant VM (recommended):** `WS-WIN11-HYPERV-VAGRANT` — disposable Ubuntu 24.04 guest on Windows Hyper-V, provisioned by `env/vagrant/` (base system only; each lab installs its tools via `~/formation/scripts/installer.sh` — same pinned versions). Identical environment for every learner; snapshot restore points. See `env/vagrant/README.md`.
- **WSL2:** `WS-WIN11-WSL2` — lighter-weight alternative: Ubuntu distro inside WSL2 with the same toolchain installed natively (no Docker Desktop required).
- **Remote VM:** `WS-LINUX-2604` — a cloud/dedicated Ubuntu host (used for the course's reference validation runs).
- **Local Core:** Docker-based labs on any of the above.
- **Kubernetes Practitioner:** Kind or K3d for workload identity, admission and deployment extensions (L04-04).
- **Enterprise Simulation:** optional ephemeral cluster and registry; requires cost, access and cleanup controls.

## Safe-use policy

Use only the provided training application and isolated lab network. Do not scan public IP addresses, third-party applications, employer systems or other targets without explicit written authorization. Do not paste real credentials into chat, logs, reports or repository files.
