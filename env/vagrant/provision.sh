#!/usr/bin/env bash
# DevSecOps learner VM provisioning — installs the exact pinned toolchain
# the labs were authored and validated against (docs/toolchain.md).
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
TRIVY_VER=0.76.0
COSIGN_VER=3.1.6
KIND_VER=0.27.0
GITLEAKS_VER=8.24.3
CONFTEST_VER=0.62.0
VAULT_VER=1.20.2
KUBECTL_VER=1.31.3
TF_VER=1.10.3

echo "=== [1/5] base packages ==="
apt-get update -qq
apt-get install -y -qq \
  docker.io docker-compose-v2 \
  python3 python3-venv python3-pip \
  git jq curl unzip gpg ca-certificates

usermod -aG docker vagrant || true
service docker start || systemctl start docker || true

echo "=== [2/5] pinned CLI tools ==="
curl -fsSL -o /tmp/trivy.deb \
  "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VER}/trivy_${TRIVY_VER}_Linux-64bit.deb"
dpkg -i /tmp/trivy.deb

curl -fsSL -o /usr/local/bin/cosign \
  "https://github.com/sigstore/cosign/releases/download/v${COSIGN_VER}/cosign-linux-amd64"
chmod +x /usr/local/bin/cosign

curl -fsSL -o /usr/local/bin/kind \
  "https://kind.sigs.k8s.io/dl/v${KIND_VER}/kind-linux-amd64"
chmod +x /usr/local/bin/kind

curl -fsSL -o /tmp/kubectl "https://dl.k8s.io/release/v${KUBECTL_VER}/bin/linux/amd64/kubectl"
install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl

curl -fsSL -o /tmp/gl.tgz "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VER}/gitleaks_${GITLEAKS_VER}_linux_x64.tar.gz"
tar -xzf /tmp/gl.tgz -C /usr/local/bin gitleaks

curl -fsSL -o /tmp/ct.tgz "https://github.com/open-policy-agent/conftest/releases/download/v${CONFTEST_VER}/conftest_${CONFTEST_VER}_Linux_x86_64.tar.gz"
tar -xzf /tmp/ct.tgz -C /usr/local/bin conftest

curl -fsSL -o /tmp/tf.zip "https://releases.hashicorp.com/terraform/${TF_VER}/terraform_${TF_VER}_linux_amd64.zip"
unzip -o /tmp/tf.zip -d /usr/local/bin >/dev/null

curl -fsSL -o /tmp/vault.zip "https://releases.hashicorp.com/vault/${VAULT_VER}/vault_${VAULT_VER}_linux_amd64.zip"
unzip -o /tmp/vault.zip -d /usr/local/bin >/dev/null

echo "=== [3/5] python venvs (semgrep + pip-audit) ==="
su - vagrant -c 'python3 -m venv ~/venv-semgrep && ~/venv-semgrep/bin/pip -q install "semgrep==1.118.0"'
su - vagrant -c 'python3 -m venv ~/venv-sca && ~/venv-sca/bin/pip -q install "pip-audit==2.9.0" cyclonedx-bom'

echo "=== [4/5] verify ==="
{
  docker version --format "docker-server={{.Server.Version}}"
  docker compose version | head -1
  trivy version | head -1
  cosign version 2>/dev/null | grep GitVersion || cosign version | head -1
  kind version
  kubectl version --client 2>/dev/null | head -1
  terraform version | head -1
  vault version
  gitleaks version
  conftest --version
  ~/venv-semgrep/bin/semgrep --version 2>/dev/null | head -1 || su - vagrant -c '~/venv-semgrep/bin/semgrep --version'
} 2>&1 | tee /home/vagrant/toolchain-versions.txt
chown vagrant:vagrant /home/vagrant/toolchain-versions.txt

echo "=== [5/5] next steps ==="
cat <<'MSG'

Learner VM ready. Inside the guest:
  git clone https://github.com/msellamiTN/DevSecOps-courses.git
  cd DevSecOps-courses
  bash scripts/module-00/preflight.sh        # L00-01 starts here

Restore point:  vagrant snapshot save clean   (from the host)
MSG
