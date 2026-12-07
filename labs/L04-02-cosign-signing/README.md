# L04-02 — Cosign Artifact Signing and Verification

> **Status:** BUILDING (CI passed; clean Ubuntu 24.04 and Windows 11 + WSL2 + Docker Desktop VM validation not run) · Practitioner · 90 minutes

## 1. Business Scenario
SecureBank must prove that the exact release artifact has a signature from an identity trusted by the release policy, while recognizing that a signature does not prove the artifact is harmless.

## 2. Mission
Sign the exact exported training artifact, verify payload integrity and signer identity, reject tampering and explain transparency-log privacy.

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

## 6. Starter Environment
- Exported artifact: `reports/securebank-image.tar`.
- Bundle output: `reports/securebank-image.sigstore.json`.
- Expected certificate identity must include exact repository, workflow path and ref.
- Never use production keys or publish learner images to public registries.

## 7. LEARN — Context
A digest identifies bytes. A signature binds a signer/key to bytes under a trust model. Verification must constrain signer identity and issuer; cryptographic validity under an unconstrained identity is insufficient. A validly signed artifact may still contain vulnerabilities.

## 8. BUILD — Implementation
Keyless CI example:
```bash
cosign sign-blob --yes --bundle reports/securebank-image.sigstore.json reports/securebank-image.tar
EXPECTED_IDENTITY="https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@REF"
cosign verify-blob reports/securebank-image.tar --bundle reports/securebank-image.sigstore.json --certificate-identity "$EXPECTED_IDENTITY" --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```
The signed subject is an exported archive, not an OCI registry manifest digest. Do not describe this exercise as registry image signing.

## 9. VALIDATE — Evidence
Record artifact SHA-256, Cosign version/checksum, expected identity, OIDC issuer, verification result and bundle hash. Verify the exact original payload succeeds. Verify a different identity and modified payload fail.

## 10. BREAK — Controlled Failure
Copy the archive, append a harmless tamper marker and verify against the original bundle. The verification must fail. Separately change the expected identity to a non-matching identity; verification must fail.

## 11. FIX — Diagnosis and Remediation
Restore the exact artifact from the trusted build, regenerate the signature bundle only through the authorized signing workflow, and rerun identity-constrained verification. Never reuse an untrusted or stale bundle.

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

## Definition of Done
The exact artifact verifies under an explicit identity policy, tampering and identity mismatch are rejected, transparency risks are understood and cleanup is complete.
