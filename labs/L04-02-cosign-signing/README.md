# L04-02 — Cosign Artifact Signing and Verification

**Status: BUILDING** · Suggested duration: 90 minutes.

## Objective

Export a deterministic training artifact from the hardened image, sign and verify its exact bytes with Cosign, then demonstrate that verification is not a vulnerability verdict.

## Safety

Use a disposable local image and a temporary training key only. Never use production keys, production identities or public registries. Keep private key material outside the repository and remove it during cleanup.

## Step 1 — Prepare a local key pair

Install a pinned Cosign release using the official Sigstore installation instructions. Record the exact version and verify the release checksum/signature before use.

~~~bash
cosign version
cosign generate-key-pair
~~~

The command creates a private key and public key. Store the private key in a temporary directory with restrictive permissions; never commit it.

## Step 2 — Export the artifact bytes

~~~bash
docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
docker save securebank-api:hardened-ci -o securebank-image.tar
sha256sum securebank-image.tar
~~~

Record the image ID and archive SHA-256 separately. The archive is the exact payload signed in this local-key exercise; it is not an OCI registry image signature.

## Step 3 — Sign and verify the exact payload

~~~bash
cosign sign-blob --key cosign.key --bundle securebank-image.bundle.json securebank-image.tar
cosign verify-blob --key cosign.pub --bundle securebank-image.bundle.json securebank-image.tar
~~~

The bundle and payload must be retained together. For a production-style OCI image signature, use a private TLS-enabled training registry or a controlled keyless CI exercise; pin the registry image digest and verify the exact subject digest. Never route learner artifacts to a public registry.

## Step 4 — Tamper and negative verification

- Create a modified copy of the archive with a different SHA-256.
- Verify the modified archive against the original bundle; verification must fail.
- Verify the original image using an unrelated public key; verification must fail.
- Record the exact digest, signer key fingerprint, Cosign version and verification output.

## Keyless extension

For GitHub-hosted workflows, keyless signing uses OIDC identity and short-lived certificates. Verification must constrain both certificate identity and OIDC issuer to the exact repository/workflow identity expected by release policy. A generic “signature valid” check without identity constraints is insufficient.

## Challenge

Explain what the signature proves and what it does not prove. Demonstrate that a correctly signed image can still contain a known vulnerability.

## Cleanup

Delete the temporary private key, password material, local registry data and disposable images. Retain only sanitized public verification evidence.
