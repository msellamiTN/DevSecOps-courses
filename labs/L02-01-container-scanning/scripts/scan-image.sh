#!/usr/bin/env bash
# L02-01 helper: builds the L02-02 starter image and runs a Trivy vulnerability
# scan on it. Safe to repeat: image and JSON report are regenerated each run.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
LAB_DIR="$REPO_ROOT/labs/L02-01-container-scanning"
OUT="$LAB_DIR/practice/image-vulnerabilities.json"
IMAGE="securebank-api:training"
DOCKERFILE_DIR="$REPO_ROOT/labs/L02-02-container-hardening/starter"

command -v trivy >/dev/null 2>&1 || { echo "ERROR: trivy is required (see Prerequisites §5)." >&2; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "ERROR: docker is required." >&2; exit 1; }

trivy --version | head -1
echo "==> Building $IMAGE from the L02-02 starter Dockerfile..."
docker build -t "$IMAGE" -f "$DOCKERFILE_DIR/Dockerfile" "$DOCKERFILE_DIR"

echo "==> Scanning $IMAGE -> $OUT"
trivy image --scanners vuln --format json --output "$OUT" "$IMAGE"

python3 - "$OUT" <<'PY'
import json, sys
from collections import Counter
d = json.loads(open(sys.argv[1]).read())
sev = Counter(); fix = tot = 0
for r in d.get("Results") or []:
    for v in r.get("Vulnerabilities") or []:
        tot += 1
        sev[v["Severity"]] += 1
        fix += bool(v.get("FixedVersion"))
print(f"==> {tot} findings {dict(sev)} — fixable {fix}/{tot}")
PY
