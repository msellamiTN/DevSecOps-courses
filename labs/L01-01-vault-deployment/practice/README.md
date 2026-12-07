# L01-01 Practice Workspace

Save your sanitized deployment evidence here:
1. `compose-check.txt` — output of `docker compose config` confirming `127.0.0.1:8200` binding.
2. `vault-status.txt` — output of `docker compose exec -T vault vault status` and `git check-ignore -v .env`.

Verify with:

```bash
python3 labs/L01-01-vault-deployment/validation/verify.py --target practice
```
