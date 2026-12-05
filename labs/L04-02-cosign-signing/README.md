# L04-02 — Cosign Artifact Signing and Verification

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Sign and verify an immutable container artifact with Cosign, then demonstrate that verification is not a vulnerability verdict.

## Safety

Use a disposable local image and a temporary training key only. Never use production keys, production identities or public registries. Keep private key material outside the repository and remove it during cleanup.

## Step 1 — Prepare a local key pair

Install a pinned Cosign release using the official Sigstore installation instructions. Record the exact version and verify the release checksum/signature before use.

~~~bash
cosign version
cosign generate-key-pair
~~~

The command creates a private key and public key. Store the private key in a temporary directory with restrictive permissions; never commit it.

## Step 2 — Record the artifact digest

~~~bash
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
~~~

For registry-backed exercises, resolve and use the immutable registry digest rather than a mutable tag. The image and signature must refer to the same subject.

## Step 3 — Sign and verify

~~~bash
cosign sign --key cosign.key securebank-api:hardened-ci
cosign verify --key cosign.pub securebank-api:hardened-ci
~~~

Depending on the installed Cosign version and registry transport, local daemon images may require an OCI-layout or disposable local registry workflow. Follow the version-pinned instructor path; do not silently switch to a public registry.

## Step 4 — Tamper and negative verification

- Create a modified image with a different digest.
- Verify it against the original signature; verification must fail.
- Verify the original image using an unrelated public key; verification must fail.
- Record the exact digest, signer key fingerprint, Cosign version and verification output.

## Keyless extension

For GitHub-hosted workflows, keyless signing uses OIDC identity and short-lived certificates. Verification must constrain both certificate identity and OIDC issuer to the exact repository/workflow identity expected by release policy. A generic “signature valid” check without identity constraints is insufficient.

## Challenge

Explain what the signature proves and what it does not prove. Demonstrate that a correctly signed image can still contain a known vulnerability.

## Cleanup

Delete the temporary private key, password material, local registry data and disposable images. Retain only sanitized public verification evidence.
