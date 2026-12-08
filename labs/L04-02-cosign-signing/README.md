# L04-02 — Cosign Artifact Signing and Verification

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

> **Status:** BUILDING (CI passed; VM not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank must prove that the exact release artifact has a signature from an identity trusted by the release policy, while recognizing that a signature does not prove the artifact is harmless.

> **Release project — Phase 4/5 — Supply-chain trust.** An SBOM describes; a signature *binds*. Sign the exact image tar digest with cosign (keyless in CI, local keypair on VM) and prove tamper is rejected. **In:** `securebank-image.tar` + SBOM. **Out:** `signing-policy.json` + `Verified OK` evidence — feeds L04-03's release evidence. See the [full project story](../../docs/scenario-based-labs.md).

## 2. Mission
Sign the exact exported training artifact, verify payload integrity and signer identity, reject tampering and explain transparency-log privacy.

> **You will produce:** `practice/signing-policy.json` (exact digest+identity policy), `practice/securebank-image.sigstore.json` (bundle), `practice/verification-evidence.txt` (`Verified OK` proof), `practice/validation-evidence.txt`.

> **Depends on:** L04-01 (`reports/securebank-image.tar` + image). Feeds: the verified signature becomes `signature.*` evidence in the L04-03 release bundle and L05-02 manifest.

## 3. Learning Objectives
- Distinguish digest, signature, certificate identity and issuer.
- Use Cosign keyless signing with a constrained workflow identity.
- Reject tampered payloads and identity mismatches.
- Explain public Sigstore transparency evidence and its privacy implications.

## 4. Architecture and Trust Boundaries
```mermaid
flowchart LR
  Artifact[Exported SecureBank image archive] --> Sign[Cosign keyless signer]
  OIDC[GitHub OIDC identity] --> Sign
  Sign --> Bundle[Sigstore bundle + Rekor evidence]
  Artifact --> Verify[Constrained verifier]
  Bundle --> Verify
  Policy[Expected identity + issuer] --> Verify
  Verify -->|valid| Accept[Integrity claim accepted]
  Verify -->|invalid / tampered| Reject[Reject]
```
The workflow identity provider and transparency service are external trust dependencies. The bundle is public verification material, not a private evidence store.

## 5. Prerequisites
Docker/Buildx export, Cosign 3.1.6 (pinned/checksummed CI reference), GitHub OIDC in CI or disposable local key pair, SHA-256 tools and synthetic training artifacts.

Install the checksum-pinned Cosign binary on a clean Linux VM:

```bash
cd /tmp
curl -fsSLO https://github.com/sigstore/cosign/releases/download/v3.1.6/cosign-linux-amd64
curl -fsSLO https://github.com/sigstore/cosign/releases/download/v3.1.6/cosign_checksums.txt
grep "cosign-linux-amd64$" cosign_checksums.txt | sha256sum -c -   # must print: OK
sudo install -o root -g root -m 0755 cosign-linux-amd64 /usr/local/bin/cosign
cosign version | grep GitVersion                               # expect v3.1.6
```

## 6. Starter Environment
- Exported artifact: `reports/securebank-image.tar`. Create it from the hardened image built in L04-01 if it does not exist yet:

  ```bash
  mkdir -p reports
  docker save securebank-api:hardened-ci -o reports/securebank-image.tar
  ```

- Bundle output: `reports/securebank-image.sigstore.json`.
- Expected certificate identity must include exact repository, workflow path and ref.
- Never use production keys or publish learner images to public registries.

## 7. LEARN — Context

The request flow this lab secures:

```mermaid
sequenceDiagram
    participant CI as CI runner
    participant C as Cosign
    participant FS as Fulcio + Rekor
    participant V as Verifier
    CI->>C: sign artifact (keyless)
    C->>FS: OIDC identity → short-lived cert + transparency log
    FS-->>C: signature bundle
    V->>C: verify (identity + issuer + sha256)
    alt identity matches policy
        C-->>V: verified — trusted artifact
    else mismatch
        C-->>V: reject
    end
```
A digest identifies bytes. A signature binds a signer/key to bytes under a trust model. Verification must constrain signer identity and issuer; cryptographic validity under an unconstrained identity is insufficient. A validly signed artifact may still contain vulnerabilities.

> **Deck variant (lab 04.3):** the deck pushes the image to a local registry (`localhost:5000/d2-app@sha256:...`) and signs the **digest reference** with a cosign keypair. That is exactly this lab's local-keypair path — the registry reference is interchangeable with the exported tarball provided the same sha256 digest is signed and verified.

## 8. BUILD — Step-by-Step Tasks

### Task 1 — Initialize `practice/signing-policy.json` with exact identity constraints

- **Working directory:** repository root
- **Target file:** `labs/L04-02-cosign-signing/practice/signing-policy.json` (create)

1. Create your practice branch and compute the artifact SHA-256:

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: stray tracked edits"   # parks accidental edits so checkout cannot abort (no-op if clean)
   git checkout main && git pull   # sync the latest course content
   git switch -c practice/L04-02 2>/dev/null || git switch practice/L04-02   # create or reuse your branch
   git merge main --no-edit   # carry the latest fixes onto it
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice"
   sha256sum reports/securebank-image.tar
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


2. Create `practice/signing-policy.json` pinning `artifact_sha256`, exact `certificate_identity` (no `*` wildcards), and `certificate_oidc_issuer` (`https://token.actions.githubusercontent.com`):

   ```json
   {
     "artifact_sha256": "<64-hex-sha256>",
     "certificate_identity": "https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main",
     "certificate_oidc_issuer": "https://token.actions.githubusercontent.com"
   }
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json"   # VS Code: paste → Ctrl+S (or: nano "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json")
   ```

   <details>
   <summary>⚡ **Shortcut** — write the file without an editor (digest computed for you)</summary>

   ```bash
   DIGEST="$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
   cat > "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json" <<EOF
   {
     "artifact_sha256": "$DIGEST",
     "certificate_identity": "https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main",
     "certificate_oidc_issuer": "https://token.actions.githubusercontent.com"
   }
   EOF
   ```

   </details>

### Task 2 — Sign and verify the exported archive (keyless CI or local disposable keypair)

- **Target file:** `labs/L04-02-cosign-signing/practice/verification-evidence.txt` (create)

```bash
cosign sign-blob --yes --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" reports/securebank-image.tar
EXPECTED_IDENTITY="https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main"
cosign verify-blob reports/securebank-image.tar \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  --certificate-identity "$EXPECTED_IDENTITY" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  2>&1 | tee "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/verification-evidence.txt"
```

> `Verified OK` is written to **stderr**, so the `2>&1` before `tee` is required — without it the evidence file is empty and the grader fails.

**Local disposable-key alternative** (no GitHub OIDC available, e.g. a lab VM). This demonstrates the mechanics only — it does not establish enterprise identity trust:

```bash
cd "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice"
COSIGN_PASSWORD=<throwaway-password> cosign generate-key-pair        # writes cosign.key + cosign.pub
COSIGN_PASSWORD=<throwaway-password> cosign sign-blob --yes --key cosign.key \
  --bundle securebank-image.sigstore.json ../../../reports/securebank-image.tar
cosign verify-blob --key cosign.pub --bundle securebank-image.sigstore.json \
  ../../../reports/securebank-image.tar 2>&1 | tee verification-evidence.txt
```

The signed subject is an exported archive, not an OCI registry manifest digest.

## 9. VALIDATE — Automated Self-Check

**Knowledge check** — answer before grading:
1. A signature verifies `Verified OK` — what does that prove, and what does it *not* prove about the artifact's safety?
2. Why must `certificate_identity` be exact (no `*`) rather than a broad wildcard?

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/validation-evidence.txt"
```

Expected output:

```text
[PASS] Task 1 — signing-policy.json pins exact 64-hex SHA-256
[PASS] Task 1 — signing-policy.json constrains exact OIDC identity & issuer (no wildcards)
[PASS] Task 2 — verification-evidence.txt records 'Verified OK' without private key material
LAB SCORE: 3/3 PASS
```

Record artifact SHA-256, Cosign version/checksum, expected identity, OIDC issuer, verification result and bundle hash. Verify the exact original payload succeeds and that a different identity or modified payload fails.

## 10. BREAK — Controlled Failure

**Break A — tampered payload.**

**Step 1 — Copy the archive and append a marker:**

```bash
cp "$(git rev-parse --show-toplevel)/reports/securebank-image.tar /tmp/tampered.tar
echo "TAMPERED" >> /tmp/tampered.tar
```

**Step 2 — Verify the tampered copy against the original bundle:**

```bash
cosign verify-blob --key "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/cosign.pub" \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  /tmp/tampered.tar; echo "exit=$?"
```

Expected: `failed to verify signature: invalid signature` — the digest no longer matches the signed bytes.

**Break B — wrong identity.** Re-run `verify-blob` with `--certificate-identity` set to a different repo/workflow — it must fail with an identity mismatch even though the signature is cryptographically valid.

## 11. FIX — Diagnosis and Remediation

**Step 1 — Restore the exact artifact from the trusted build** — its digest must equal `signing-policy.json` `artifact_sha256`:

```bash
sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar
```

**Step 2 — Re-run identity-constrained verification on the untampered artifact** (regenerate the bundle only through the authorized signing workflow if the artifact bytes ever change):

```bash
cosign verify-blob --key "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/cosign.pub" \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  "$(git rev-parse --show-toplevel)/reports/securebank-image.tar
```

Expected: `Verified OK`.

**Step 3 — Clean up the tampered copy:**

```bash
rm -f /tmp/tampered.tar
```

Never reuse an untrusted or stale bundle — if the artifact bytes change, the bundle is invalid.

## 12. EXPLAIN — Engineering Reasoning
Explain what the signature proves, what it does not prove, why issuer and identity constraints matter, and why keyless transparency metadata is public and append-only.

## 13. CHALLENGE — Independent Engineering
Design a verification policy for a second workflow identity. Demonstrate acceptance for the exact allowed identity and rejection for a different repository, workflow, ref and issuer.

## 14. SOLUTION — Reference Implementation
The Academy workflow uses checksum-pinned Cosign 3.1.6, exact certificate identity and GitHub OIDC issuer. An offline instructor alternative may use a disposable key pair, but that demonstrates mechanics only and does not establish enterprise identity trust.

## 15. CLEANUP
Delete disposable private keys, password material, local registry data, tampered copies and temporary artifacts. Retain only sanitized public verification evidence. Remember that Rekor entries cannot be removed.

## 16. Evidence Checklist
- [ ] Artifact digest and exact subject type recorded.
- [ ] Cosign version and binary checksum recorded.
- [ ] Signer identity and OIDC issuer constrained exactly.
- [ ] Valid signature accepted; tamper and identity mismatch rejected.
- [ ] Transparency/privacy implications explained.
- [ ] No secrets or confidential metadata published.
- [ ] Temporary keys/artifacts cleaned up and evidence hashed.

## 17. Troubleshooting
| Symptom | Evidence | Likely cause | Fix / prevention |
|---|---|---|---|
| OIDC token unavailable | Workflow permissions/log | Missing id-token permission or unsupported event | Use trusted workflow context and minimal required permission |
| Identity mismatch | Certificate identity output | Wrong repository/workflow/ref expectation | Match exact certificate identity; do not use wildcard |
| Bundle missing | Cosign output | Sign step failed or path differs | Verify output path and signing job result |
| Tamper unexpectedly passes | Artifact/bundle hashes | Wrong file verified | Compare exact path and SHA-256; test the mutated copy |

## 18. Real VM Validation
**Current gate: NOT RUN on clean Ubuntu 24.04 VM and Windows 11 + WSL2 + Docker Desktop snapshot.** Validate local disposable-key mechanics on both snapshots where supported; run keyless signing only in the authorized GitHub OIDC workflow. Record exact artifact, Cosign version, identity/issuer, tamper rejection, cleanup and hashes. Do not claim Windows keyless CI behavior from Linux CI.

### Recorded run — 2026-12-07 (lab VM profile)

**WS-LINUX-2604 (OVH `devsecops` VM, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB): PASS — grader 3/3 PASS on commit `9320386`.** Full learner path executed: install/config, build, run, test, grader, and controlled-failure recovery where defined. Command/output evidence: `~/evidence/L04-02/run-log.txt` on the lab host. Note: this is a persistent lab VM, not a restored clean snapshot — it satisfies the Linux-profile mechanics rehearsal but not the strict clean-snapshot gate.

**WS-WIN11-WSL2: NOT RUN.** Lab remains BUILDING until the Windows 11 + WSL2 + Docker Desktop profile is executed.

## Definition of Done
The exact artifact verifies under an explicit identity policy, tampering and identity mismatch are rejected, transparency risks are understood and cleanup is complete.
