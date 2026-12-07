# Module 01 — Shared Vault Lab Environment

> 🌐 Language: **English** · [Lire la version française](README-fr.md)

This directory contains the shared local environment used by L01-01, L01-02 and L01-03.

## Environment contract

- Vault Community image: `hashicorp/vault:2.2.2@sha256:dfa48c2fa2b0099ccb47681ec5c4804bf5aec9d6879ecfee07ad4b92a5427ad6`.
- Vault runs in development mode with in-memory storage and auto-unseal.
- API is published only on host loopback: `127.0.0.1:8200`.
- A random development root token is generated locally into ignored `.env` with mode 0600.
- AppRole credentials are generated locally under ignored `.app-credentials/`.
- The application container receives only the AppRole credentials, mounted read-only.
- All data and credentials are synthetic and disposable.

**This is a learning sandbox, not a production Vault configuration.** Development mode is intentionally insecure and ephemeral. Do not expose port 8200, use real secrets, or reuse the generated root token.

## Start

From this directory:

```bash
bash ./scripts/start.sh
```

## Configure the training policy and AppRole

```bash
bash ./scripts/configure-approle.sh
bash ./scripts/validate-approle.sh
```

## Run the sample application

```bash
docker compose --profile application run --rm app
```

The application authenticates with AppRole, retrieves the permitted KV v2 record and prints the username while redacting the password.

## Stop and clean

```bash
bash ./scripts/cleanup.sh
```

Cleanup revokes the locally generated AppRole SecretID when possible, removes containers and local credentials, and deletes the ephemeral environment.

## Directory map

- `compose.yaml` — Vault and sample application services.
- `policies/app-read.hcl` — least-privilege application policy.
- `scripts/` — bootstrap, configure, validate and cleanup automation.
- `app/` — minimal standard-library Python sample.
- `.env.example` — variable documentation only; never put credentials here.

## Compatibility

The image tag is pinned to 2.2.2 for this course baseline. CI checks shell syntax and deterministic local logic, but Docker image execution must still be validated on the declared learner workstation before the lab is promoted to VALIDATED or READY.
