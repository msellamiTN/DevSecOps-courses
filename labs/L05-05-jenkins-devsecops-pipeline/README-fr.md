# L05-05 — Pipeline DevSecOps Jenkins (docker compose)

**Phase 5/5** — Vous êtes l'ingénieur plateforme qui finalise le pipeline de release Data2AI. La direction a choisi Jenkins (l'auditeur exige un CI auto-hébergé, compatible air-gap). Votre mission : le déployer via docker compose et encoder chaque contrôle DevSecOps de la semaine — secrets Vault, SAST, scan d'image, SBOM, DAST, signature — comme des **portes** de pipeline, pas des réflexions après coup.
![alt text](assets/l05-05-jenkins-pipeline.gif)
- **In :** image durcie (L02-02), règles SAST (L03-01), DAST (L03-03), SBOM (L04-01), stack Vault (L01-01/L01-04)
- **Out :** un `Jenkinsfile` où chaque contrôle est une étape, l'evidence archivée par build, et la release exige une validation humaine
- Carte du scénario : `docs/scenario-based-labs.md`

## Mission

Lancer Jenkins depuis `starter/docker-compose.yml`, remplacer le `starter/Jenkinsfile` volontairement dangereux par un pipeline déclaratif durci dans `practice/Jenkinsfile`, et prouver qu'il impose : images d'outils épinglées, identité d'artefact immuable, secrets récupérés depuis Vault, portes de scan fail-closed, evidence archivée, et une porte de release humaine.

## Objectifs d'apprentissage

1. Déployer un CI auto-hébergé avec docker compose en utilisant le pattern sibling-container (docker.sock) en sûreté.
2. Transformer les étapes de pipeline en portes de sécurité qui **font échouer le build** (`--exit-code 1`, `--error`).
3. Récupérer les secrets applicatifs depuis Vault à l'exécution — Jenkins ne stocke que le secret *d'authentification*.
4. Produire et archiver des evidence hachées par étape pour l'audit.

## Architecture et frontières de confiance

```text
Conteneur Jenkins (data2ai-jenkins, 127.0.0.1:8080)
   │  monte /var/run/docker.sock  → lance des conteneurs SIBLINGS sur l'hôte
   ├─► zricethezav/gitleaks   (porte détection de secrets — en premier)
   ├─► returntocorp/semgrep   (porte SAST)
   ├─► aquasec/trivy          (scan image + SBOM)
   ├─► client hashicorp/vault (récupération secret runtime → 127.0.0.1:8200)
   ├─► zaproxy                (DAST vs cible éphémère)
   └─► cosign                 (artefact de signature)
Repo monté ro au MÊME chemin ($REPO_ROOT) pour que les chemins hôtes
se résolvent à l'identique dans Jenkins.
```

Frontières de confiance : le montage docker.sock donne à Jenkins un pouvoir **équivalent root** sur l'hôte — acceptable ici car la VM est un lab jetable ; en production, agent dédié ou dind rootless. Le token Vault est le seul secret que Jenkins détient ; les secrets applicatifs restent dans Vault.

## Prérequis

- Docker + compose (VM prête — `docker compose version`)
- **VM propre dédiée recommandée** : le lab a été validé sur la VM `pipeline` de `env/vagrant/` (`vagrant up pipeline --no-provision` → `.\resize-pipeline-disk.ps1` → `vagrant provision pipeline`) — elle déploie toute la chaîne à zéro sans toucher votre VM `devsec`
- **≥ 60 Go de disque** pour le run bout-en-bout (images outils + Dependency-Track + son miroir NVD + le tar d'image) ; le vhdx `boxen/ubuntu-24.04` plafonne à ~20 Go — le resize n'est pas optionnel
- Vault embarqué fourni par le compose (`data2ai-vault`, dev-mode) — la stack L01-01 reste une alternative, voir Dépannage
- Images tirées une fois : `docker pull zricethezav/gitleaks:v8.24.2 returntocorp/semgrep:1.118.0 aquasec/trivy:0.76.0 hashicorp/vault:1.20 ghcr.io/zaproxy/zaproxy:stable`

## Environnement de départ

`starter/` fournit `docker-compose.yml`, `Dockerfile.jenkins` (Jenkins LTS jdk21 + docker-cli), `plugins.txt` (plugins déclaratifs au build), `init.groovy.d/` (Jenkins-as-Code au boot : `01-security` realm d'auth, `02-credentials` semés depuis env, `03-seed-job` job créé depuis `practice/Jenkinsfile`) et un `Jenkinsfile` volontairement **dangereux** (token en clair, `:latest`, aucune porte). `solution/Jenkinsfile` est la référence — ne la lisez qu'en cas de blocage dans BUILD.

## Run de zéro sur VM propre

Le chemin validé bout-en-bout : un invité Hyper-V dédié qui déploie **toute la chaîne au provisionnement** et laisse votre VM `devsec` intacte — c'est exactement la topologie utilisée pour prouver le run complet, aucun état préexistant. Requiert Windows Pro/Enterprise (Hyper-V), Vagrant, et un PowerShell **administrateur** dans `env\vagrant`.

```powershell
# 🪟 1. Créer + booter la VM (le vhdx box fait encore ~20 Go ici)
vagrant up pipeline --no-provision

# 🪟 2. Agrandir le disque virtuel à 60 Go — OBLIGATOIRE avant tout pull.
#       L'oublier est la cause n°1 des "no space left on device" en cours de scan.
.\resize-pipeline-disk.ps1

# 🪟 3. Provisioning complet (~20-40 min) : Docker + clone du repo +
#       bootstrap-env.sh (secrets + keypair cosign) + compose up --build +
#       vault-init + dtrack-init (mdp admin, clé API, credential Jenkins)
vagrant provision pipeline
```

```bash
# 🐧 4. Dans la VM — la stack est déjà up et initialisée
vagrant ssh pipeline
docker ps   # jenkins / vault / dtrack-apiserver / dtrack-db healthy + portainer
docker logs data2ai-dtrack-init | tail -3   # attendu : "dtrack-init done …"

# 🐧 5. Déclencher le build — jenkins-cli n'exige pas de crumb CSRF
docker exec data2ai-jenkins sh -c 'cd /tmp && \
  curl -sO http://127.0.0.1:8080/jnlpJars/jenkins-cli.jar && \
  java -jar jenkins-cli.jar -s http://127.0.0.1:8080 \
    -auth admin:admin build securebank-release'

# 🐧 6. Suivre le run en direct (~8-15 min) : gitleaks → semgrep → build →
#       porte trivy → SBOM → secret Vault → baseline ZAP → cosign+Rekor →
#       upload Dependency-Track (ou Console Output dans l'UI)
docker exec data2ai-jenkins sh -c \
  'tail -f /var/jenkins_home/jobs/securebank-release/builds/lastBuild/log'
```

La chaîne **se met ensuite en pause sur la porte humaine** (« All gates green. Promote this digest? »). Approuvez dans l'UI `http://<vm-ip>:8080` (admin/admin — `hostname -I` dans la VM affiche l'adresse) ou en headless :

```bash
# 🐧 7. Approuver la porte humaine depuis le shell (ou clic "Promote" dans l'UI)
docker exec -i data2ai-jenkins sh -c 'cd /tmp && \
  java -jar jenkins-cli.jar -s http://127.0.0.1:8080 -auth admin:admin groovy =' <<'EOF'
def b = Jenkins.instance.getItemByFullName('securebank-release').getLastBuild()
b.getAction(org.jenkinsci.plugins.workflow.support.steps.input.InputAction)
 .getExecutions().each { it.doProceed('Promote') }
EOF

# 🐧 8. Vérifier le bundle evidence scellé — attendu : Finished: SUCCESS d'abord
docker exec data2ai-jenkins sh -c \
  'tail -3 /var/jenkins_home/jobs/securebank-release/builds/lastBuild/log'
cat ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence/dtrack-upload.json
# → {"token":"…","projectUuid":"…"}
cd ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence \
  && sha256sum -c evidence.sha256
```

Le même run piloté depuis l'UI — **Build Now** → les stages passent au vert dans
*Pipeline Steps* → **Paused for Input** dans le menu → **Promote** :

![Pipeline Steps — stages verts, run en pause en attente d'input](assets/l05-05-pipeline-steps-input.png)
![Porte release — prompt d'approbation humaine](assets/l05-05-release-gate-input.png)
![Console — Finished: SUCCESS](assets/l05-05-build-success-console.png)
![Historique du job — build vert](assets/l05-05-job-green.png)

**Après un reboot de la VM** — Vault tourne en dev : ses secrets vivent en mémoire et sont perdus. Re-seed avant tout nouveau build :

```bash
cd ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice
docker compose up vault-init     # re-seed secret/deploy/securebank
docker compose up dtrack-init    # re-seed secret/dtrack + credential Jenkins
```

**Repartir de zéro** — `vagrant destroy pipeline -f` puis reprendre à l'étape 1. Le provisioning est entièrement idempotent ; seul le portfolio Dependency-Track n'est pas régénérable (wipe `practice_dtrack-data` + `practice_dtrack-pg` **ensemble** pour le réinitialiser — règle du couple KEK, voir Dépannage).

## LEARN

- **Conteneurs siblings :** `-v /var/run/docker.sock` permet à Jenkins de lancer `docker run` sur l'hôte — les volumes doivent utiliser des **chemins hôtes**, d'où le montage même-chemin `${REPO_ROOT}:${REPO_ROOT}:ro`.
- **Porte ≠ vérification :** un scan qui ne fait que *rapporter* est du papier peint d'audit ; `--exit-code 1` en fait un contrôle.
- **Indirection Vault :** `vault-token` dans les credentials Jenkins, `secret/deploy/securebank` lu à l'exécution — un seul secret, renouvelable, zéro secret applicatif dans Jenkins.
- **Release immuable :** tag par `BUILD_NUMBER`, `image-id` + `sha256` enregistrés, jamais `:latest`.

## BUILD

**Étape 0 — travaillez DANS une VM du cours**, pas sur l'hôte Windows :

| Option | VM | Commandes (PowerShell admin dans `env\vagrant`) |
|---|---|---|
| A — poste partagé | `devsec` (provisionnée au `vagrant up`) | `vagrant ssh devsec` |
| B — VM dédiée propre (chemin validé) | `pipeline` | `vagrant up pipeline --no-provision` → `.\resize-pipeline-disk.ps1` → `vagrant provision pipeline`, puis `vagrant ssh pipeline` |

Le plus confortable : **VS Code → Remote-SSH** sur la VM — arborescence, terminal et forwarding de ports dans une seule fenêtre. Le repo vit dans `~/DevSecOps-courses`. Sur la VM `pipeline`, le provisionnement a déjà déployé toute la stack avec le Jenkinsfile **solution** synchronisé dans le job — `docker ps` la montre healthy ; refaire la Tâche 1 recopie le starter (c'est voulu : la Tâche 3 le reconstruit).

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"
git checkout main && git pull
git switch -c practice/L05-05 2>/dev/null || git switch practice/L05-05
cd labs/L05-05-jenkins-devsecops-pipeline
```

### Tâche 1 — Démarrer la stack Jenkins (bootstrap complet)

```bash
cp -r starter/. practice/          # compose + Dockerfile + plugins + init.groovy.d + Jenkinsfile
bash scripts/bootstrap-env.sh      # → practice/.env (mode 600) ; --force écrase
mkdir -p practice/evidence         # sous-mount rw dans le mount repo :ro
docker compose -f practice/docker-compose.yml up -d --build
docker compose -f practice/docker-compose.yml ps        # attendre (healthy)
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
# jenkins (healthy) 0.0.0.0:8080 · vault :8200 · dtrack :8081/:8082 · portainer 0.0.0.0:9000/:9443
```

`.env` ne porte que la **racine de confiance** (`REPO_ROOT`, `VAULT_TOKEN` — réutilisé de L01-01 si présent — `DTRACK_DB_PASSWORD`) ; `deploy_token` est **généré dans Vault** par `vault-init`, le mdp admin + la clé API DTrack par `dtrack-init` — rien d'autre de secret hors de Vault.

Le build installe les plugins déclarés (`plugins.txt`) et le premier boot exécute `init.groovy.d/` qui configure : le realm de sécurité (`admin`/`admin`), le credential `vault-token` depuis `VAULT_TOKEN`, `cosign-key` si `COSIGN_KEY_PATH` pointe sur un fichier lisible, et le job `securebank-release` amorcé depuis `practice/Jenkinsfile`. Jenkins-as-Code : zéro clic manuel.

Ouvrez `http://127.0.0.1:8080` dans la VM, ou `http://<vm-ip>:8080` depuis le navigateur hôte (`hostname -I` affiche l'IP ; sur `pipeline` Jenkins écoute toutes interfaces — le NAT du Default Switch le limite à l'hôte) — connectez-vous **`admin` / `admin`**. L'image est `jenkins/jenkins:lts-jdk21` — le tag `lts-jdk17` est figé sur un Java EOL. En cas de seed manquant : `docker logs data2ai-jenkins | grep "init.groovy"`.

Vérifier : `curl -fsS http://127.0.0.1:8080/login | head -3` renvoie du HTML.

### Tâche 2 — Secrets semés par Vault + credentials Jenkins

`vault-init` a déjà tourné au `up -d` : il **génère `deploy_token` dans Vault** et écrit `secret/deploy/securebank` — la valeur n'existe jamais hors de Vault. Relecture (le root token dev vit dans l'env du conteneur ; le CLI exige `VAULT_ADDR=http` — il essaie https par défaut) :

```bash
T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/deploy/securebank
```

`dtrack-init` (one-shot, idempotent) a fait le reste : mot de passe admin forcé, clé API Automation créée, **les deux rangés** dans `secret/dtrack`, clé injectée dans Jenkins via REST comme `dtrack-api-key` :

```bash
docker logs data2ai-dtrack-init          # attendu : "done — UI login admin/<…>"
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/dtrack    # admin_password + api_key
```

**Interface web Vault** (le serveur dev la sert par défaut) : `http://127.0.0.1:8200/ui` — connexion avec le root token (`printenv` ci-dessus). Depuis un navigateur Windows, tunnel d'abord : `vagrant ssh -- -L 8200:127.0.0.1:8200 -N` (laisser tourner). Dans l'UI : **Secrets Engines → `secret/` → `deploy/securebank` et `dtrack`**.

Credentials semés automatiquement (`vault-token` depuis `.env`, `dtrack-api-key` via REST, `cosign-key` si `COSIGN_KEY_PATH` était posé) — vérifiez sous **Manage Jenkins → Credentials → System → Global** :

| ID | Type | Semé depuis | Valeur |
|---|---|---|---|
| `vault-token` | Secret text | `VAULT_TOKEN` du `.env` | le token dev Vault |
| `dtrack-api-key` | Secret text | `dtrack-init` via REST | la clé Automation `odt_…` |
| `cosign-key` | Secret file | `COSIGN_KEY_PATH` env | votre `cosign.key` de L04-02 |

Manquant ? Regardez d'abord `docker logs data2ai-dtrack-init` (re-jouable sans risque) — ou créez-le via **Add Credentials**, ou corrigez la valeur puis `docker compose -f practice/docker-compose.yml restart` (init.groovy.d est idempotent et comble les manques).

### Tâche 3 — Durcir le job pipeline pré-amorcé

Deux jobs sont semés automatiquement — choisissez votre modèle de consommation :

| Job | Source du script | Déclencheur |
|---|---|---|
| `securebank-release` | Inline, synchronisé depuis `practice/Jenkinsfile` au boot | Manuel (**Build Now**) — boucle d'itération la plus rapide |
| `securebank-release-scm` | **Pipeline script from SCM** sur `file://$REPO_ROOT`, chemin `practice/Jenkinsfile` | **`pollSCM` toutes les 2 min — un commit déclenche le build** |

**Flux piloté par le commit (le vrai pattern CI)** — le pipeline tourne parce que vous avez *commité*, pas parce que vous avez cliqué :

```bash
# sur votre branche practice/L05-05, après durcissement du fichier :
git add -f practice/Jenkinsfile        # -f : practice/ est ignoré pour les artefacts, pas pour ce contrat
git commit -m "harden pipeline stages"
# ≤2 min après : securebank-release-scm build automatiquement — surveillez le Console Output
```

Boucle inline plus rapide : éditez `practice/Jenkinsfile` → `docker compose -f practice/docker-compose.yml restart` → le job se resynchronise → **Build Now**. (En production, l'équivalent = webhooks/jobs multibranch par PR — `pollSCM` est la version lab sans webhook ; voir EXPLAIN.)

#### Éditer le job — pas à pas

1. **Ouvrez le script** — `practice/Jenkinsfile` : `nano`/`vim` en SSH, ou l'explorateur VS Code Remote-SSH (recommandé).
2. **Repérez chaque faille semée** dans le script starter et appliquez le motif durci (`solution/Jenkinsfile` = référence, seulement si bloqué) :

   | Faille du starter | Motif durci |
   |---|---|
   | `DEPLOY_TOKEN = 'd2ai-plaintext-token-1234'` | `credentials('vault-token')` scopé au stage Secrets + `vault kv get` à l'exécution |
   | `IMAGE = 'securebank-api:latest'` | `TAG = "b${BUILD_NUMBER}"` immuable + image-id/digest enregistrés |
   | un seul stage `Build` qui écho un secret dans `build-log.txt` | la chaîne ci-dessous — jamais de secret affiché/archivé |
   | outils `docker run …:latest` non épinglés | tags d'images épinglés (digests préférés) |

3. **Synchronisez le job** : inline → `docker compose -f practice/docker-compose.yml restart`, puis *securebank-release → Configurer* affiche VOTRE script (`gitleaks`, `input`, `withCredentials`…) ; SCM → `git add -f practice/Jenkinsfile && git commit`, `pollSCM` déclenche.
4. **Exécutez** : **Build Now** → stages au vert sous *Pipeline Steps* / *Console Output* → approuvez la porte (Tâche 4).

Le starter montre la forme dangereuse — construisez VOTRE `practice/Jenkinsfile` durci selon les patterns ci-dessous, puis validez avec `python3 validation/verify.py --target practice`.

Votre pipeline doit contenir, par étape :

- `Secrets scan` — conteneur gitleaks **en premier** (`gitleaks dir --exit-code 1`, JSON → `evidence/gitleaks.json`) : un secret commité arrête le pipeline avant tout build ou usage de credential
- `SAST` — conteneur semgrep, `--error`, JSON → `evidence/sast.json`
- `Build` — build épinglé par digest, `image-id.txt` capturé
- `Scan` — trivy `--exit-code 1 --severity HIGH,CRITICAL`
- `SBOM` — trivy `--format cyclonedx` + `sha256sum`
- `Secrets` — `withCredentials(['vault-token'])` → `vault kv get` (jamais affiché)
- `DAST` — conteneur cible éphémère + `zap-baseline.py`
- `Sign` — clé cosign via `withCredentials` → `sign-blob`
- `Release gate` — étape `input` avant promotion
- `post.always` — manifeste `sha256sum` + `archiveArtifacts`

<details>
<summary><strong>Guide de construction stage par stage</strong> — ouvrez quand votre essai bloque ; ce sont les invocations d'outils, VOUS assemblez les <code>stage(){}</code></summary>

L'ordre des stages EST l'ordre de confiance : scanner la source avant de builder, builder une fois, vérifier cet artefact, secrets tard, prouver, promouvoir. Les conteneurs siblings voient le FS hôte — tout `-v` est un chemin hôte (`$REPO_ROOT`, `$EVIDENCE`).

**Étape 0 — `environment {}`** (valeurs globales NON-secrètes) :

```groovy
APP_SRC    = "${env.REPO_ROOT}/labs/L05-05-jenkins-devsecops-pipeline/observability/securebank-api"
RULES      = "${env.REPO_ROOT}/labs/L03-01-sast-semgrep/rules/python-security.yml"
IMAGE      = 'securebank-api';  TAG = "${env.BUILD_NUMBER}"
EVIDENCE   = "${env.REPO_ROOT}/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence"
DOCKER_RUN = 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock'
```

**1. Secrets scan — Gitleaks (1re porte)** — avant TOUT credential :

```groovy
sh 'mkdir -p "$EVIDENCE"'
sh '$DOCKER_RUN -v "$APP_SRC:/src:ro" -v "$EVIDENCE:/out" \
      zricethezav/gitleaks:v8.24.2 dir /src --report-path /out/gitleaks.json --exit-code 1'
```

**2. SAST — Semgrep** : `-v "$RULES:/rules.yml:ro"`, `returntocorp/semgrep:1.118.0`, `semgrep scan --config /rules.yml --error --json -o /out/sast.json /src` → `--error` = échec dur → `sast.json`.

**3. Build — une fois, identité immuable** :

```groovy
sh 'docker build -t "$IMAGE:$TAG" "$APP_SRC"'
sh 'docker image inspect "$IMAGE:$TAG" --format "{{.Id}}" | tee "$EVIDENCE/image-id.txt"'
```

**4. Scan — porte Trivy (fail-closed)** : `--network host`, `-v data2ai-trivy-cache:/root/.cache`, `-e TRIVY_DB_REPOSITORY=ghcr.io/aquasecurity/trivy-db`, `aquasec/trivy:0.76.0 image --exit-code 1 --severity HIGH,CRITICAL --format json -o /out/trivy.json "$IMAGE:$TAG"` — le MÊME `$TAG` ; cache évite le re-pull ~60Mo ; `host`+ghcr survivent au DNS/mirror flaky → `trivy.json`.

**5. SBOM — CycloneDX de cet artefact** : même conteneur trivy, `--format cyclonedx -o /out/sbom.cdx.json`, puis `sha256sum … | tee sbom.sha256`.

**6. Secrets — fetch Vault à l'exécution** (credential scopé ICI, pas global) :

```groovy
withCredentials([string(credentialsId: 'vault-token', variable: 'VAULT_TOKEN')]) {
    sh '''$DOCKER_RUN --network host \
            -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN="$VAULT_TOKEN" \
            hashicorp/vault:1.20 \
            vault kv get -format=json -mount=secret deploy/securebank \
            > "$EVIDENCE/vault-read.json"'''
}
```

Redirection côté shell Jenkins. Valeur en 0600, hashée en preuve (`deploy-token.sha256`) — jamais `echo`.

**7. DAST — cible ZAP éphémère** : `docker run -d --name zap-target --read-only --cap-drop ALL -p 127.0.0.1:8090:8080 "$IMAGE:$TAG"` → `sleep 3` → `ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t http://127.0.0.1:8090/health -J zap-baseline.json` → `post always { docker rm -f zap-target }` même en échec.

**8. Sign — cosign** (`cosign-key` scopé) : `docker save` l'image exacte → `sha256sum` → `cosign sign-blob` → `image.tar`/`image.sha256`/`image.sig`.

**9. Observability — upload Dependency-Track** (`dtrack-api-key` scopé) :

```groovy
sh '''$DOCKER_RUN --network host -v "$EVIDENCE:/out" curlimages/curl:8.11.1 \
        -sS --fail-with-body -X POST http://127.0.0.1:8081/api/v1/bom \
        -H "X-Api-Key: $DTRACK_KEY" -F autoCreate=true -F projectName=securebank-api \
        -F projectVersion=$TAG -F bom=@/out/sbom.cdx.json > "$EVIDENCE/dtrack-upload.json"'''
```

Redirection **depuis le shell** (l'uid 100 de l'image curl ne peut écrire dans le mount — exit 23). `--fail-with-body` garde le corps d'erreur dans l'evidence.

**10. Release gate — `input`** : `input message: 'All gates green. Promote this digest?', ok: 'Promote'`

**post.always** — sceller + archiver même en échec :

```groovy
sh 'sha256sum "$EVIDENCE"/*.json 2>/dev/null | tee "$EVIDENCE/evidence.sha256" || true'
archiveArtifacts artifacts: 'evidence/**', allowEmptyArchive: true
```

</details>

<details><summary>⚡ <b>Raccourci</b> — références starter + solution</summary>

```bash
cp starter/Jenkinsfile practice/Jenkinsfile    # la baseline DANGEREUSE à remédier
# référence (seulement si bloqué) :
cp solution/Jenkinsfile practice/Jenkinsfile
```

</details>

### Tâche 4 — Exécuter

**Build Now** → *Console Output*. Attendu : chaque étape verte, artefacts sous `practice/evidence/`, la release en attente sur le prompt `input` — menu **Paused for Input** (ou `…/<n>/input/`) : *"All gates green. Promote this digest?"* → cliquez **Promote** après vérification de l'evidence → `Finished: SUCCESS` (captures dans *Run de zéro*).

```bash
ls practice/evidence/ | tee practice/validation-evidence.txt
```

## VALIDATE

```bash
python3 validation/verify.py --target practice | tee -a practice/validation-evidence.txt
```

Attendu : `LAB SCORE: 9/9 PASS`.

## BREAK

```bash
cp practice/Jenkinsfile practice/Jenkinsfile.bak
cp starter/Jenkinsfile practice/Jenkinsfile
python3 validation/verify.py --target practice
```

Attendu : Tâches 2–5 en FAIL — token en clair, aucune étape, aucune porte, pas de Vault, pas d'approbation.

## FIX

```bash
mv practice/Jenkinsfile.bak practice/Jenkinsfile
python3 validation/verify.py --target practice   # 9/9 à nouveau
```

Expliquez chaque contrôle restauré en une ligne (dans `validation-evidence.txt`).

## EXPLAIN

- Pourquoi sock plutôt que dind ici ? Zéro infra en plus sur un disque de 10 Go ; en production, dind rootless ou agents distants — documentez le compromis.
- Pourquoi seulement `vault-token` dans Jenkins ? Point d'authentification unique ; une compromission ne révèle qu'un secret *renouvelable*, pas les secrets applicatifs.
- Pourquoi hacher l'evidence ? Preuve immuable qu'un auditeur peut revérifier sans faire confiance au log console.
- Pourquoi Jenkins avertit-il des builds sur le nœud master ? `agent any` sur le contrôleur est un raccourci de lab — en production, les builds tournent sur des agents éphémères (VM/conteneurs) pour qu'un build compromis n'atteigne ni la config ni le magasin de credentials du contrôleur.
- `pollSCM` vs webhooks ? `pollSCM('H/2')` demande à Jenkins de scruter le repo toutes les 2 minutes — coûteux à l'échelle mais sans webhook (parfait dans une VM sans ingress). La production inverse le flux : la forge *pousse* un webhook à Jenkins au push/PR, ou un pipeline multibranch crée un job par PR avec retour de statut. Le flux de contrôle est identique — seuls latence et charge changent.

## CHALLENGE

Ajoutez une étape `SCA` (conteneur pip-audit façon L04-01/L03-02) entre SAST et Build, qui bloque sur les findings `--strict` et écrit `evidence/sca.json`.

## SOLUTION

`solution/Jenkinsfile` — référence durcie. Auto-évaluation : `python3 validation/verify.py --target practice` après `cp solution/Jenkinsfile practice/`.

## CLEANUP

```bash
docker compose -f practice/docker-compose.yml down -v   # -v supprime jenkins_home (credentials)
docker rm -f zap-target 2>/dev/null
```

## Checklist d'evidence

- [ ] `practice/Jenkinsfile` (durci) + `practice/docker-compose.yml`
- [ ] `practice/evidence/` avec gitleaks.json, sast.json, trivy.json, sbom.cdx.json, zap-baseline.json, image-id.txt, *.sha256
- [ ] `practice/validation-evidence.txt` avec `LAB SCORE: 9/9 PASS`
- [ ] Capture du Console Output montrant les étapes vertes + la porte `input`

## Optionnel — jumeau GitHub Actions

Le même pipeline existe en workflow GitHub Actions : `github-actions/securebank-release.yml`. Mêmes portes fail-closed (Gitleaks → Semgrep → build épinglé → Trivy → SBOM → fetch Vault → ZAP → cosign → approbation), orchestration native :

| Jenkins | GitHub Actions |
|---|---|
| `credentials('vault-token')` | **Secrets** du repo (`${{ secrets.X }}`) |
| `pollSCM` sur remote `file://` | `on: push` (filtré par paths) — le webhook est natif |
| `docker run` via socket monté | `docker run` sur le daemon du runner |
| Étape `input {}` | **Environment** protégé (`release`) avec required reviewers |
| `archiveArtifacts evidence/` | `actions/upload-artifact` |
| Bootstrap `init.groovy.d` | Inutile — runners éphémères, secrets dans les settings du repo |
| Vault via `--network host` | Vault en **service container** (`services:`) |

**Test sur GitHub :** copiez le fichier vers `.github/workflows/securebank-release.yml` sur votre branche poussée, `git add -f` les sources `practice/` scannées (gitignored), et définissez les secrets `DEPLOY_TOKEN`, `COSIGN_KEY`, `COSIGN_PASSWORD`. Activez les required reviewers sur l'environment `release` pour reproduire la porte `input`.

La comparaison est la leçon : **mêmes contrôles, frontière de confiance différente** — Jenkins garde secrets et runners en interne (air-gap possible) ; Actions délègue la frontière à GitHub (runners managés, OIDC, coffre hébergé).

## Optionnel — Evidence comme observabilité (le stack des pionniers)

`archiveArtifacts` = rétention, pas observabilité. Le stack que les DevSecOps pionniers font tourner transforme chaque sortie de porte en télémétrie continue :

| Besoin | Outil réel | Place dans votre pipeline |
|---|---|---|
| Monitoring SBOM continu | **Dependency-Track** (flagship OWASP) — ingère CycloneDX, nouvelles CVE flaggées *sans re-scan*, métriques par projet/version | Dans la **même stack compose** (apiserver `:8081`, UI `:8082`) — l'étape `Observability` du pipeline uploade `sbom.cdx.json` à chaque build |
| Attestations vérifiables | `cosign attest` + in-toto/SLSA — evidence liée à l'image **dans le registry** | Un pas après `sign-blob` : `cosign attest --predicate sbom.cdx.json` |
| Graphe supply chain | **GUAC** (Google/OpenSSF) — SBOM+SLSA+vulns en graphe requêtable | Frontière — à citer, pas à déployer |
| Agrégation de findings | **DefectDojo** — dédup, suivi SLA ; ingère Trivy/Semgrep/ZAP nativement | Pousser `trivy.json`/`sast.json`/`zap-baseline.json` par API |
| Admission control | **Kyverno / OPA Gatekeeper** — pas d'attestation valide → pas de deploy | Territoire Module 6 (admission K8s) |
| Metadata API d'evidence | **Grafeas** — la Binary Authorization de Google repose dessus | Architecture de référence |

Une API SecureBank autonome est livrée avec le tier — `observability/securebank-api/` (service stdlib : `/health`, `/accounts`, `/balance` ; Dockerfile durci épinglé non-root). Boucle complète, zéro dépendance aux `practice/` des autres labs :

```bash
# 1. Build + dossier evidence
docker build -t securebank-api:obs-demo observability/securebank-api
mkdir -p practice/evidence

# 2. SBOM CycloneDX de CET artefact
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$PWD/practice/evidence:/out" aquasec/trivy:0.76.0 \
  image --format cyclonedx -o /out/sbom.cdx.json securebank-api:obs-demo

# 3. .env D'ABORD, puis la stack — DTRACK_DB_PASSWORD est fail-closed
bash scripts/bootstrap-env.sh            # écrit practice/.env ; --force écrase
docker compose -f practice/docker-compose.yml up -d
# Jenkins → 127.0.0.1:8080 · Vault → :8200 · DTrack API → :8081 · DTrack UI → :8082 · Portainer → :9000/:9443
# UIs joignables depuis l'hôte (toutes interfaces) : Jenkins
# http://<vm-ip>:8080 et Portainer https://<vm-ip>:9443 (auto-signé —
# accepter). 1er accès Portainer : coller le setup_token puis créer l'admin
# sous ~5 min (`docker restart data2ai-portainer` réarme si verrouillé) :
#   docker logs data2ai-portainer 2>&1 | grep setup_token
# Vault + DTrack restent en loopback — tunnel au besoin :
#   vagrant ssh pipeline -- -L 8200:localhost:8200 -L 8082:localhost:8082

# 4. vault-init + dtrack-init ont tourné — tout le reste vit dans Vault :
#    deploy_token généré dans secret/deploy/securebank ; mdp admin + clé API
#    DTrack dans secret/dtrack, clé aussi injectée dans Jenkins (idempotent).
docker logs data2ai-dtrack-init          # attendre "done — UI login admin/<…>"
T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/dtrack    # admin_password + api_key

# Upload manuel (smoke test hors pipeline) — clé tirée de Vault :
DTRACK_API_KEY=$(docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get -field=api_key secret/dtrack)
curl -X POST http://127.0.0.1:8081/api/v1/bom -H "X-Api-Key: $DTRACK_API_KEY" \
  -F autoCreate=true -F projectName=securebank-api -F projectVersion=obs-demo \
  -F bom=@practice/evidence/sbom.cdx.json
```

Règle de conception des pionniers : adresser l'evidence par **digest de l'image**, jamais par tag — les tags bougent, les preuves non.

## Dépannage

| Symptôme | Correctif |
|---|---|
| `docker: not found` dans le build | Rebuild avec `up -d --build` — Dockerfile.jenkins installe docker-cli |
| Jenkins avertit « non sécurisé / builds sur master / Java EOL » | Attendu sur l'image figée `lts-jdk17` — utilisez `lts-jdk21` ; l'auth vient d'`init.groovy.d/security.groovy` (admin/admin, lab uniquement) |
| `permission denied /var/run/docker.sock` | Le compose tourne en `user: root` pour le lab — vérifiez la ligne |
| `Connection refused :8200` | Démarrez d'abord la stack Vault de L01-01 ; la récupération utilise `--network host` pour joindre le loopback hôte |
| Job SCM échoue : `fatal: detected dubious ownership in repository` | Le repo `file://` appartient à l'utilisateur hôte (`vagrant`), pas au `jenkins` du conteneur | `Dockerfile.jenkins` pose désormais `git config --system --add safe.directory '*'` au build — rebuild (`up -d --build`). Sans rebuild : `docker exec data2ai-jenkins git config --global --add safe.directory '*'` |
| Étape Gitleaks : `unknown flag: --source` | `gitleaks dir` v8.24+ prend le chemin en **argument positionnel** — `--source` date de l'ère `detect` | `gitleaks dir /src --report-path /out/gitleaks.json --exit-code 1` (corrigé dans `solution/Jenkinsfile`) |
| Étape/post : `tee: …: Read-only file system` | `$EVIDENCE` est sous le mount repo `:ro` — les écritures côté daemon (`-v` gitleaks/trivy) passent, celles côté Jenkins non | `docker-compose.yml` ajoute un **sous-mount rw** de `practice/evidence` dans le mount ro — recréez : copiez le `starter/docker-compose.yml` à jour dans `practice/` puis `up -d --build` |
| UI Vault inaccessible depuis l'hôte | Le guest binde 8200 sur loopback — tunnel : `vagrant ssh -- -L 8200:127.0.0.1:8200 -N`, token dans `module-01-vault/.env` |
| `no space left on device` / `E: You don't have enough free space in /var/cache/apt/archives/` | Récupérez d'abord : `docker builder prune -f`, `docker image prune -a -f` (les conteneurs *running* sont épargnés), `rm -rf ~/.cache/pip`, `sudo apt-get clean`. Puis agrandissez le LV si le VG a des extents libres — le vrai fix : `sudo vgs` → si `VFree` &gt; 0, `sudo lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv && sudo resize2fs /dev/mapper/ubuntu--vg-ubuntu--lv`. Voir `env/vagrant/README.md`. |
| Le grader dit étape manquante | Le nom d'étape doit contenir le mot-clé (ex. `stage('DAST …')`) — correspondance par sous-chaîne |
| `Bind for 127.0.0.1:8200 failed` sur `data2ai-vault` | La stack Vault de L01-01 (`data2ai-vault-lab`) tient déjà le port — deux Vault ne peuvent le partager | Gardez la vault L01-01 (le pipeline joint `127.0.0.1:8200` via `--network host` dans les deux cas) : retirez les blocs `vault:` + `vault-init:` de votre `practice/docker-compose.yml` — ou stoppez la stack L01-01. Exportez `VAULT_TOKEN` depuis la vault réellement active |
| `Bind for 127.0.0.1:8081 failed` sur `dtrack-apiserver` | Un reste de stack DTrack standalone tourne encore | `docker rm -f observability-dtrack-frontend-1 observability-dtrack-apiserver-1 observability-dtrack-db-1` puis `up -d` |
| Étape Observability : credential `dtrack-api-key` absent ou HTTP 401 | `dtrack-init` a échoué ou n'a pas encore tourné | `docker logs data2ai-dtrack-init` ; re-jouez : `docker compose -f practice/docker-compose.yml up -d --force-recreate dtrack-init` (idempotent — réutilise le mdp stocké). Manuel : `:8082` → Teams → Automation → `odt_…` → `export DTRACK_API_KEY` → `up -d` |
| Étape Observability : timeout sur `:8081` | apiserver encore en démarrage — le 1er boot miroirise la NVD (v5 exige un volume frais ; plusieurs minutes) | `curl -s http://127.0.0.1:8081/api/version` jusqu'à réponse ; vérifiez `docker logs data2ai-dtrack-api` |
| Compose échoue : `Set DTRACK_DB_PASSWORD` | `practice/.env` absent — pas de défaut (fail-closed) | `bash scripts/bootstrap-env.sh` puis `up -d` |
| ~20× `WARN The "X" variable is not set` au `up` | `practice/docker-compose.yml` périmé — compose interpole `$VAR` au parsing ; les scripts init exigent `$$` | `git merge origin/main --no-edit` puis `cp starter/docker-compose.yml practice/` |
| `data2ai-dtrack-db` en crash-loop / `unhealthy` | Volume `practice_dtrack-pg` hérité d'un run postgres:16 — illisible par pg18 | `docker compose -f practice/docker-compose.yml rm -fs dtrack-db && docker volume rm practice_dtrack-pg && docker compose -f practice/docker-compose.yml up -d` |
| `vault kv get` → `server gave HTTP response to HTTPS client` | le CLI Vault tente https par défaut | `-e VAULT_ADDR=http://127.0.0.1:8200` sur le `docker exec` |
| `vault kv get` → `invalid token` / `permission denied` | le `VAULT_TOKEN` du `.env` ≠ le token réel du conteneur (bootstrap relancé après `up`) | `T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)` ; puis `sed -i "s/^VAULT_TOKEN=.*/VAULT_TOKEN=$T/" practice/.env` + `up -d` (garde le credential `vault-token` Jenkins en sync) |
| `dtrack-init` → `admin password already changed` / `not in vault`, ou Vault sans `secret/dtrack` après reboot | Vault dev = stockage mémoire — les reboots perdent tous les secrets ; ou un run précédent a rotaté le mdp sans le stocker | Après reboot, re-seed : `docker compose -f practice/docker-compose.yml up vault-init` puis `up dtrack-init` (idempotent). Si le mdp est perdu, wipez la **paire** `practice_dtrack-data` + `practice_dtrack-pg` ensemble (`rm -fs dtrack-db` d'abord — il détient le volume pg), `up -d dtrack-db dtrack-apiserver`, attendez `/api/version`, puis `up dtrack-init`. ⚠ Ne wipez jamais `dtrack-data` seul — la DB référence l'ancien keyset KEK et l'apiserver refuse de booter (`KEK keyset mismatch`) |
| `dtrack-upload.json` vide → `JSONDecodeError` (cosign a signé) | Jenkins garde une **vieille** clé `dtrack-api-key` — `createCredentials` n'écrase jamais un id existant ; une clé invalide est rejetée à la couche auth avec un corps **vide** (une clé valide sans droit renvoie un vrai message) | `dtrack-init` retente désormais via `updateCredentials` — re-jouez `up dtrack-init`, ou mettez à jour : Credentials → `dtrack-api-key` → Update, clé depuis `vault kv get -field=api_key secret/dtrack` |
| Étape upload → `The principal does not have permission to create project` | `autoCreate=true` exige `PROJECT_CREATION_UPLOAD` ; `BOM_UPLOAD`/`VIEW_PORTFOLIO` ne sont que les défauts natifs d'Automation | `dtrack-init` accorde les trois via `POST /api/v1/permission/{p}/team/{uuid}` (DT 5.x répond 405 au PUT). Re-jouez `up dtrack-init`, ou accord via Teams → Automation → Permissions |
| `POST /job/securebank-release/build` → `403 No valid crumb` | le crumb est lié à la session — cookie jar obligatoire (`-c` puis `-b`) ; parser le JSON par position casse si l'ordre change | Récupérez crumb+jar en un appel, ou zappez le CSRF avec le CLI embarqué (marche pour build et `groovy =`, y compris approuver les `input`) : `docker exec data2ai-jenkins sh -c 'cd /tmp && curl -sO http://127.0.0.1:8080/jnlpJars/jenkins-cli.jar && java -jar jenkins-cli.jar -s http://127.0.0.1:8080 -auth admin:admin build securebank-release'` |
| Étape Trivy : `OCI error` / rate-limit `mirror.gcr.io` sur la DB | flaky mirror ; sans volume de cache les ~150 Mo se re-téléchargent à chaque run | La solution épingle `-e TRIVY_DB_REPOSITORY=ghcr.io/aquasecurity/trivy-db` + `-v data2ai-trivy-cache:/root/.cache` — sync `solution/Jenkinsfile` dans `practice/` |
| Conteneurs outils : `i/o timeout` DNS alors que l'hôte résout | DNS du bridge cassé après un reboot hôte/VM — les requêtes NATées meurent sur le résolveur ICS | `docker restart` ne suffit pas toujours ; lancez les outils qui pullent en `--network host` (trivy/curl le font déjà) |
| Étape Build → `invalid checksum digest length` | digest recopié à la main dans le `FROM …@sha256:` épinglé | Reprenez le vrai digest (`docker buildx imagetools inspect <img>:<tag>` ou l'API registry) — jamais retranscrit d'une capture |

## Validation VM réelle

Vérifié sur la Vagrant du cours (LV `ubuntu-vg` 9,8 Go) : stack compose healthy en ~40 s, run pipeline produisant tous les fichiers d'evidence, grader 9/9 sur la solution. L'image ZAP est le pull lourd (~2,5 Go) — pré-stagez-la.
