# L00-03 — Git signé et hooks d'analyse de secrets

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** VALIDÉ — VM GitHub Ubuntu 24.04 + WS-WIN11-HYPERV-VAGRANT (4/4) · **Niveau :** Fondations · **Durée :** 90 minutes

## 1. Scénario métier

Avant que le moindre code SecureBank ne change de mains, le dépôt lui-même doit être fiable : des commits attribuables cryptographiquement à leur auteur, et un contrôle automatisé qui empêche les secrets d'entrer dans l'historique. Une clé divulguée dans `git log` est un incident ; un commit non signé est une lacune d'attribution.

> 🚀 **Projet de release — Phase 0/5 — Fondations.** Poste de travail vérifié (L00-01) ; il faut maintenant sécuriser le dépôt où toutes les preuves ultérieures seront déposées. **Entrée :** une installation Git fonctionnelle. **Livrables :** commits signés + hook pre-commit gitleaks actif + preuves d'analyse — la base d'hygiène sur laquelle repose chaque commit du cours. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Activer la signature de commits sur un dépôt fonctionnel, prouver qu'un commit signé se vérifie, installer un hook gitleaks et prouver qu'il intercepte un secret implanté — puis prouver que l'arbre est propre après remédiation.

> 📦 **Livrables attendus :** `practice/signing-evidence.txt` (configuration + commit vérifié), `practice/pre-commit-config.yaml` (hook gitleaks), `practice/gitleaks-report.txt` (détection), `practice/gitleaks-clean.txt` (nouvelle analyse propre).

> **Dépend de :** L00-01 (poste de travail). Alimente : tout artefact commité plus tard dans le cours repose sur cette hygiène.

## 3. Objectifs pédagogiques

- Configurer la signature de commits Git (SSH ou GPG) et vérifier une signature.
- Installer un hook pre-commit gitleaks et comprendre ce qu'il intercepte.
- Exécuter gitleaks sur une arborescence contenant un secret implanté et lire son rapport.
- Remédier correctement une fuite : révoquer/supprimer le secret, pas seulement supprimer la ligne et recommiter négligemment.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Dev[Commit de l'apprenant] --> Hook[hook pre-commit:<br/>gitleaks]
  Hook -->|secret trouvé| Block[Commit BLOQUÉ]
  Hook -->|propre| Sign[Signature GPG/SSH]
  Sign --> Repo[(Historique signé :<br/>commits attribuables)]
  Leak[fixtures/planted-secret] --> Scan[gitleaks detect]
  Scan --> Report[gitleaks-report.txt]
```

Le hook est un contrôle *côté client* — il ne protège le dépôt que s'il est installé ; l'analyse côté serveur (push protection GitHub, job gitleaks en CI) est la couche complémentaire couverte au module 05.

## 5. Prérequis

Git 2.34+, `gpg` (fourni avec Git Bash et Ubuntu) ou une clé SSH pour la signature SSH, la CLI `gitleaks` **ou** Docker pour exécuter `zricethezav/gitleaks`, Python 3.12+ pour le correcteur. Utilisateurs WSL2 : exécutez tout dans votre distribution WSL.

## 6. Environnement de départ

- `fixtures/planted-secret/app.config` : contient un faux secret réservé à la formation (`D2AI-TRAINING-SECRET-…`, `AKIAIOSFODNN7EXAMPLE` — la clé d'exemple documentée d'AWS, non réelle).
- `starter/pre-commit-config.yaml` : configuration épinglée du hook gitleaks pre-commit.
- `starter/.gitleaks.toml` : règles Gitleaks par défaut plus une règle déterministe pour le jeton synthétique `D2AI-TRAINING-SECRET-<12 caractères>` du fixture.
- `solution/` : exemples de fichiers de preuve montrant la forme attendue.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Développeur
    participant C as git commit
    participant H as hook pre-commit
    participant GL as gitleaks
    participant K as GPG
    Dev->>C: git commit -m "..."
    C->>H: diff indexé
    H->>GL: protect --staged
    alt secret trouvé
        GL-->>Dev: BLOQUÉ — nomme la fuite
    else propre
        GL-->>C: aucune fuite
        C->>K: signe le commit (KEYID)
        K-->>Dev: commit signé accepté
    end
```

La signature de commit lie la paternité à une clé privée — n'importe qui peut renseigner `user.name` ; seul le détenteur de la clé peut produire une signature valide. GitHub marque ces commits « Verified ». gitleaks analyse diffs et fichiers à la recherche de motifs de secrets ; un hook **pre-commit** bloque le secret avant que l'historique ne l'enregistre — après le push il est déjà public (révocation obligatoire, la suppression ne suffit pas).

> **Variante deck (atelier 00.2) :** « Git sécurisé » (1,5 h) — dépôt signé, hook gitleaks, récupération `git rm --cached`. Même atelier ; les noms de preuves diffèrent.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Installer le hook gitleaks pre-commit

- **Fichier cible :** `labs/L00-03-secure-git/practice/pre-commit-config.yaml`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L00-03 2>/dev/null || git switch practice/L00-03   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
cd "$R/labs/L00-03-secure-git" && mkdir -p practice
```

<details>
<summary>Visualisez la stack — interface web Portainer (optionnel)</summary>

```bash
# module-01-vault embarque Portainer ; tout autre lab utilise start-or-create :
docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
  -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
  portainer/portainer-ce:lts --http-enabled
  docker logs data2ai-portainer 2>&1 | grep setup_token   # requis a la premiere connexion
  hostname -I | cut -d" " -f1   # IP de la VM pour acces depuis l'hôte
```

Ouvrez `https://localhost:9443` dans la VM ou `https://<ip-de-la-vm>:9443` depuis l'hôte (IP affichée ci-dessus ; certificat auto-signé — acceptez l'avertissement). Alternative `localhost` à chaud : `vagrant ssh devsec -- -L 9443:localhost:9443`. À la première connexion, collez le `setup_token` affiché ci-dessus, puis créez le mot de passe admin. Tous les conteneurs du lab sont sous **Home -> local**.

</details>

> **Première connexion ?** Récupérez le token : `docker logs data2ai-portainer 2>&1 | grep setup_token`


Créez `practice/pre-commit-config.yaml` — copiez ce code :

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.24.3
    hooks:
      - id: gitleaks
```

```bash
code practice/pre-commit-config.yaml   # VS Code : collez → Ctrl+S (ou : nano practice/pre-commit-config.yaml)
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp starter/pre-commit-config.yaml practice/pre-commit-config.yaml
# Avec le framework pre-commit installé :
#   pre-commit install --config practice/pre-commit-config.yaml
```

</details>

Puis installez le hook manuel équivalent dans le dépôt — `code` ce fichier :

```bash
code "$R/.git/hooks/pre-commit"   # VS Code : collez → Ctrl+S (ou : nano "$R/.git/hooks/pre-commit")
```

```bash
#!/usr/bin/env bash
exec gitleaks protect --staged -v
```

```bash
chmod +x "$R/.git/hooks/pre-commit"
```

Si `gitleaks` n'est pas encore dans votre PATH (`command -v gitleaks`), installez-le d'abord — dans la VM `devsec` Vagrant utilisez `~/formation/scripts/installer.sh gitsec` ; sur un Ubuntu standard `sudo apt install gitleaks` fonctionne aussi.

### Tâche 2 — Configurer la signature et vérifier un commit

- **Fichier cible :** `practice/signing-evidence.txt`

```bash
# 1) Paire de clés jetable pour l'atelier (sans passphrase — labo uniquement)
gpg --batch --gen-key <<'EOF'
Key-Type: EDDSA
Key-Curve: ed25519
Name-Real: Lab Learner
Name-Email: learner@example.com
Expire-Date: 0
%no-protection
EOF

# 2) Extraire l'ID de clé — ne collez PAS un <KEYID> littéral
KEYID=$(gpg --list-secret-keys --keyid-format LONG | awk '/^sec/{split($2,a,"/"); print a[2]}')
echo "KEYID=$KEYID"          # attendu : un ID hex de 16 car. comme 9FD238FA2F91ABDF

# 3) Pointer Git vers la clé et activer la signature
git config user.name "Lab Learner"
git config user.email "learner@example.com"
git config user.signingkey "$KEYID"
git config commit.gpgsign true

# 4) Commit signé + preuve (doit afficher « Good signature »)
git commit --allow-empty -m "test: signed commit"
{ git config --list | grep -i sign; git log --show-signature -1; } \
  | tee "$(git rev-parse --show-toplevel)/labs/L00-03-secure-git/practice/signing-evidence.txt"
```

Attendu : `git log --show-signature -1` affiche `gpg: Signature made ...` + `gpg: Good signature from "Lab Learner <learner@example.com>"`. S'il affiche le commit **sans** lignes `gpg:`, le commit n'est pas signé — la configuration n'a pas été prise ; corrigez l'étape 3 puis re-committez avec `git commit --amend -S --no-edit`.

<details>
<summary>Alternative : signature SSH</summary>

Si GPG est pénible, Git 2.34+ signe avec des clés SSH : `git config gpg.format ssh`, `git config user.signingkey ~/.ssh/id_ed25519.pub`, `commit.gpgsign true`. `git log --show-signature` affiche alors « Good SSH signature ».

</details>

### Tâche 3 — Analyser le fixture planté et capturer la détection

- **Fichier cible :** `practice/gitleaks-report.txt`

```bash
R="$(git rev-parse --show-toplevel)"
gitleaks detect --source "$R/labs/L00-03-secure-git/fixtures/planted-secret" --no-git \
  --config "$R/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v \
  2>&1 | tee "$R/labs/L00-03-secure-git/practice/gitleaks-report.txt"
# Alternative Docker :
# docker run --rm -v "$R:/repo" zricethezav/gitleaks:latest detect --source /repo/labs/L00-03-secure-git/fixtures/planted-secret --no-git --config /repo/labs/L00-03-secure-git/starter/.gitleaks.toml --redact -v
```

Le rapport doit nommer `AKIAIOSFODNN7EXAMPLE` (ou le jeton `D2AI-TRAINING-SECRET`) dans `app.config`.

### Tâche 4 — Remédier et prouver que la nouvelle analyse est propre

- **Fichier cible :** `practice/gitleaks-clean.txt`

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L00-03-secure-git/fixtures/planted-secret/app.config" /tmp/app.config
sed -i '/api_key/d; /aws_access_key_id/d' /tmp/app.config
gitleaks detect --source /tmp/app.config --no-git \
  --config "$R/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v \
  2>&1 | tee "$R/labs/L00-03-secure-git/practice/gitleaks-clean.txt"
```

<details open>
<summary>`gitleaks dir` vs `detect`</summary>

`gitleaks dir` n'existe que dans gitleaks >= 8.18 ; le paquet Ubuntu (8.16) et les versions antérieures acceptent `detect --source <chemin> --no-git` pour fichiers et répertoires — cette forme est utilisée ici pour fonctionner sur toutes les versions.

</details>

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L00-03-secure-git/validation/verify.py" --target "$R/labs/L00-03-secure-git/practice" \
  | tee "$R/labs/L00-03-secure-git/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 4/4 PASS` **une fois les tâches 1–4 terminées**. Des lignes `[FAIL]` en cours d'atelier signifient qu'un fichier de preuve manque ou que son contenu ne correspond pas — ré-exécutez la tâche dont le fichier est nommé.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi supprimer une ligne divulguée puis re-commiter n'est-il **pas** une remédiation ?
2. Contre quoi un hook côté client ne protège-t-il pas ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Créez un dépôt jetable et installez le hook manuel** (fonctionne avec ou sans le framework `pre-commit`) :

```bash
R="$(git rev-parse --show-toplevel)"
mkdir -p /tmp/leaky && cd /tmp/leaky && git init -q
printf '#!/usr/bin/env bash\nexec gitleaks protect --staged -v\n' > .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

**Étape 2 — Déposez le secret et tentez le commit :**

```bash
cp "$R/labs/L00-03-secure-git/fixtures/planted-secret/app.config" .
git add app.config && git commit -m "add config"; echo "exit=$?"
cd "$R"
```

Attendu : `exit=1` — le commit est **rejeté** avec un finding gitleaks nommant `AKIAIOSFODNN7EXAMPLE` — un contrôle côté client qui se déclenche avant que l'historique n'enregistre le secret. Si vous disposez du framework `pre-commit`, vous pouvez aussi lancer `pre-commit install` dans le dépôt jetable ; le hook manuel ci-dessus est l'équivalent sans dépendance.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Si le secret a atteint l'index/l'historique, retirez-le et nettoyez :**

```bash
cd /tmp/leaky
git rm --cached app.config
rm -f app.config
git status --short    # arbre de travail propre
cd "$(git rev-parse --show-toplevel)"
```

(Pour un vrai dépôt où le secret a déjà été commité ou poussé : révoquez-le à la source d'abord, puis réécrivez l'historique — `git rm --cached` seul ne purge pas l'historique.)

**Étape 2 — Vérifiez par une analyse gitleaks propre** — la même commande que la tâche 4 :

```bash
gitleaks detect --source /tmp/leaky --config "$(git rev-parse --show-toplevel)/labs/L00-03-secure-git/starter/.gitleaks.toml" --redact -v
```

Attendu : `no leaks found`.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi la vérification de signature est-elle un contrôle d'attribution et non d'intégrité ? Pourquoi gitleaks en pre-commit *réduit*-il le risque de fuite sans l'*éliminer* ?

## 13. CHALLENGE — Ingénierie autonome

Ajoutez la contrepartie CI : une étape `gitleaks` dans `.github/workflows/` qui échoue sur tout finding — le filet de sécurité côté serveur pour les hooks non installés.

## 14. SOLUTION — Implémentation de référence

`solution/` montre la forme attendue des quatre fichiers de preuve (les marqueurs recherchés par le correcteur). Vos clés et sorties d'analyse différeront — c'est normal.

## 15. CLEANUP

```bash
gpg --delete-secret-and-public-key "$(gpg --list-secret-keys --keyid-format LONG | awk '/^sec/{split($2,a,"/"); print a[2]}')"   # paire de clés jetable de l'atelier
rm -rf /tmp/leaky /tmp/app.config
```

## 16. Checklist de preuves

- [ ] `practice/pre-commit-config.yaml` — hook gitleaks
- [ ] `practice/signing-evidence.txt` — configuration de signature + `Good signature`/équivalent SSH
- [ ] `practice/gitleaks-report.txt` — secret implanté détecté
- [ ] `practice/gitleaks-clean.txt` — `no leaks found` après remédiation

## 17. Dépannage

- *gpg gen-key bloque* : utilisez la recette batch `%no-protection` montrée ; sur hôtes sans affichage ajoutez `%echo done`.
- *gitleaks absent* : `go install …/gitleaks@latest`, téléchargez le binaire de release, ou utilisez l'image Docker montrée.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/4), `solution/` passe 4/4.

**Exécution enregistrée — 2026-12-07 (WS-WIN11-HYPERV-VAGRANT) : PASS — correcteur 4/4 PASS sur commit `3c1a7ae`.** Hôte M2i formateur, Windows + Hyper-V + Vagrant 2.4.9, invité `devsec` `boxen/ubuntu-24.04` (4 vCPU/8 Go). Parcours apprenant complet dans l'invité : `apt install gitleaks` (8.16), paire ed25519 générée, KEYID extrait via `gpg --list-secret-keys`, commit signé vérifié (`Good signature`), gitleaks a détecté `AKIAIOSFODNN7EXAMPLE` implanté, nouvelle analyse `no leaks found`. Défauts de première exécution trouvés+corrigés : placeholder `<KEYID>` → vraie commande d'extraction ; `gitleaks dir` → `detect --no-git` (compat 8.16) ; chemins ancrés au dépôt. Substitue le profil WSL2 selon `docs/real-environment-validation.md` G3.

## Definition of Done

Commit signé vérifié ; hook gitleaks installé ; secret implanté intercepté à l'analyse ; nouvelle analyse propre prouvée ; correcteur 4/4.
