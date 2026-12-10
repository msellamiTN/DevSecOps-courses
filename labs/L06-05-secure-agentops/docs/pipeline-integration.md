# Integration with L05-05 Jenkins DevSecOps Pipeline

## Integration principle

L06-05 should be a new lab and a new pipeline contract. Do not copy the entire previous Jenkins Compose stack or inherit its unresolved runtime assumptions. Reuse validated scanner images and credentials only after checking their versions, credential types and permissions.

The sample `ci/Jenkinsfile.agentops` is a stage-level reference. It assumes a Jenkins agent with Docker CLI access and a controlled Docker daemon. Do not mount the host Docker socket inside individual scanner containers. Gitleaks, Semgrep and Trivy receive only read-only source or artifact mounts; they do not need the daemon socket.

## Pipeline stages

1. Checkout and evidence workspace creation.
2. Gitleaks working-tree and Git-history scans.
3. Semgrep SAST.
4. Unit and deterministic adversarial tests.
5. Container build and image identity capture.
6. Trivy scan against the exported image archive.
7. CycloneDX SBOM generation from the same archive.
8. Evidence manifest and checksum validation.
9. Optional Cosign signature over the evidence manifest.

## Important artifact-identity rule

The image is built once, exported once and scanned using that exact image archive. The `image-id.txt` and `image-tar.sha256` files bind the evidence to the tested build. Do not rebuild the image in a downstream job and assume it is byte-identical.

## Blob signature versus OCI image signature

The optional Cosign stage signs `SHA256SUMS`, a manifest of evidence files. This proves the integrity and signer identity of that manifest. It does **not** create a native signature for an OCI image digest.

For production-grade OCI signing, add a registry stage:

- push the image once using an immutable tag;
- resolve and record the registry digest (`repository@sha256:...`);
- sign that digest with Cosign (keyless OIDC where supported or a managed key);
- create SBOM/provenance attestations against that same digest;
- verify signature and attestations before deployment/promotion;
- deploy the exact verified digest, never rebuild after approval.

## Jenkins prerequisites

- A dedicated, disposable or isolated build agent with Docker access.
- Gitleaks, Semgrep and Trivy scanner image versions pinned and reviewed.
- Python 3.12 and permission to create a virtual environment.
- Optional Jenkins credential `cosign-key-file` of type **Secret file** and matching `cosign.pub` public key in a protected workspace or managed configuration.
- Artifact retention and access controls suitable for security evidence.

Never run untrusted pull-request code on a privileged Jenkins agent with broad Docker socket access. Prefer ephemeral agents and separate trust domains for forked/untrusted changes.
