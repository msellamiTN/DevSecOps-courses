# L04-02 — Cosign Artifact Signing and Verification

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Export the hardened SecureBank container as a training payload, sign and verify its exact bytes with Cosign, and prove that a valid signature is not a vulnerability verdict.

## Safety

Use only disposable training artifacts. The CI exercise uses short-lived keyless Sigstore identity from GitHub Actions. Never use production signing keys or credentials. Do not publish learner images to public registries.

## CI reference profile — keyless signing

The Academy workflow pins Cosign **3.1.6** and verifies the binary SHA-256 before use. The job receives only the permissions required for OIDC signing and artifact attestations.

~~~bash
cosign sign-blob --yes \
  --bundle reports/securebank-image.sigstore.json \
  reports/securebank-image.tar

EXPECTED_IDENTITY="https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@REF"
cosign verify-blob reports/securebank-image.tar \
  --bundle reports/securebank-image.sigstore.json \
  --certificate-identity "$EXPECTED_IDENTITY" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
~~~

The expected certificate identity must name the exact repository, workflow path and ref. Do not use a wildcard identity or issuer. The Sigstore bundle contains the signature and verification material; verification checks the payload, certificate identity, issuer and transparency evidence.

## Step 1 — Inspect the signed payload

~~~bash
sha256sum reports/securebank-image.tar
cosign version
~~~

The signed object is the exported image archive. Its SHA-256 is distinct from an OCI registry manifest digest. This exercise demonstrates blob signing; it does not claim that a registry-hosted OCI image has been signed.

## Step 2 — Tamper and negative verification

~~~bash
cp reports/securebank-image.tar /tmp/securebank-image-tampered.tar
printf 'tamper' >> /tmp/securebank-image-tampered.tar

cosign verify-blob /tmp/securebank-image-tampered.tar \
  --bundle reports/securebank-image.sigstore.json \
  --certificate-identity "$EXPECTED_IDENTITY" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
~~~

The final command must fail. Also repeat verification with a different certificate identity; that must fail too.

## Step 3 — Local key-pair alternative

For an offline instructor-led demonstration, install a pinned Cosign release and use a disposable key pair:

~~~bash
cosign generate-key-pair
cosign sign-blob --key cosign.key --bundle securebank-image.bundle.json securebank-image.tar
cosign verify-blob --key cosign.pub --bundle securebank-image.bundle.json securebank-image.tar
~~~

Store the private key outside the repository with restrictive permissions and delete it during cleanup. A local key proves the signing mechanics only; it does not establish enterprise trust or a trusted builder identity.

## Transparency and privacy

Keyless Sigstore signing publishes certificate/signature verification material to a public, append-only transparency log (Rekor). Entries are designed to be immutable and cannot be removed on request. Before signing, inspect the artifact, annotations and metadata for secrets, personal data, internal hostnames or confidential project details. Use synthetic training artifacts only. Do not treat the transparency log as a private evidence store.

## Challenge

Explain what the signature proves and what it does not prove. Demonstrate that a correctly signed image archive can still contain a known vulnerability.

## Cleanup

Delete temporary private keys, password material, local registry data, disposable images and tampered copies. Retain only sanitized public verification evidence.
