# broken/

Controlled-failure variant for §10 BREAK: copy `starter/Jenkinsfile` over your
hardened `practice/Jenkinsfile` (after backing it up) — it reintroduces the
hardcoded secret, the `:latest` tag and the missing scan/gate stages, so the
grader fails Tasks 2–4 until you restore your file in §11 FIX.

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-05-jenkins-devsecops-pipeline/practice/Jenkinsfile" \
   "$(git rev-parse --show-toplevel)/labs/L05-05-jenkins-devsecops-pipeline/practice/Jenkinsfile.bak"
cp "$(git rev-parse --show-toplevel)/labs/L05-05-jenkins-devsecops-pipeline/starter/Jenkinsfile" \
   "$(git rev-parse --show-toplevel)/labs/L05-05-jenkins-devsecops-pipeline/practice/Jenkinsfile"
```
