#!/usr/bin/env bash
# pipeline VM — deploys the full L05-05 Jenkins DevSecOps chain end-to-end:
# docker, course repo clone, bootstrap-env.sh, compose up --build, init chain.
# Idempotent: safe under `vagrant provision` re-runs.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

echo "=== pipeline: disk headroom check ==="
AVAIL_GB=$(df --output=avail -BG / | tail -1 | tr -dc '0-9')
echo "root free: ${AVAIL_GB}G"
if [ "$AVAIL_GB" -lt 25 ]; then
  cat >&2 <<'MSG'
⚠ less than 25G free on / — the full chain (jenkins+dtrack+ZAP+NVD mirror)
  needs ~20G. On the HOST run env/vagrant/resize-pipeline-disk.ps1, then
  re-run: vagrant provision pipeline
MSG
  exit 1
fi

echo "=== pipeline: docker ==="
sudo -u vagrant /home/vagrant/formation/scripts/installer.sh socle

echo "=== pipeline: course repo ==="
if [ ! -d /home/vagrant/DevSecOps-courses/.git ]; then
  sudo -u vagrant git clone https://github.com/msellamiTN/DevSecOps-courses.git /home/vagrant/DevSecOps-courses
else
  sudo -u vagrant git -C /home/vagrant/DevSecOps-courses fetch origin || true
  sudo -u vagrant git -C /home/vagrant/DevSecOps-courses merge origin/main --no-edit || true
fi

LAB=/home/vagrant/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline
cd "$LAB"

echo "=== pipeline: practice tree ==="
sudo -u vagrant mkdir -p practice/evidence
sudo -u vagrant cp -r starter/. practice/
sudo -u vagrant cp solution/Jenkinsfile practice/Jenkinsfile   # full 10-stage chain

echo "=== pipeline: bootstrap .env + cosign keypair ==="
sudo -u vagrant bash scripts/bootstrap-env.sh --force

echo "=== pipeline: compose up --build (long: jenkins plugins + base images) ==="
cd "$LAB"
sudo -u vagrant docker compose -f practice/docker-compose.yml up -d --build

echo "=== pipeline: waiting for the init chain (vault-init, dtrack-init) ==="
for i in $(seq 1 90); do
  sleep 10
  if docker logs data2ai-dtrack-init 2>&1 | grep -q "done — UI login"; then
    echo "→ dtrack-init done"
    break
  fi
  [ "$i" = 90 ] && echo "⚠ dtrack-init not done after 15min — check: docker logs data2ai-dtrack-init"
done

docker ps --format '{{.Names}}  {{.Status}}'
echo
echo "=== pipeline VM ready ==="
echo "Jenkins :8080 · Vault :8200 · DTrack :8082 (ports on the VM IP — devsec-ip)"
echo "trigger the release:  curl -s -u admin:admin -X POST http://127.0.0.1:8080/job/securebank-release/build"
