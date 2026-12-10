# practice/

Learner workspace — everything you create or capture for this lab lives here and is git-ignored (except this placeholder).

Expected deliverables:

- `Jenkinsfile` — your hardened declarative pipeline
- `docker-compose.yml` — your Jenkins stack definition
- `evidence/` — per-stage outputs (sast.json, trivy.json, sbom.cdx.json, zap-baseline.json, image-id.txt…)
- `validation-evidence.txt` — grader output

## Where to run it

Validated end-to-end on the dedicated **`pipeline` VM** (`env/vagrant/`): a clean guest that deploys the whole chain at provision time and keeps your `devsec` workstation VM untouched. Needs ≥ 60 GB disk — run `resize-pipeline-disk.ps1` **before** `vagrant provision pipeline` (the box vhdx caps at ~20 GB).

**After any VM reboot** — Vault runs in dev mode (in-memory): re-seed secrets with `docker compose up vault-init` then `docker compose up dtrack-init` before triggering a build.
