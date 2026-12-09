#!/usr/bin/env bash
# DevSecOps course — per-component installer, run inside the VM.
# Usage:  installer.sh <component>   (list: installer.sh list)
# Each lab says which component it needs; nothing is installed by default.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

TRIVY_VER=0.76.0; COSIGN_VER=3.1.6; KIND_VER=0.27.0
GITLEAKS_VER=8.24.3; CONFTEST_VER=0.62.0; VAULT_VER=1.20.2
KUBECTL_VER=1.31.3; TF_VER=1.10.3
SUDO="sudo"; [ "$(id -u)" = "0" ] && SUDO=""

need() { command -v "$1" >/dev/null || { echo "missing: $1 — run installer.sh $2 first"; return 1; }; }

socle() {   # L00-01: Docker + Compose (the lab then *verifies* it)
  $SUDO apt-get update -qq
  # fresh cloud/boxen images can ship held packages or a half-configured dpkg
  # state — repair before installing or pkgProblemResolver "generated breaks"
  $SUDO dpkg --configure -a || true
  $SUDO apt-get -f install -y -qq || true
  $SUDO apt-mark unhold docker.io docker-compose-v2 containerd runc 2>/dev/null || true
  $SUDO apt-get install -y -qq docker.io docker-compose-v2
  $SUDO usermod -aG docker "$USER"
  $SUDO service docker start || true
  echo "Docker installed. Log out/in (or 'newgrp docker') for group membership, then: docker version"
}

trivy() {   # L02-01/L02-03/L04-01
  curl -fsSL -o /tmp/trivy.deb "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VER}/trivy_${TRIVY_VER}_Linux-64bit.deb"
  $SUDO dpkg -i /tmp/trivy.deb && trivy version | head -1
}

cosign() {  # L04-02/L06-04
  curl -fsSL -o cosign "https://github.com/sigstore/cosign/releases/download/v${COSIGN_VER}/cosign-linux-amd64"
  $SUDO install -m 0755 cosign /usr/local/bin/cosign && rm cosign && cosign version | head -3
}

k8s() {     # L02-03/L04-04
  curl -fsSL -o kubectl "https://dl.k8s.io/release/v${KUBECTL_VER}/bin/linux/amd64/kubectl"
  $SUDO install -m 0755 kubectl /usr/local/bin/kubectl && rm kubectl
  curl -fsSL -o kind "https://kind.sigs.k8s.io/dl/v${KIND_VER}/kind-linux-amd64"
  $SUDO install -m 0755 kind /usr/local/bin/kind && rm kind
  kubectl version --client | head -1; kind version
}

iac() {     # L02-03 terraform
  curl -fsSL -o /tmp/tf.zip "https://releases.hashicorp.com/terraform/${TF_VER}/terraform_${TF_VER}_linux_amd64.zip"
  $SUDO unzip -o /tmp/tf.zip -d /usr/local/bin >/dev/null && terraform version | head -1
}

vault() {   # L01-xx vault CLI (server runs in Docker)
  curl -fsSL -o /tmp/vault.zip "https://releases.hashicorp.com/vault/${VAULT_VER}/vault_${VAULT_VER}_linux_amd64.zip"
  $SUDO unzip -o /tmp/vault.zip -d /usr/local/bin >/dev/null && vault version
}

gitsec() {  # L00-03 gitleaks
  curl -fsSL -o /tmp/gl.tgz "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VER}/gitleaks_${GITLEAKS_VER}_linux_x64.tar.gz"
  $SUDO tar -xzf /tmp/gl.tgz -C /usr/local/bin gitleaks && gitleaks version
}

opa() {     # L05-04/L06-03 conftest+opa
  curl -fsSL -o /tmp/ct.tgz "https://github.com/open-policy-agent/conftest/releases/download/v${CONFTEST_VER}/conftest_${CONFTEST_VER}_Linux_x86_64.tar.gz"
  $SUDO tar -xzf /tmp/ct.tgz -C /usr/local/bin conftest && conftest --version
}

sast() { python3 -m venv ~/venv-semgrep && ~/venv-semgrep/bin/pip -q install "semgrep==1.118.0" "setuptools<81" && ~/venv-semgrep/bin/semgrep --version; }
sca()  { python3 -m venv ~/venv-sca     && ~/venv-sca/bin/pip -q install "pip-audit==2.9.0" cyclonedx-bom && ~/venv-sca/bin/pip-audit --version; }

case "${1:-list}" in
  list)    cat <<'EOF'
socle    Docker + Compose            (L00-01, all docker labs)
trivy    trivy 0.76.0                (L02-01, L02-03, L04-01)
cosign   cosign 3.1.6                (L04-02, L06-04)
k8s      kubectl + kind              (L02-03, L04-04)
iac      terraform                   (L02-03)
vault    vault CLI                   (L01-xx; server runs in docker)
gitsec   gitleaks                    (L00-03)
opa      conftest + OPA              (L05-04, L06-03)
sast     semgrep venv                (L03-01)
sca      pip-audit + cyclonedx venv  (L03-02, L04-01)
all      everything above
EOF
    ;;
  all) socle; trivy; cosign; k8s; iac; vault; gitsec; opa; sast; sca ;;
  socle|trivy|cosign|k8s|iac|vault|gitsec|opa|sast|sca) "$1" ;;
  *) echo "unknown component: $1 — run: installer.sh list" >&2; exit 1 ;;
esac
