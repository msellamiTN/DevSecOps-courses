# L04-01 — SBOM Generation, Validation and Risk Evaluation

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (current revision CI and VM validation pending) · Practitioner · 120 minutes

## 1. Business Scenario
SecureBank needs an inventory of the exact container artifact being released and a repeatable way to evaluate vulnerability and license risk without confusing inventory with assurance.

> **Release project — Phase 4/5 — Supply-chain trust.** Hardest question of the release: prove *what* the artifact contains, bound to its exact bytes. **Input:** `reports/securebank-image.tar` (from L02-02). Export the image to `practice/securebank-image.tar`, hash it, and use that archive as the input to every Trivy run. The Docker tag is a mutable alias, not artifact identity. A REJECT can be the correct fail-closed outcome. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Generate CycloneDX and SPDX SBOMs for one immutable image, validate structure and hashes, run the vulnerability/license gate, and exercise the narrowly scoped VEX governance example.

> **You will produce:** `practice/securebank-image.tar`, `practice/securebank.cdx.json`, `practice/securebank.spdx.json`, `practice/sbom.sha256`, `practice/trivy-vulns.json`, `practice/trivy-license.json` (supplementary license evidence), `practice/sbom-risk-decision.json`, `practice/validation-evidence.txt`.
>
> **Dependency-Track extension evidence:** `practice/dependency-track-current-bom.cdx.json`, `practice/dependency-track-vdr.cdx.json`, and `practice/dependency-track-evidence.sha256` (generated after successful import and analysis).

> **Depends on:** L02-02 (`securebank-api:hardened-ci` image). Feeds: these SBOMs are the artifact evidence L04-02 signs, L04-03 attests, and L05-02 binds in the capstone manifest.

## 3. Learning Objectives
- Explain SBOM purpose, scope and limitations.
- Generate CycloneDX and SPDX for the same artifact.
- Bind inventories to an immutable image identity and verify sidecar hashes.
- Apply vulnerability/license policy and understand exact VEX scope.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Image[Exact SecureBank input archive SHA-256] --> Trivy[Trivy SBOM generator]
  Trivy --> C[ CycloneDX ]
  Trivy --> S[ SPDX ]
  C --> Hash[SHA-256 sidecar + validator]
  S --> Hash
  Image --> Vuln[Trivy vulnerability scan]
  Vuln --> Gate[Vulnerability/license risk gate]
  Hash --> Gate
  VEX[Scoped VEX + separate approval] --> Gate
  Gate -->|pass / block| Decision[Release decision]
```
The image, scanner database, SBOM files and VEX approval are separate trust inputs. A locally generated hash sidecar is not an authenticated signature.

## 5. Prerequisites
Docker Engine/Desktop, Trivy 0.76.0 (pinned — see L02-01), Python 3.12+, the Module 04 scripts/policy/schema files, and the hardened SecureBank image `securebank-api:hardened-ci`. If the image does not exist locally, build the reference from L02-02 first (same recipe CI uses):

```bash
docker build -t securebank-api:hardened-ci \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/solution/Dockerfile" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
```

After the build (or if the image already exists), export it from the repository root:

```bash
mkdir -p labs/L04-01-sbom-engineering/practice
docker save --output labs/L04-01-sbom-engineering/practice/securebank-image.tar securebank-api:hardened-ci
sha256sum labs/L04-01-sbom-engineering/practice/securebank-image.tar
```

Trivy consumes this archive via `trivy image --input ...`. The hash fingerprints the input bytes; it is not a signature, attested provenance, or proof of SBOM completeness.

Use synthetic images and metadata only.

## 6. Starter Environment
- `scripts/module-04/sbom_validate.py`
- `scripts/module-04/sbom_risk_gate.py`
- `policy/sbom-risk-policy.example.json`
- `policy/openvex-governance.example.json`
- `schemas/openvex-governance.schema.json`

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant Dev as Learner
    participant Img as Image/artifact
    participant Sy as Trivy
    participant B as CycloneDX/SPDX SBOM
    participant R as Risk decision
    Img->>Sy: inventory packages
    Sy-->>B: components + versions + licenses
    B->>R: per-component accept/flag
    R-->>Dev: supply-chain visibility evidence
```
An SBOM is an inventory, not a vulnerability verdict, signature or completeness guarantee. CycloneDX and SPDX may model relationships and metadata differently. Scanner output depends on tool version, database freshness and image visibility.

> **Deck variant (labs 04.1–04.2):** the deck uses **Syft** to generate (`syft $IMG -o cyclonedx-json > sbom.cdx.json`) and **Grype** to scan the SBOM (`grype sbom:sbom.cdx.json`) — the key property is that scanning the SBOM detects newly-disclosed CVEs *without rebuilding the image*. This lab uses Trivy for both; the Syft+Grype pair is an equivalent toolchain. Whatever tool you use, the artifact binding (`sbom.sha256`) is the control.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/` and generate CycloneDX + SPDX SBOMs

- **Working directory:** repository root
- **Target files:** `labs/L04-01-sbom-engineering/practice/securebank-image.tar`, `securebank.cdx.json`, `securebank.spdx.json`, `sbom.sha256` (create)

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
git checkout main && git pull   # sync the latest course content
git switch -c practice/L04-01 2>/dev/null || git switch practice/L04-01   # create or reuse your branch
git merge main --no-edit   # carry the latest fixes onto it
mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice"
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format spdx-json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json"
(cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank-image.tar securebank.cdx.json securebank.spdx.json > sbom.sha256)
```

<details>
<summary>Portainer — security warning (optional)</summary>

Portainer administers the Docker engine. Mounting `/var/run/docker.sock:ro` does **not** make the Docker API read-only: a client with socket access can still ask the daemon to perform privileged operations. Use Portainer only on an isolated, disposable lab VM; do not expose its ports to untrusted networks or reuse this container on a production host. Docker CLI is sufficient for this lab.

</details>


### Task 2 — Validate SBOM structure and evaluate vulnerability/license risk

- **Target file:** `labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json` (create)

```bash
python3 scripts/module-04/sbom_validate.py \
  --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"

trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --scanners vuln --format json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json"

# Supplementary package-license evidence (not consumed directly by the current risk-gate CLI)
trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --scanners license --format json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-license.json"

if python3 scripts/module-04/sbom_risk_gate.py \
  --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --vulnerabilities "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json" \
  --policy policy/sbom-risk-policy.example.json \
  --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json"; then
  gate_rc=0
else
  gate_rc=$?
fi
if [ "$gate_rc" -gt 1 ]; then
  echo "Risk gate execution/configuration error (exit $gate_rc)" >&2
  exit "$gate_rc"
fi
echo "Evaluation complete: exit 0 = PASS, exit 1 = REJECT."
```

<details>
<summary>Hint — `sbom_risk_gate.py` REJECTs on a clean build</summary>

A fresh Debian base may produce HIGH CVEs and package-level license identifiers. A **REJECT** is expected when a finding actually matches the configured policy. However, do not interpret a package-level `GPL-3.0-only` identifier as proof that every installed file in that package is distributed under GPL-3.0-only. Use the license-evidence investigation below before making a compliance conclusion. The grader validates the stored decision and recomputes it from the CycloneDX SBOM, Trivy vulnerability report and repository policy; it does not require PASS.

</details>

### License evidence investigation — Debian packages

The separate `trivy-license.json` report is useful diagnostic evidence for OS packages analyzed by Trivy's `dpkg` analyzer. Trivy documents that Debian package license detection consults `/usr/share/doc/*/copyright`; Debian copyright files contain file-scoped declarations and are not a simple, universally machine-readable package license expression. See the [Trivy license scanner documentation](https://trivy.dev/docs/latest/scanner/license/) and the [Debian copyright-format specification](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/).

**Observed investigation — `libgmp10` in the SecureBank Debian image**

The package record reported by Trivy included:

- `AnalyzedBy: dpkg`;
- a `Licenses` array containing `GPL-2.0-or-later`, `LGPL-3.0-or-later`, `GPL-3.0-or-later`, `GPL-3.0-only`, `LGPL-3.0-only`, and a Bison-exception string;
- installed-file paths including `/usr/lib/x86_64-linux-gnu/libgmp.so.10.5.0` and `/usr/share/doc/libgmp10/copyright`.

The corresponding Debian copyright file states:

- `Files: *` — `License: GPL-2+ or LGPL-3+`; its explanatory text says the GNU MP Library may be distributed under either license, or both in parallel;
- separate `Files:` patterns for demonstration sources — `License: GPL-3+`;
- `demos/calc/calc.[ch]` — `GPL-3+ with Bison exception`.

These declarations have different file scopes. In SPDX terminology, `GPL-3+` means `GPL-3.0-or-later`, not `GPL-3.0-only`. The package-level `Licenses` array does not map each identifier to a specific installed file or show the effective license expression for `libgmp.so.10.5.0`. The presence of `GPL-3.0-only` in that array is therefore a discrepancy requiring investigation, not by itself proof that the shared library is GPL-3.0-only. Do not silently discard it or automatically grant an exception.

Reproduce the evidence against the same image:

```bash
P=labs/L04-01-sbom-engineering/practice

# Inspect the package-level Trivy license record.
jq '
  .. | objects
  | select(.Name? == "libgmp10" or .name? == "libgmp10")
  | {
      Name, Version, Licenses, AnalyzedBy,
      InstalledFiles
    }
' "$P/trivy-license.json"

# Inspect Debian's package version, file list and file-scoped copyright declarations.
docker run --rm --entrypoint sh securebank-api:hardened-ci -c '
dpkg-query -W libgmp10
dpkg-query -L libgmp10
nl -ba /usr/share/doc/libgmp10/copyright | sed -n "1,110p"
'
```

**Important interpretation rules**

1. A Trivy package `Licenses` array is detection metadata; it is not necessarily a single SPDX expression. Do not combine its entries with `AND` or `OR` unless the source provides that expression and its scope.
2. Preserve the raw scanner report, package identity/version, analyzer, installed-file evidence and the original Debian copyright file.
3. Treat a disagreement between package-level scanner output and file-scoped declarations as **REVIEW** until the attribution is resolved. Validate the actual distributed binary and source/package evidence before assigning a legal conclusion.
4. The current `sbom_risk_gate.py` reads license identifiers serialized in CycloneDX and compares configured denied strings exactly. It does **not** parse full SPDX expressions, map license identifiers to installed paths, or consume `trivy-license.json` directly. This report is supplementary evidence, not an input to the current grader.
5. Do not edit generated CycloneDX/SPDX files or scanner JSON to make a policy pass. Do not remove `GPL-3.0-only` from the deny policy merely to make this example green. Record the discrepancy, investigate it, and make any policy exception through a separately governed process.

For this lab, the appropriate conclusion from the shown evidence is **license attribution requires review**. It is not a finding that the `libgmp10` shared library is definitively GPL-3.0-only, and it is not authorization to pass the package. Vulnerability findings remain independent: a license review does not suppress HIGH/CRITICAL/UNKNOWN vulnerability findings.

### Central SBOM portfolio analysis — OWASP Dependency-Track

Trivy generates and evaluates the local artifact evidence in this lab. **OWASP Dependency-Track** adds a portfolio-level component analysis capability: it ingests CycloneDX BOMs, creates or updates project/version inventories, evaluates vulnerability and license/security/operational policies, and continuously re-analyzes tracked components as intelligence changes. It complements the local scan; it does not replace the immutable artifact binding, the local gate, or signature/provenance controls.

Project: [Dependency-Track](https://github.com/DependencyTrack/dependency-track) · [Official documentation](https://dependencytrack.github.io/docs/next/) · [BOM upload guide](https://dependencytrack.github.io/docs/next/guides/user/uploading-boms/).

**Important format distinction:** this lab's CycloneDX JSON is the integration artifact. The SPDX SBOM remains useful for interchange and comparison, but this documented Dependency-Track flow uploads the CycloneDX BOM.

#### Deployment and access

For a disposable training environment, follow the version-matched official [Docker Compose installation instructions](https://dependencytrack.org/). Do not copy an old Compose file from a tutorial or pin a floating `latest` image in a repeatable course deployment. Record the selected Dependency-Track release and image digests in the lab evidence. The v5 architecture uses separate API server and frontend images and PostgreSQL; v5 is not an in-place upgrade from v4, so do not mix v4 and v5 deployment instructions.

Create a dedicated least-privilege service account for the lab. The upload workflow needs `BOM_UPLOAD`; first-upload project auto-creation additionally needs an appropriate project-creation permission such as `PROJECT_CREATION_UPLOAD` (or an authorized portfolio-management permission). Never put an API key in the repository, shell history, SBOM, or screenshots. Supply it through an environment variable or CI secret.

Set the endpoint and credential in the shell (replace the example URL with the address of your lab instance):

```bash
# v5 quickstart: API server on 8080, browser frontend on 8081
export DT_URL="http://localhost:8080"
export DT_UI_URL="http://localhost:8081"
read -rsp "Dependency-Track API key: " DT_API_KEY
echo
export DT_API_KEY
```

Use TLS and an appropriate secret store for any non-local or shared environment. Do not expose the training server or its default bootstrap credentials to an untrusted network.

#### Upload the CycloneDX BOM

The upload API returns a processing token. A successful HTTP upload means the BOM was accepted for asynchronous processing; it does **not** mean vulnerability and policy analysis has completed.

```bash
P=labs/L04-01-sbom-engineering/practice

UPLOAD_JSON=$(curl --fail --silent --show-error \
  -X POST "$DT_URL/api/v1/bom" \
  -H "X-Api-Key: $DT_API_KEY" \
  -F "projectName=SecureBank API" \
  -F "projectVersion=training-1.0" \
  -F "autoCreate=true" \
  -F "bom=@$P/securebank.cdx.json")

printf '%s\n' "$UPLOAD_JSON" | jq .
DT_TOKEN=$(printf '%s\n' "$UPLOAD_JSON" | jq -er '.token')
DT_PROJECT_UUID=$(printf '%s\n' "$UPLOAD_JSON" | jq -er '.projectUuid')
export DT_TOKEN DT_PROJECT_UUID
```

For CI, use a project UUID where possible or a deterministic project name/version convention. Avoid creating a new project version for every arbitrary branch unless that is an intentional portfolio model. Production pipelines should use a service identity rather than a human API key.

#### Wait for processing before querying violations

Poll the event token with a bounded timeout. The token covers BOM import and the follow-up vulnerability analysis and policy evaluation:

```bash
deadline=$((SECONDS + 300))
while [ "$SECONDS" -lt "$deadline" ]; do
  EVENT_JSON=$(curl --fail --silent --show-error \
    -H "X-Api-Key: $DT_API_KEY" \
    "$DT_URL/api/v1/event/token/$DT_TOKEN")
  printf '%s\n' "$EVENT_JSON" | jq .
  STATUS=$(printf '%s\n' "$EVENT_JSON" | jq -r '.status // empty')

  case "$STATUS" in
    COMPLETED)
      echo "Dependency-Track import and analysis completed."
      break
      ;;
    FAILED)
      echo "Dependency-Track processing failed." >&2
      exit 1
      ;;
    PENDING|RUNNING)
      sleep 3
      ;;
    *)
      echo "Unexpected or missing event status: $STATUS" >&2
      exit 2
      ;;
  esac
done

[ "${STATUS:-}" = "COMPLETED" ] || {
  echo "Timed out waiting for Dependency-Track processing." >&2
  exit 1
}
```

Only after `COMPLETED` should a subsequent CI step query the project, findings, or policy-violation endpoints and decide whether to fail the pipeline. Do not infer a clean result from a missing or unknown event status. Use the exact API response and project UUID returned by the server; do not hardcode an invented project identifier.

#### Read and visualize the imported lab results

Once the event token is `COMPLETED`, the uploaded BOM has been imported and the associated vulnerability analysis and policy evaluation have finished. Use both the web interface and the export API; they answer different inspection needs.

**1. Explore the project in the web interface**

Open the frontend (not the API server):

```text
http://localhost:8081
```

Navigate to **Projects → SecureBank API → training-1.0**. Depending on the deployment's frontend version and the permissions of your account, inspect these project views:

| View | What to inspect |
|---|---|
| Project overview / Dashboard | Project-level component and risk summary; use the portfolio dashboard to compare project risk and follow trends over time. |
| Components | Search for `libgmp10`; inspect component name/version, Package URL (PURL), declared license metadata and available component details. |
| Audit Vulnerabilities | Review vulnerability IDs, affected components, severity/rating, and existing analysis decisions. Open a finding to inspect its details and audit history. |
| Policy Violations | Review License, Security and Operational violations, the matched policy and inherited state (`INFO`, `WARN`, or `FAIL`). |

For the portfolio view, return to the main **Dashboard**. Dependency-Track provides risk scores and trends at portfolio, project and component level. Capture evidence screenshots of the project overview, the `libgmp10` component details, the vulnerability list, and policy violations. Redact project identifiers, hostnames, usernames and secrets where needed.

**Interpret the screen carefully:**

- A component inventory is not a vulnerability finding. A component may be present without a known vulnerability being matched.
- A zero-findings view is not automatically proof of zero risk. Check that vulnerability sources and the relevant analyzers are enabled, the project analysis completed, and the component has identifiers (PURL/CPE) usable by those sources.
- Policy violations exist only when configured policies match. No policy violation does not mean that no vulnerabilities or license concerns exist.
- Dependency-Track findings can differ from Trivy because their analyzers, intelligence sources, identifiers, database freshness and analysis times may differ. Preserve both tool outputs rather than forcing counts to match.
- For `libgmp10`, use the Components view to inspect the imported CycloneDX license metadata, then compare it with the Debian `copyright` evidence. Dependency-Track does not reconstruct the file-level scope absent from the uploaded BOM; keep the attribution as **REVIEW** until independently resolved.

**2. Export the processed BOM and vulnerability disclosure report (VDR)**

The upload response includes `projectUuid`; the upload step above saves it in `DT_PROJECT_UUID`. Export the current component inventory and the VDR after processing completes:

```bash
P=labs/L04-01-sbom-engineering/practice

# Current CycloneDX inventory and dependency graph
curl --fail --silent --show-error \
  -H "X-Api-Key: $DT_API_KEY" \
  "$DT_URL/api/v1/bom/cyclonedx/project/$DT_PROJECT_UUID" \
  -o "$P/dependency-track-current-bom.cdx.json"

# Detailed vulnerabilities plus recorded analysis decisions
curl --fail --silent --show-error \
  -H "X-Api-Key: $DT_API_KEY" \
  "$DT_URL/api/v1/bom/cyclonedx/project/$DT_PROJECT_UUID?variant=vdr" \
  -o "$P/dependency-track-vdr.cdx.json"
```

The default BOM export contains the current project inventory and dependency graph. The `variant=vdr` export adds detailed vulnerability information and recorded analysis decisions. These are **Dependency-Track exports**, not replacements for the original Trivy SBOM; retain them as separate evidence. The VDR endpoint requires portfolio-read and vulnerability-read permissions (for example `VIEW_PORTFOLIO` plus `VIEW_VULNERABILITY` or the applicable analysis-read permission).

Generate a compact, readable terminal summary from the VDR:

```bash
jq '{
  project: (.metadata.component // {}),
  component_count: ((.components // []) | length),
  vulnerability_count: ((.vulnerabilities // []) | length),
  severity_counts: ([
    .vulnerabilities[]?
    | (.ratings // [])[]?
    | (.severity // "UNKNOWN")
  ] | group_by(.) | map({severity: .[0], count: length})),
  findings: [
    .vulnerabilities[]?
    | {
        id,
        source: (.source.name // "unknown"),
        severity: ([.ratings[]?.severity // "UNKNOWN"] | unique),
        affected_components: ((.affects // []) | length),
        analysis_state: (.analysis.state // "NOT_SET"),
        justification: (.analysis.justification // null)
      }
  ]
}' "$P/dependency-track-vdr.cdx.json"
```

Keep the export separate from `sbom.sha256`: that sidecar binds the original input archive and the two original Trivy SBOM files. Hash the Dependency-Track exports independently:

```bash
(cd "$P" && sha256sum \
  dependency-track-current-bom.cdx.json \
  dependency-track-vdr.cdx.json \
  > dependency-track-evidence.sha256)
```

**3. Compare the tool results without conflating them**

Compare:
- original Trivy CycloneDX component count and the Dependency-Track current-BOM component count;
- Trivy vulnerability IDs/severities and Dependency-Track VDR IDs/ratings;
- Trivy/CycloneDX license metadata and the component license data shown in Dependency-Track;
- local risk-gate decision and Dependency-Track policy violations.

Differences are investigation signals, not necessarily defects. Record tool versions, analysis time, project UUID, event token status, enabled data sources/analyzers, and the exact artifact digest. Do not claim the Dependency-Track result validates Trivy's result or vice versa.

Official references: [Project dashboard and trends](https://dependencytrack.github.io/docs/next/), [CycloneDX export formats](https://dependencytrack.github.io/docs/next/reference/file-formats/), and [VDR/VEX content](https://dependencytrack.github.io/docs/next/reference/vex-and-vdr/).

#### Configure and interpret policy

Create license groups and policies in Dependency-Track that reflect the organization's approved-license and prohibited-license rules. Dependency-Track supports license, security and operational policy violations. License policies operate on the licenses declared/detected for components; they do not remove the need to inspect ambiguous upstream metadata.

For the `libgmp10` investigation above, keep the observed discrepancy as a **REVIEW** item. Do not automatically translate every package-level identifier in Trivy's `Licenses` array into a legal conclusion about the shared library. Compare the CycloneDX component metadata imported into Dependency-Track with the Debian copyright file and preserve the evidence. Dependency-Track can centralize policy and review, but cannot infer file-level legal scope when the submitted BOM does not carry that mapping.

**Do not treat a Dependency-Track policy violation as a Trivy CVE finding, or vice versa.** Keep source evidence, scanner findings, platform policy violations and human dispositions as separate records.

#### CI/CD placement

Recommended release sequence:

```mermaid
flowchart TD
  A[Build exact container image] --> B[Export and hash image archive]
  B --> C[Generate CycloneDX and SPDX]
  C --> D[Validate SBOM structure and hashes]
  D --> E[Trivy vulnerability scan + local risk gate]
  C --> F[Upload CycloneDX to Dependency-Track]
  F --> G[Poll processing token to COMPLETED]
  G --> H[Query project findings and policy violations]
  E --> I{Local gate}
  H --> J{Portfolio policy}
  I --> K[Release decision]
  J --> K
  K --> L[Sign and attest exact release artifact]
```

The local Trivy gate and Dependency-Track policy result are independent controls. Define an explicit release policy for how the two results are combined; preserve both results in release evidence. Dependency-Track's analysis is asynchronous, so the pipeline must poll the upload token and enforce a finite timeout.

**Learning outcome:** Trivy answers “what did this scan find for this artifact now?” Dependency-Track answers “where are these components used across our portfolio, what policy violations apply, and what new risk emerges as intelligence changes?” Neither question replaces artifact authenticity or provenance.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. Why must CycloneDX and SPDX be generated from the *same hashed input archive*, rather than rerunning Trivy against a mutable Docker tag?
2. The risk gate returned `REJECT` on a clean build — what policy inputs drive that outcome besides CVEs?

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — CycloneDX, SPDX, input archive and SHA-256 sidecar validate
[PASS] Task 2 — stored risk decision matches a fresh policy evaluation
LAB SCORE: 2/2 PASS
```

Record image ID/digest, Trivy version/database timestamp, SBOM document identity, package/component counts, hashes and validator result. The gate requires at least one Trivy `Results` entry; an empty list is rejected because it does not demonstrate that a usable scan ran. HIGH/CRITICAL and UNKNOWN severity reject; missing/unrecognized severity is an execution error (fail-closed); denied license strings are compared exactly (not by a full SPDX expression parser); unknown license metadata follows policy. Exit codes: `0` PASS, `1` REJECT, `2` input/execution error.

## 10. BREAK — Controlled Failure

**Break A — stale hash sidecar.** Modify one SBOM record without regenerating `sbom.sha256`:

**Step 1 — Temporarily tamper the CycloneDX file at its manifest path (the shell trap restores it even if validation fails):**

```bash
CDX="$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
cp "$CDX" "$CDX.backup"
trap 'mv "$CDX.backup" "$CDX"' EXIT
python3 - "$CDX" <<'PYEOF'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
doc = json.loads(path.read_text(encoding="utf-8"))
doc["components"][0]["name"] = "tampered-name"
path.write_text(json.dumps(doc), encoding="utf-8")
PYEOF
```

**Step 2 — Re-run the validator — the hash binding must break:**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py" --cyclonedx "$CDX" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"; rc=$?; mv "$CDX.backup" "$CDX"; trap - EXIT; echo "exit=$rc"
```

Expected: `FAIL` — hash mismatch proves the sidecar is bound to exact bytes.

**Break B — policy rejection.** Inject a synthetic HIGH finding or denied license into a copy of `trivy-vulns.json` and rerun `sbom_risk_gate.py` — the gate must still `REJECT`. Do not edit the real scanner output and present it as authentic.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Regenerate the SBOM from the exact image:**

```bash
trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
```

**Step 2 — Regenerate the hash sidecar over both SBOMs:**

```bash
(cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank-image.tar securebank.cdx.json securebank.spdx.json > sbom.sha256)
```

**Step 3 — Re-run validation:**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py" --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"
```

Expected: `PASS`.

For vulnerability findings, update/rebuild the artifact or document a policy-approved exception; never edit scanner output to pretend a vulnerability was fixed.

## 12. EXPLAIN — Engineering Reasoning
Explain the difference between hash consistency and authenticity, inventory and completeness, vulnerability detection and exploitability, and policy warning versus rejection. Explain why the example license list is not legal advice.

## 13. CHALLENGE — Independent Engineering
Compare CycloneDX and SPDX inventories. Produce an artifact record with immutable digest, tool/database versions, formats, component counts, hashes, risk decision and known omissions. Extend a positive/negative policy test without weakening fail-closed behavior.

## 14. SOLUTION — Reference Implementation
The validator and risk gate under `scripts/module-04/` are the reference. The example policy and VEX bundle are synthetic teaching artifacts. The VEX code supports a constrained OpenVEX-shaped subset, not full official schema or cryptographic approval verification.

## 15. CLEANUP
Remove temporary image tags and reports after retaining sanitized evidence. Never commit sensitive SBOM metadata or credentials.

## 16. Evidence Checklist
- [ ] Exact commit, image digest, OS/build and tool/database versions recorded.
- [ ] CycloneDX and SPDX generated from the same artifact.
- [ ] Structure/inventory and SHA-256 checks passed.
- [ ] Vulnerability/license positive and negative policy cases captured.
- [ ] VEX exact vulnerability/PURL/digest scope and approval expiry tested.
- [ ] Evidence sanitized, hashed and cleanup verified.
- [ ] Dependency-Track event token reached `COMPLETED`; project views/screenshots and current BOM/VDR exports were captured and hashed (when the extension is run).

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| Image not found | Docker inspect output | Wrong tag or build not loaded | Build/load the expected image; record its immutable ID |
| Empty SBOM | Trivy log and component count | Unsupported target or wrong image | Verify image and scanner support |
| Hash validation fails | SHA256SUMS and file hash | File changed after manifest generation | Regenerate from artifact and hash again |
| VEX does not suppress | Gate decision details | PURL/digest/ID mismatch or expired approval | Correct exact scope; never broaden with wildcards |
| Risk gate rejects UNKNOWN | Vulnerability JSON | Missing severity is fail-closed | Investigate metadata; do not downgrade automatically |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop snapshots for the current validator/grader revision.** Execute image build/load, both SBOM generators, structural/hash checks, vulnerability/license positive and negative tests, VEX expiry/scope cases and cleanup on both snapshots. Capture OS/build, Docker/Trivy/database versions, image digest and SHA-256 evidence. CI evidence is separate.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): historical PASS — grader 2/2 on commit `9320386`.** This predates the strengthened validator and grader in this revision and does not validate the current implementation. A complete rerun is required. The VM was persistent, not a restored clean snapshot.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
Both inventories describe the same immutable image, integrity and policy checks behave correctly, VEX scope is exact, the learner explains limitations and cleanup is verified.
