#!/usr/bin/env bash
# VM base for the DevSecOps course: minimal system packages, lab network tools,
# and a copy of the course scripts in ~/formation.
# NO course tool/service is installed here — each lab installs its own
# (~/formation/scripts/installer.sh <component> or the lab's own commands).
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "=== base: system packages ==="
apt-get update -qq
apt-get install -y -qq \
  git curl jq unzip gpg ca-certificates \
  python3 python3-venv python3-pip \
  net-tools iproute2 dnsutils

echo "=== base: ~/formation scripts (copied, not executed) ==="
rm -rf /home/vagrant/formation
mkdir -p /home/vagrant/formation
cp -r /tmp/mylab/scripts /home/vagrant/formation/scripts
chmod +x /home/vagrant/formation/scripts/*.sh
chown -R vagrant:vagrant /home/vagrant/formation

echo "=== base: devsec network tools ==="
install -m 0755 /tmp/mylab/reseau/devsec-ip /usr/local/sbin/devsec-ip
install -m 0755 /tmp/mylab/reseau/devsec-hosts /usr/local/sbin/devsec-hosts
devsec-hosts || true   # register devsec.mylab in /etc/hosts now

cat <<'MSG'

VM base ready. Next steps inside the guest:
  ~/formation/scripts/installer.sh socle     # Docker + Compose + git tools (do L00-01 first!)
  git clone <course-repo-url> ~/DevSecOps-courses

Nothing else is pre-installed — every lab installs what it teaches.
MSG
