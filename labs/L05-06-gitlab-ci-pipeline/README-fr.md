# L05-06 — Pipeline DevSecOps GitLab CI (SecureBank)

La même chaîne de release que **L05-05**, réimplémentée en **GitLab CI** :
GitLab CE + runner auto-hébergés sur la VM, et un `.gitlab-ci.yml` qui
exécute toute la chaîne DevSecOps — scan de secrets → SAST → build →
gate image → SBOM → fetch Vault → DAST → signature → Dependency-Track →
**gate humain de release**.

> Lab jumeau de `L05-05-jenkins-devsecops-pipeline`. Faites-le d'abord —
> ce lab compare les orchestrateurs, pas les outils.

## Mission

L'équipe release de SecureBank évalue GitLab CI comme alternative à
Jenkins. Portez la pipeline durcie : chaque gate doit toujours exister,
l'evidence doit toujours circuler, et un humain doit toujours approuver
le digest avant promotion. Les outils sont identiques — seul le
vocabulaire d'orchestration change.

## Objectifs

- Déployer un stack GitLab CE + runner autonome sur la VM
- Exprimer les 9 contrôles en stages/jobs GitLab
- Utiliser des **variables CI/CD** masquées/fichier au lieu des credentials Jenkins
- Câbler un gate **`when: manual`** (l'équivalent du `input`)
- Produire le même bundle d'evidence via les **artifacts** de jobs

## Correspondance Jenkins ↔ GitLab

| Jenkins (L05-05) | GitLab CI (ce lab) |
|---|---|
| `Jenkinsfile`, stages déclaratifs | `.gitlab-ci.yml`, `stages:` + jobs |
| `agent any` + `docker.sock` monté | executor `docker` du runner + volume socket |
| `credentials('vault-token')` | variable CI/CD **masquée** `VAULT_TOKEN` |
| `credentials('cosign-key')` | variable de type **fichier** `COSIGN_KEY` |
| `input ok:'Promote'` | job `when: manual` |
| `archiveArtifacts 'evidence/**'` | `artifacts: paths: [evidence/]` (propagé en aval) |
| `post { always { … } }` | `after_script:` + `artifacts: when: always` |
| `pollSCM` | un push déclenche la pipeline nativement |

## Design de la pipeline

`secrets-scan → sast → build → scan → sbom → secrets → dast → sign → publish → release-gate`

Mêmes invocations, mêmes noms d'evidence (`gitleaks.json`, `sast.json`,
`image-id.txt`, `trivy.json`, `sbom.cdx.json`, `vault-read.json`,
`zap-baseline.json`, `image.sig`, `dtrack-upload.json`,
`evidence.sha256`) — le guide stage-par-stage de L05-05 s'applique tel
quel aux appels d'outils.

## Prérequis

- La **VM `pipeline`** (runbook L05-05 — `vagrant up pipeline
  --no-provision` → `resize-pipeline-disk.ps1` → `vagrant provision
  pipeline`). ≥ 10 Go RAM : GitLab CE à lui seul demande ~3–4 Go.
- Les **services plateforme L05-05 démarrés** (Vault `:8200`,
  Dependency-Track `:8081/8082`) — les jobs GitLab les atteignent en
  `127.0.0.1` via le `network_mode = host` du runner, comme les siblings
  Jenkins.

## BUILD

### Étape 0 — entrer dans la VM et préparer

```bash
vagrant ssh pipeline
cd ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline
cp starter/docker-compose.yml practice/docker-compose.yml
cp starter/.env.example practice/.env
mkdir -p practice/init && cp starter/init/gitlab-init.sh practice/init/
cp starter/.gitlab-ci.yml practice/
```

### Tâche 1 — démarrer le stack GitLab

```bash
cd practice && docker compose up -d
docker logs -f data2ai-gitlab-init     # attendre "[gitlab-init] done"
```

GitLab met **3–10 min** à booter (Omnibus). `gitlab-init` ensuite :
crée le PAT root → le projet `securebank-api` → enregistre un runner
d'instance (executor docker, socket, réseau host) → sème les variables CI
masquées `VAULT_TOKEN` / `DTRACK_API_KEY` / `COSIGN_KEY` tirées de la
plateforme L05-05.

Ouvrez `http://<vm-ip>:8929` — login `root` / `GITLAB_ROOT_PASSWORD`.
Vérifiez **Admin → CI/CD → Runners** : le runner `docker-sock` est vert,
et **securebank-api → Settings → CI/CD → Variables** affiche les trois
variables masquées.

### Tâche 2 — pousser le starter non sécurisé, le voir « passer »

```bash
git clone http://<vm-ip>:8929/root/securebank-api.git   # root / mot de passe ou PAT
cd securebank-api
mkdir -p app rules
cp -r ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/observability/securebank-api/* app/
cp ~/DevSecOps-courses/labs/L03-01-sast-semgrep/rules/python-security.yml rules/
cp ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline/starter/.gitlab-ci.yml .
git add -A && git commit -m "starter pipeline" && git push
```

Ouvrez **Build → Pipelines** — le push a déclenché un run. Il passe au
**vert** avec un token en clair, un tag `:latest` et zéro gate. Listez
chaque contrôle manquant avant la Tâche 3.

### Tâche 3 — reconstruire `.gitlab-ci.yml` stage par stage

Éditez, committez, pushez — chaque push relance la pipeline (boucle de
feedback immédiate, plus rapide que le re-seed Jenkins). Faille du
starter → motif durci :

| Faille | Motif GitLab durci |
|---|---|
| `DEPLOY_TOKEN` en clair dans `variables:` | variable CI masquée, référencée en `$NAME` seulement |
| `securebank-api:latest` | `TAG: b$CI_PIPELINE_IID` — immuable par pipeline |
| un job qui echo le secret | 10 stages, chacun un job avec sa propre `image:` |
| échec toléré (`|| true`) | gates dures `--exit-code 1` / `--error` |
| rien de persisté | `artifacts: paths: [evidence/]` sur chaque job |

Le détail par invocation est identique à L05-05 — réutilisez son **guide
stage par stage** ; seul l'enrobage change (`image:` par job au lieu de
`$DOCKER_RUN`, variables CI au lieu de `withCredentials`).

### Tâche 4 — exécuter et approuver le gate

Poussez le `.gitlab-ci.yml` durci. Regardez **Build → Pipelines → votre
run** : les jobs passent au vert dans l'ordre des stages jusqu'à ce que
la pipeline **se mette en pause sur `release-gate`** (job manuel —
bouton ▶). Cliquez → approuvez → la pipeline se termine. Téléchargez
les artifacts de `seal-evidence` et vérifiez `evidence.sha256` — le même
bundle scellé que L05-05.

Un run réel de la pipeline durcie, de bout en bout :

![Historique des pipelines — les runs durcis passent au vert](assets/l05-06-pipelines-history.png)
![Pipeline #8 — les dix stages au vert dans l'ordre](assets/l05-06-pipeline8-stages.png)
![Jobs — release-gate en pause manuelle (bouton play), puis approuvé](assets/l05-06-jobs-manual-gate.png)

## VALIDATE

```bash
cp /chemin/vers/votre/.gitlab-ci.yml ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline/practice/
cd ~/DevSecOps-courses/labs/L05-06-gitlab-ci-pipeline
python3 validation/verify.py --target practice    # → LAB SCORE: 10/10 PASS
```

Puis revenez au squelette starter, re-gradez, et confirmez qu'il
**échoue** — une pipeline verte n'est pas la preuve d'une release sûre.

## Troubleshooting

- **GitLab ne finit pas de booter** — normal jusqu'à ~10 min ; au-delà,
  vérifiez la RAM (`free -g` — il faut ≥ 3 Go libres).
- **Pipeline bloquée « pending »** — runner non enregistré ou hors ligne :
  `docker exec data2ai-gitlab-runner gitlab-runner verify` puis relancez
  `gitlab-init`.
- **`fatal: could not read Username`** au clone — utilisez `root` +
  `GITLAB_ROOT_PASSWORD`, ou `oauth2:$GITLAB_PAT` comme user.
- **Un job ne joint pas `127.0.0.1:8200`/`:8081`** — il faut
  `network_mode = host` sur le runner (posé par init) ; vérifiez dans
  Admin → Runners → détails, ou `/etc/gitlab-runner/config.toml`.
- **Variable masquée « non masquée »** — GitLab refuse le masquage des
  valeurs avec espaces/retours ; utilisez une variable de type fichier.
- **Le pull `gitlab/gitlab-ce:17.5.2-ce.0` échoue** — épinglez un tag CE
  réel ; le flux d'init n'exige que GitLab ≥ 16.0.

## EXPLAIN

1. Pourquoi un socket docker monté sur le runner équivaut-il au modèle
   sibling-container de Jenkins — et qu'implique-t-il pour l'isolation ?
2. Variables masquées GitLab vs credentials Jenkins — mêmes garanties de
   scope ? Où le masquage s'applique-t-il réellement ?
3. Pourquoi `when: manual` met-il la pipeline en pause sans bloquer la
   file comme `input` retient un executor Jenkins ?
4. Les artifacts se propagent en aval automatiquement — qu'est-ce que ça
   change vs `$EVIDENCE` sur un chemin hôte partagé ?

## CHALLENGE

Ajoutez des `needs:` entre jobs pour paralléliser les stages
indépendants (sbom ∥ trivy-gate, sign ∥ dast) en gardant l'ordre de
confiance pour les gates.
