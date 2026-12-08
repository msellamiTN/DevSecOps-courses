#!/usr/bin/env bash
# L02-01 helper: scans the whole repository filesystem with Trivy
# (vulnerabilities + secrets + misconfigurations) into practice/filesystem.json.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
LAB_DIR="$REPO_ROOT/labs/L02-01-container-scanning"
OUT="$LAB_DIR/practice/filesystem.json"

command -v trivy >/dev/null 2>&1 || { echo "ERROR: trivy is required (see Prerequisites §5)." >&2; exit 1; }

echo "==> Scanning filesystem $REPO_ROOT -> $OUT"
trivy fs --scanners vuln,secret,misconfig --format json --output "$OUT" "$REPO_ROOT"

python3 - "$OUT" <<'PY'
import json, sys
from collections import Counter
d = json.loads(open(sys.argv[1]).read())
kinds = Counter(); sev = Counter()
for r in d.get("Results") or []:
    kinds[r.get("Class", "?")] += len(r.get("Vulnerabilities") or [])
    kinds[r.get("Class", "?")] += len(r.get("Misconfigurations") or [])
    kinds[r.get("Class", "?")] += len(r.get("Secrets") or [])
    for v in r.get("Vulnerabilities") or []:
        sev[v["Severity"]] += 1
print(f"==> result classes {dict(kinds)} — vuln severities {dict(sev)}")
PY
