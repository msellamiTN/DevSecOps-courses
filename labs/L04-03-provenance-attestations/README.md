# L04-03 — Build Provenance and Attestation Verification

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank needs evidence of how a release artifact was built, which source revision produced it and which workflow/builder made the claim.

> **Release project — Phase 4/5 — Supply-chain trust.** Who built this, when, from which commit? Parse verified SLSA provenance into `release-evidence.json` and enforce the release policy — wrong digest or revision must fail closed. **In:** signed artifact + provenance. **Out:** `release-evidence.json` + `release-policy.json` — the trust inputs L04-04 enforces at the cluster. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Generate and independently verify a GitHub SLSA provenance attestation for the exact exported artifact, then enforce subject digest, source revision and workflow identity.

> **You will produce:** `practice/provenance-verification.json` (verifier report), `practice/provenance-evidence.json` (parser output), `practice/release-evidence.json` + `practice/release-policy.json`, `practice/validation-evidence.txt`.

> **Depends on:** L04-01 (SBOM hashes) + L04-02 (signature evidence). Feeds: `release-evidence.json` is the promotion gate consumed by L05-02's capstone manifest.

## 3. Learning Objectives
- Explain provenance subject, predicate, builder and source dependencies.
- Generate an attestation with least-privilege workflow permissions.
- Verify repository, signer workflow and source ref.
- Validate subject digest and source revision before release-policy evaluation.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Source[Protected source revision] --> Build[Trusted build workflow]
  Build --> Artifact[Exported image archive]
  Build --> Attest[Attestation generation]
  Artifact --> Attest
  Attest --> Store[Attestation service]
  Artifact --> Verify[Independent verifier]
  Store --> Verify
  Policy[Expected repo/ref/workflow/digest] --> Verify
  Verify --> Decision[Release evidence decision]
```
The build workflow is a trust boundary. Provenance is only as trustworthy as the builder identity, workflow protections and verification policy.

## 5. Prerequisites
GitHub CLI with attestation support, GitHub Actions OIDC/attestation permissions, exported `reports/securebank-image.tar`, expected repository/ref/commit and the Module 04 evidence parser.

## 6. Starter Environment
- `scripts/module-04/attestation_evidence.py`
- `scripts/module-04/release_policy.py`
- CI reference workflow: `.github/workflows/academy-quality.yml`
- The subject is the exported image archive; do not relabel it as an OCI registry manifest.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant B as Builder
    participant A as Attestation (SLSA)
    participant R as Rekor log
    participant V as Verifier
    B->>A: build inputs: source repo + revision + steps
    A->>R: signed provenance entry
    V->>A: verify artifact ↔ provenance
    A-->>V: builder identity + source_revision match
    V-->>V: trust decision — was it built where it claims?
```
An attestation is a signed statement about a subject and predicate. Provenance describes build origin/process. Finding an attestation is not enough: verify signer workflow, repository, source ref, subject digest and builder identity.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Verify provenance and extract normalized evidence into `practice/`

- **Working directory:** repository root
- **Target files:** `labs/L04-03-provenance-attestations/practice/release-evidence.json`, `release-policy.json` (create)

1. Create your practice branch and verify the attestation using `gh attestation verify` (requires `contents: read`, `id-token: write`, `attestations: write` in CI):

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L04-03 2>/dev/null || git switch practice/L04-03   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice"
   gh attestation verify reports/securebank-image.tar \
     --repo OWNER/REPOSITORY \
     --signer-workflow OWNER/REPOSITORY/.github/workflows/academy-quality.yml \
     --source-ref "$GITHUB_REF" \
     --format json > "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json"
   ```

   <details>
   <summary>Watch the stack — Portainer web UI (optional)</summary>
   
   ```bash
   # module-01-vault ships Portainer; any other lab uses start-or-create:
   docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
     -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
     portainer/portainer-ce:lts --http-enabled
     docker logs data2ai-portainer 2>&1 | grep setup_token   # required at first login
     hostname -I | cut -d" " -f1   # VM IP for host-browser access
   ```
   
   Open `https://localhost:9443` inside the VM or `https://<vm-ip>:9443` from the host (IP shown above; self-signed — accept the warning). Live `localhost` alternative: `vagrant ssh devsec -- -L 9443:localhost:9443`. At first login, paste the `setup_token` printed above, then create the admin password. Every lab container is under **Home -> local**.
   
   </details>

   > **First login?** Get the setup token: `docker logs data2ai-portainer 2>&1 | grep setup_token`


2. Parse the verified output and build `practice/release-evidence.json` + `practice/release-policy.json`:

   ```bash
   python3 scripts/module-04/attestation_evidence.py \
     --report "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" \
     --artifact reports/securebank-image.tar \
     --repository "$GITHUB_REPOSITORY" \
     --revision "$GITHUB_SHA" \
     --ref "$GITHUB_REF" \
     --workflow-path ".github/workflows/academy-quality.yml" \
     --output "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json"
   ```

   The parser does not perform cryptographic verification; it consumes output from the successful constrained verifier.

3. Build `practice/release-evidence.json` and `practice/release-policy.json`. Required schema (enforced by `scripts/module-04/release_policy.py`, which fails closed):

   ```json
   // release-evidence.json
   {
     "artifact":   {"digest": "sha256:<64-hex of reports/securebank-image.tar>"},
     "source":     {"repository": "OWNER/REPOSITORY", "revision": "<40-hex commit>"},
     "sboms":      {"cyclonedx_sha256": "<64-hex>", "spdx_sha256": "<64-hex>", "subject_digest": "sha256:<same artifact digest>"},
     "signature":  {"verified": true, "subject_digest": "sha256:<same>", "signer_identity": "<exact CI identity>", "issuer": "https://token.actions.githubusercontent.com", "verifier": "cosign verify-blob", "verifier_version": "v3.1.6"},
     "provenance": {"verified": true, "subject_digest": "sha256:<same>", "source_repository": "OWNER/REPOSITORY", "source_revision": "<commit>", "builder_identity": "<builder id from parser output>", "issuer": "https://token.actions.githubusercontent.com", "verifier": "gh attestation verify", "verifier_version": "<gh version>"}
   }
   // release-policy.json — one "expected" block the evidence must match exactly
   {"expected": {"artifact_digest": "sha256:<same>", "source_repository": "OWNER/REPOSITORY", "source_revision": "<commit>", "signer_identity": "<same>", "builder_identity": "<same>", "issuer": "https://token.actions.githubusercontent.com"}}
   ```

   Populate `signature.*` from your L04-02 verification and `provenance.*` from `provenance-evidence.json` — never hand-claim a verification that did not run.

   <details>
   <summary>⚡ **Shortcut** — scaffold `release-policy.json` without an editor (digest + commit computed for you)</summary>

   ```bash
   DIGEST="sha256:$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
   COMMIT="$(git rev-parse HEAD)"
   cat > "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/release-policy.json" <<EOF
   {"expected": {"artifact_digest": "$DIGEST", "source_repository": "OWNER/REPOSITORY", "source_revision": "$COMMIT", "signer_identity": "<exact CI identity>", "builder_identity": "<builder id from parser output>", "issuer": "https://token.actions.githubusercontent.com"}}
   EOF
   code "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/release-policy.json"   # replace OWNER/REPOSITORY + the two <…> placeholders
   ```

   </details>

### Offline lab VM path (no GitHub OIDC)

On a clean VM `gh attestation verify` cannot run — keyless verification is a CI-only operation. Per section 18 the VM scope is the *parser mechanics and negative cases*:

1. Write `practice/provenance-verification.json` as a **synthetic** report in the `gh attestation verify --format json` shape (a JSON array of `{"verificationResult": {"statement": {...SLSA v1...}}}` — see `tests/test_module04_attestation_evidence.py` for the exact structure), binding the statement subject digest to your real `reports/securebank-image.tar` SHA-256 and marking the file clearly as synthetic (e.g. a `_synthetic` field).
2. Run `attestation_evidence.py` against it — it must match subject digest, source repo/commit, workflow path and builder identity exactly.
3. Record in your evidence that this is a mechanics rehearsal, not a verified attestation.
4. Exercise BREAK below: mutate subject digest or revision and confirm the parser rejects with `matched=0`.

<details>
<summary>Hint — keep the synthetic marker inside the JSON</summary>

Add `"_synthetic": "LAB VM REHEARSAL — no cryptographic verification performed"` as a field of the report object. `attestation_evidence.py` walks the tree looking for `statement` keys, so extra top-level fields are safe and keep the file honest.

</details>

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. `attestation_evidence.py` passed — why does the README still say it is *not* a cryptographic verifier?
2. Which single field ties the provenance statement to *your* exact build (not just any build in the repo)?

Evaluate `practice/release-evidence.json` against `practice/release-policy.json` using the local grader:

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — release_policy.py passes on practice/release-evidence.json & release-policy.json
LAB SCORE: 1/1 PASS
```

Require one expected SLSA v1 statement, matching subject SHA-256, source repository/commit, workflow repository/ref/path and builder identity. Preserve verifier output, parser output, artifact hash, tool versions and exact commit.

## 10. BREAK — Controlled Failure

Mutate a copy of your report — one claim at a time — and prove each is rejected:

**Step 1 — Copy the report and mutate one claim:**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" /tmp/bad.json

# Break A — different subject digest:
python3 - <<'PYEOF'
import json
r=json.load(open("/tmp/bad.json"))
r[0]["verificationResult"]["statement"]["subject"][0]["digest"]["sha256"]="0"*64
json.dump(r,open("/tmp/bad.json","w"))
PYEOF
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/attestation_evidence.py --report /tmp/bad.json \
  --artifact "$(git rev-parse --show-toplevel)/reports/securebank-image.tar \
  --repository OWNER/REPOSITORY --revision <commit> --ref refs/heads/main \
  --workflow-path .github/workflows/academy-quality.yml --output /tmp/x.json; echo "exit=$?"
```

**Step 2 — Repeat for each claim** — a mismatched `gitCommit`, wrong `workflow.path`, and a foreign `builder.id` — each must independently fail closed.

Expected: `REJECT ... matched=0`. Do not edit signed attestations and present them as authentic.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Identify which claim is mismatched**, rebuild from the intended protected source revision and regenerate provenance through the trusted workflow.

**Step 2 — Re-run the constrained verification on your real report:**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/attestation_evidence.py \
  --report "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" \
  --artifact "$(git rev-parse --show-toplevel)/reports/securebank-image.tar \
  --repository OWNER/REPOSITORY --revision <commit> --ref refs/heads/main \
  --workflow-path .github/workflows/academy-quality.yml \
  --output "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json"
```

Expected: `PASS`.

Re-evaluate the full evidence bundle after any artifact change — a new digest invalidates every downstream claim.

## 12. EXPLAIN — Engineering Reasoning
Explain why provenance is a claim rather than proof of a safe build, why builder identity matters, why the parser is not a cryptographic verifier, and why evidence must bind to one immutable artifact digest.

## 13. CHALLENGE — Independent Engineering
Write a promotion decision using evidence references. Reject a provenance statement from another repository/workflow/ref and document verified claims separately from assumptions.

## 14. SOLUTION — Reference Implementation
The Academy workflow's pinned attestation action and `gh attestation verify` invocation are the reference. The parser independently validates the expected fields only after verifier success; never feed arbitrary unverified JSON to a policy decision.

## 15. CLEANUP
Remove temporary archives and reports after retaining sanitized evidence. Do not retain credentials, tokens or private keys in the evidence pack.

## 16. Evidence Checklist
- [ ] Artifact digest and source commit recorded.
- [ ] Workflow permissions and pinned action revision recorded.
- [ ] Constrained cryptographic verification succeeded.
- [ ] Subject digest, source repository/ref/commit and workflow path matched.
- [ ] Negative mismatch cases rejected.
- [ ] Parser limitation explained.
- [ ] Evidence sanitized, hashed and temporary files cleaned up.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| No attestation found | gh output and workflow run | Attestation step failed or subject path differs | Confirm exact artifact path and job result |
| Verification rejects signer | Signer workflow identity | Workflow/repository/ref mismatch | Align expected identity with trusted release policy |
| Subject digest mismatch | Archive hash and statement | Artifact changed after attestation | Rebuild and attest the exact final artifact |
| Parser rejects predicate | JSON path/schema details | Wrong predicate version or malformed report | Inspect verifier output; do not bypass required fields |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Run the local artifact/hash and negative parser cases on both snapshots; keyless GitHub attestation remains a CI workflow operation. Record OS/build, exact commit, CLI versions, subject digest, verification constraints, negative tests, cleanup and hashed evidence. Do not infer WSL2 validation from Windows runner status.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 1/1 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L04-03/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
The provenance claim is cryptographically verified under exact identity constraints, all required subject/source/workflow fields match, negative cases fail closed and cleanup is verified.
