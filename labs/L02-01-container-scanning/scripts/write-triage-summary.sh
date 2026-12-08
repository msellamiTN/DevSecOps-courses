#!/usr/bin/env bash
# L02-01 helper: computes real numbers from practice/image-vulnerabilities.json
# and writes a pre-filled practice/triage-summary.md. Edit the decision line
# afterwards — it is YOUR analysis. Existing summaries are kept unless --force.
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
LAB_DIR="$REPO_ROOT/labs/L02-01-container-scanning"
REPORT="$LAB_DIR/practice/image-vulnerabilities.json"
OUT="$LAB_DIR/practice/triage-summary.md"
IMAGE="securebank-api:training"

[[ -f "$REPORT" ]] || { echo "ERROR: $REPORT missing — run scripts/scan-image.sh first." >&2; exit 1; }
if [[ -f "$OUT" && "${1:-}" != "--force" ]]; then
    echo "==> $OUT already exists — edit it directly (or rerun with --force)."
    exit 0
fi

IMAGE_ID="$(docker image inspect "$IMAGE" --format '{{.Id}}' 2>/dev/null | sed 's/^sha256://' | cut -c1-12 || echo "n/a")"
TRIVY_V="$(trivy --version 2>/dev/null | awk '/^Version:/ {print $2; exit}')"

python3 - "$REPORT" "$OUT" "$IMAGE_ID" "$TRIVY_V" "$IMAGE" <<'PY'
import json, sys
from collections import Counter

report, out, image_id, trivy_v, image = sys.argv[1:6]
d = json.loads(open(report).read())
sev = Counter(); pkgs = Counter(); fix = tot = 0
for r in d.get("Results") or []:
    for v in r.get("Vulnerabilities") or []:
        tot += 1
        sev[v["Severity"]] += 1
        pkgs[v["PkgName"]] += 1
        fix += bool(v.get("FixedVersion"))
top = ", ".join(f"{p} ({n})" for p, n in pkgs.most_common(5)) or "none"
sevline = ", ".join(f"{s} {n}" for s, n in sorted(sev.items(), key=lambda kv: -kv[1])) or "none"

open(out, "w").write(f"""# Triage Summary — L02-01 container scanning

- **Image:** {image} (id sha256:{image_id})
- **Scanner:** Trivy {trivy_v} — DB mirror.gcr.io/aquasec/trivy-db:2
- **Findings:** {tot} vulnerabilities — {sevline}
- **Top packages:** {top}
- **Fix availability:** {fix}/{tot} have a FixedVersion — an upgrade path exists
- **Filesystem scan:** vuln+secret+misconfig on the repo — fixture secret detected in
  secret-fixture.conf (raw value intentionally not copied into this evidence)
- **Decision:** gate promotion on findings with fixes; document accepted risk for the
  {tot - fix} unfixable findings; rebuild on a newer base image to reduce the libc/ssl surface
""")

print(f"==> Wrote {out} — review and edit the Decision line; never paste raw secret values.")
PY
