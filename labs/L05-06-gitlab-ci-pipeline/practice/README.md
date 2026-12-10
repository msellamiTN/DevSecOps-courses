# practice/ — L05-06 workspace

Copy `../starter/docker-compose.yml` here first (like L05-05), then bring
the stack up and work on `.gitlab-ci.yml` inside your GitLab project
clone — NOT the starter skeleton directly:

```bash
cp ../starter/docker-compose.yml . && cp ../starter/.env.example .env 2>/dev/null || true
mkdir -p init && cp ../starter/init/gitlab-init.sh init/
docker compose up -d            # gitlab takes 3–10 min to boot
docker logs -f data2ai-gitlab-init    # wait for "[gitlab-init] done"
```

Your graded artefact: the hardened `.gitlab-ci.yml` — drop a copy here so
`python3 ../validation/verify.py --target .` can score it.

Full guide: `../README.md` · VM: the dedicated `pipeline` VM (same as
L05-05) — platform services (Vault, DTrack) are shared.
