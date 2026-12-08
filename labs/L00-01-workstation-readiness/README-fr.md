# L00-01 — Préparation du poste de travail et prévalidation Docker

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM incomplète) · **Niveau :** Fondations · **Durée :** 30–45 minutes (à mesurer)

## 1. Scénario métier

Vous rejoignez une équipe d'ingénierie DevSecOps. Avant d'exécuter les outils de sécurité, l'équipe exige un environnement de travail reproductible. Un poste partiellement fonctionnel ou non documenté peut produire des résultats de sécurité trompeurs et faire perdre du temps pendant les ateliers.

> 🚀 **Projet de release — Phase 0/5 — Fondations.** Premier jour dans l'équipe SecureBank : avant le lancement du moindre outil de sécurité, votre poste doit constituer une base documentée et reproductible. **Inclus :** une installation propre du système d'exploitation. **Livrable :** `readiness-report.txt`, qui prouve le fonctionnement du client CLI **et** l'accessibilité du daemon. Cette base sera utilisée par toutes les phases suivantes. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Inspecter le poste local, prouver que les outils en ligne de commande requis sont disponibles, vérifier que le daemon Docker est joignable et produire un rapport de préparation.

> 📦 **Livrables attendus :**
> - `practice/readiness-report.txt` — preuves de prévalidation assainies ;
> - `practice/preflight-custom.sh` — votre propre script de vérification des outils ;
> - `practice/validation-evidence.txt` — sortie enregistrée du correcteur automatique.

Ne placez aucun identifiant, secret ou donnée personnelle dans les rapports.

## 3. Objectifs pédagogiques

À la fin de cet atelier, vous serez capable de :

- distinguer l'installation du client Docker CLI de l'accessibilité réelle du daemon Docker ;
- vérifier la disponibilité de Git et de Docker Compose ;
- collecter des preuves sur l'environnement sans exposer de secrets ;
- diagnostiquer un exécutable absent ou un service Docker indisponible ;
- expliquer pourquoi les contrôles préalables doivent précéder les exercices de sécurité.

## 4. Architecture

```mermaid
flowchart LR
  Learner[Poste de travail de l'apprenant] --> Shell[Shell / Terminal]
  Shell --> Git[Git CLI]
  Shell --> DockerCLI[Client Docker CLI]
  DockerCLI --> Daemon[Moteur Docker / Daemon]
  Shell --> Report[Rapport de préparation]
```

Aucun compte cloud, aucune cible externe et aucune identité de production ne sont nécessaires.

## 5. Prérequis

- Un environnement de laboratoire pris en charge — recommandé : **`env/vagrant/` (machine invitée Ubuntu 24.04 sur Windows Hyper-V)** ; alternatives : WSL2, Linux ou macOS.
- Bash 4+ ou un shell compatible.
- Git installé.
- Docker Engine ou Docker Desktop avec les conteneurs Linux.
- Le plugin Docker Compose v2.
- Le dépôt du cours cloné localement.

> 💡 **Machine vierge ?** Si Docker n'est pas encore installé, commencez par la **Tâche 0** ci-dessous. Elle installe Docker Engine et le plugin Compose v2 sur un hôte Ubuntu vierge. Continuez ensuite avec la Tâche 1. Si Docker fonctionne déjà, ignorez la Tâche 0.

## 6. Environnement de départ

### Démarrage de la VM de lab — chemin recommandé (Windows + Hyper-V + Vagrant)

Tous les labs de ce cours s'exécutent **dans l'invité Ubuntu `devsec`**, pas sur l'hôte Windows. Démarrez-la une fois : elle reste votre poste de travail pour tout le cours.

🪟 **PowerShell administrateur** (hôte Windows, à la racine du dépôt) :

```powershell
cd env\vagrant
vagrant up devsec --provider=hyperv    # crée l'invité Ubuntu 24.04 + synchronise les hôtes
vagrant snapshot save clean            # point de restauration — à prendre maintenant, avant tout lab
vagrant ssh devsec                     # ouvre un shell dans l'invité
# équivalent une fois les hôtes synchronisés : ssh vagrant@devsec.mylab
```

**Rafraîchir après un `git pull` sur l'hôte** — re-téléverse `scripts/` + `reseau/` et recopie `~/formation` dans l'invité (récupère les correctifs comme un `installer.sh` mis à jour, sans reconstruire) :

```powershell
vagrant provision devsec
```

💻 **VS Code Remote-SSH** — travailler dans l'invité depuis votre IDE (recommandé pour tous les labs) :

```powershell
vagrant ssh-config | Out-File -Append -Encoding ascii $HOME\.ssh\config   # enregistre l'hôte `devsec`
```

> `vagrant ssh-config` émet un bloc OpenSSH (`Host devsec`, IP de la VM, clé générée). `Out-File -Encoding ascii` évite le fichier UTF-16 que `>>` produit sous PowerShell 5.1 — OpenSSH ne sait pas lire l'UTF-16. Relancez la commande si l'IP de l'invité change (`vagrant reload` / DHCP).

Puis dans VS Code : **F1 → `Remote-SSH: Connect to Host…` → `devsec`** → acceptez la clé d'hôte → ouvrez le dossier `~/DevSecOps-courses`. Le terminal intégré et toutes les commandes des labs s'exécutent dans l'invité.

🐧 **Dans l'invité** (`vagrant@devsec`) :

```bash
~/formation/scripts/installer.sh socle                 # Docker Engine + Compose v2 — puis reconnexion pour appliquer le groupe docker
git clone https://github.com/msellamiTN/DevSecOps-courses.git ~/DevSecOps-courses   # ou `git pull` dans ~/DevSecOps-courses si déjà cloné
cd ~/DevSecOps-courses
```

Votre clone du dépôt se trouve dans `~/DevSecOps-courses` — toutes les commandes des labs s'y exécutent. Prenez `vagrant snapshot save <nom>` entre les modules comme points de restauration (obligatoire avant L01-04 et L04-04). Détails complets de la VM : [`env/vagrant/README.md`](../../env/vagrant/README.md).

### Branche de travail

Créez une branche de travail dédiée et inspectez les fichiers de départ :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L00-01 2>/dev/null || git switch practice/L00-01   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L00-01-workstation-readiness/practice"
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


**Explication des commandes :**
- `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
- `mkdir -p` crée le répertoire de travail et ses parents si nécessaire, sans échouer si le répertoire existe déjà.

Fichiers importants :

- `validation/preflight.sh` — contrôle de référence, en lecture seule, du poste.
- `practice/` — répertoire de travail contenant notamment `readiness-report.txt` et `preflight-custom.sh`.
- `broken/simulate-missing-docker.sh` — utilitaire de simulation contrôlée d'une panne.
- `validation/verify.py` — correcteur automatique local.

⚠️ N'ajoutez aucun identifiant, secret ou donnée personnelle aux rapports.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant L as Apprenant
    participant H as Hôte Windows
    participant G as Invité devsec
    participant D as Démon Docker
    L->>H: vagrant up devsec --provider=hyperv
    H->>G: provisionnement base + scripts
    L->>G: installer.sh socle
    G->>D: installe docker.io + compose v2
    L->>D: docker ps (groupe docker, sans sudo)
    D-->>L: accès accordé
    L->>G: preflight.sh → readiness-report.txt
    G-->>L: PREFLIGHT: PASS
```

Une commande `docker --version` réussie prouve uniquement qu'un binaire client peut être exécuté. Elle ne prouve pas que le daemon est démarré ni que l'utilisateur courant peut y accéder. Cet atelier vérifie donc les deux côtés : le client et le serveur Docker.

## 8. BUILD — Travaux étape par étape

### Tâche 0 — Installer et configurer Docker Engine (Ubuntu vierge uniquement)

- **Répertoire de travail :** n'importe lequel.
- **Fichier cible :** aucun — cette tâche configure l'hôte.
- **Objectif :** installer Docker Engine et le plugin Compose v2, puis autoriser l'utilisateur courant à accéder au daemon sans `sudo`.
- **À ignorer si :** `docker info` fonctionne déjà avec votre utilisateur. Pour WSL2 avec Docker Desktop, activez plutôt l'intégration WSL dans les paramètres Docker Desktop.

1. **Dans l'invité `devsec`, lancez l'installateur du cours** — il installe `docker.io` + `docker-compose-v2`, vous ajoute au groupe `docker` et démarre le service en une seule commande (le bootstrap du §6 l'a déjà exécutée) :

   ```bash
   ~/formation/scripts/installer.sh socle
   newgrp docker    # ou déconnectez-vous puis ouvrez une nouvelle session SSH/terminal
   ```

   Toujours `permission denied` sur `docker ps` ? Réappliquez le groupe explicitement, puis revérifiez :

   ```bash
   sudo groupadd -f docker            # -f : pas d'erreur si le groupe existe déjà
   sudo usermod -aG docker "$USER"
   sudo service docker restart
   newgrp docker                      # recharge l'appartenance au groupe dans CE shell
   docker ps                          # doit répondre sans sudo maintenant
   ```

   <details>
   <summary>Pas de `~/formation/scripts/installer.sh` ? Équivalent manuel sur tout hôte Ubuntu vierge</summary>

   ```bash
   sudo apt-get update
   sudo apt-get install -y ca-certificates curl
   sudo install -m 0755 -d /etc/apt/keyrings
   sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
   sudo chmod a+r /etc/apt/keyrings/docker.asc
   echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
     | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
   sudo apt-get update
   sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
   sudo usermod -aG docker "$USER"
   newgrp docker
   ```

   **Rôle des commandes :**
   - `apt-get update` actualise l'index local des paquets.
   - `ca-certificates` et `curl` fournissent les certificats et le client HTTP nécessaires.
   - `install -d` crée le répertoire de clés APT avec les permissions demandées.
   - `curl` récupère la clé de signature officielle ; `chmod a+r` la rend lisible par APT.
   - La commande `echo ... | tee` enregistre le dépôt Docker en utilisant l'architecture et le nom de version Ubuntu détectés automatiquement.
   - Le dernier `apt-get install` installe le moteur, le client, containerd, Buildx et Compose v2 ; `usermod -aG docker` ajoute l'utilisateur au groupe `docker` (appliqué aux nouvelles sessions).

   🔐 **Note sécurité :** le dépôt est configuré avec une clé dédiée dans `/etc/apt/keyrings` et l'option `signed-by`. Ne désactivez pas la vérification des signatures APT.

   ⚠️ **Attention :** l'appartenance au groupe `docker` confère des privilèges très élevés sur l'hôte, comparables dans de nombreux scénarios à ceux de root. Ne l'accordez qu'à un utilisateur de confiance sur une machine de laboratoire maîtrisée.

   </details>

2. **Vérifier la Tâche 0.** Prouvez que le daemon est accessible et que Compose v2 est installé :

   ```bash
   docker info --format 'Server {{.ServerVersion}}'
   docker compose version
   docker run --rm hello-world
   ```

   **Explication :**
   - `docker info` interroge le serveur ; le format limite la sortie à sa version.
   - `docker compose version` vérifie la présence du plugin Compose v2.
   - `docker run --rm hello-world` télécharge si nécessaire et exécute le conteneur de test, puis le supprime à la fin.

   Sortie attendue (les versions exactes varient) :

   ```text
   Server 29.x.x
   Docker Compose version v2.x.x  (ou v5.x.x)
   Hello from Docker!
   ```

<details>
<summary>💡 Astuce — postes Windows et macOS</summary>

Sous Windows 11, installez **Docker Desktop**, activez *Settings → Resources → WSL integration* pour votre distribution Ubuntu, puis exécutez les commandes de l'atelier dans WSL2. Sous macOS, installez Docker Desktop ou un moteur équivalent. Les commandes APT ci-dessus ciblent la VM Ubuntu du laboratoire et les hôtes de la famille Debian uniquement.

</details>

### Tâche 1 — Exécuter la prévalidation et créer `practice/readiness-report.txt`

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L00-01-workstation-readiness/practice/readiness-report.txt` (à créer).
- **Objectif :** vérifier Git, le client Docker, le daemon Docker, Docker Compose v2 et l'espace disque, puis enregistrer des preuves assainies.

1. **Lancer le script de prévalidation et enregistrer sa sortie.**

   ```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
   bash "$R/labs/L00-01-workstation-readiness/validation/preflight.sh" \
     | tee "$R/labs/L00-01-workstation-readiness/practice/readiness-report.txt"
   ```

   **Explication :**
   - `bash .../preflight.sh` exécute le script de référence.
   - Le tube `|` transmet sa sortie standard à `tee`.
   - `tee` affiche la sortie à l'écran et l'enregistre dans le fichier de rapport.
   - Le rapport doit rester assaini : n'y ajoutez pas de tokens, mots de passe ou variables secrètes.

2. **Vérifier la Tâche 1.** Confirmez que `PREFLIGHT: PASS` apparaît à la fin du fichier :

   ```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
   tail -n 3 "$R/labs/L00-01-workstation-readiness/practice/readiness-report.txt"
   ```

   **Explication :** `tail -n 3` affiche les trois dernières lignes pour vérifier rapidement le résultat final sans relire tout le rapport.

   Sortie attendue :

   ```text
   == Result ==
   PREFLIGHT: PASS
   ```

### Tâche 2 — Créer un script de prévalidation personnalisé dans `practice/`

- **Répertoire de travail :** `labs/L00-01-workstation-readiness/practice`.
- **Fichier cible :** `labs/L00-01-workstation-readiness/practice/preflight-custom.sh` (à créer).
- **Objectif :** ajouter un contrôle non intrusif de `curl` et `openssl`, afficher leurs versions et retourner un code non nul si un outil manque.

1. **Créer `preflight-custom.sh`** — copiez ce code :

   ```bash
   #!/usr/bin/env bash
   set -Eeuo pipefail

   for tool in curl openssl; do
     if command -v "$tool" >/dev/null 2>&1; then
       printf 'PASS  %s: %s\n' "$tool" "$("$tool" --version | head -n 1)"
     else
       printf 'FAIL  %s is missing from PATH\n' "$tool" >&2
       exit 1
     fi
   done
   printf 'CUSTOM PREFLIGHT: PASS\n'
   ```

   ```bash
   R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
   code "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh")
   chmod +x "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   <details>
   <summary>Alternative sans collage — heredoc en une fois</summary>

   ```bash
   cat <<'EOF' > "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   #!/usr/bin/env bash
   set -Eeuo pipefail
   for tool in curl openssl; do
     command -v "$tool" >/dev/null 2>&1 || { printf 'FAIL  %s missing\n' "$tool" >&2; exit 1; }
     printf 'PASS  %s: %s\n' "$tool" "$("$tool" --version | head -n 1)"
   done
   printf 'CUSTOM PREFLIGHT: PASS\n'
   EOF
   chmod +x "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   </details>

   **Explication :**
   - `cat <<'EOF' > fichier` crée le fichier à partir du bloc texte. Les quotes autour de `EOF` empêchent l'expansion prématurée des variables.
   - `#!/usr/bin/env bash` indique l'interpréteur.
   - `set -Eeuo pipefail` rend le script strict : arrêt sur erreur, erreur dans un pipeline et variables non définies.
   - `command -v` vérifie si l'exécutable est accessible via `PATH`.
   - `>/dev/null 2>&1` masque la sortie de la recherche ; le résultat est testé dans le `if`.
   - `--version | head -n 1` conserve la première ligne de version.
   - `>&2` envoie le message d'échec sur la sortie d'erreur ; `exit 1` signale l'échec au processus appelant.
   - `chmod +x` ajoute le droit d'exécution au fichier.

2. **Vérifier la Tâche 2.** Exécutez votre script :

   ```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
   bash "$R/labs/L00-01-workstation-readiness/practice/preflight-custom.sh"
   ```

   Sortie attendue (les versions dépendent du système) :

   ```text
   PASS  curl: curl 8.x.x ...
   PASS  openssl: OpenSSL 3.x.x ...
   CUSTOM PREFLIGHT: PASS
   ```

<details>
<summary>💡 Astuce — PowerShell / Windows WSL2</summary>

Sous Windows, exécutez cette étape dans votre shell Ubuntu WSL2 afin que `bash`, `curl` et `openssl` se comportent comme dans l'environnement Linux de la CI.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Que prouve `docker --version`, et que ne prouve-t-il pas ?
2. Quelle ligne de `readiness-report.txt` distingue un client fonctionnel d'un daemon accessible ?

Lancez le correcteur local sur votre répertoire `practice/` :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
python3 "$R/labs/L00-01-workstation-readiness/validation/verify.py" --target practice \
  | tee "$R/labs/L00-01-workstation-readiness/practice/validation-evidence.txt"
```

**Explication :**
- `python3 .../verify.py` exécute le correcteur de l'atelier.
- `--target practice` indique le répertoire contenant vos livrables.
- `tee` conserve une copie de la sortie pour constituer une preuve de validation.

Sortie attendue :

```text
[PASS] Task 1 — readiness-report.txt exists and passed preflight
[PASS] Task 1 — readiness-report.txt contains no sensitive tokens
[PASS] Task 2 — preflight-custom.sh has shebang, tool check, and exit status
LAB SCORE: 3/3 PASS
```

Une exécution réussie doit également laisser apparaître dans `readiness-report.txt` :

- la version Git ;
- la version du client Docker ;
- les informations du serveur/daemon Docker ;
- la version Docker Compose ;
- le système d'exploitation et l'architecture ;
- le résultat `PREFLIGHT: PASS`.

## 10. BREAK — Panne contrôlée

### Break A — Client CLI absent (PATH uniquement, opération sans danger)

Exécutez la prévalidation avec un `PATH` limité à un répertoire vide pour cette seule invocation :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
PATH="/usr/local/sbin" /usr/bin/bash "$R/labs/L00-01-workstation-readiness/validation/preflight.sh"; echo "exit=$?"
```

Appelez `bash` par son chemin absolu : avec `PATH=... bash`, la résolution de `bash` utilise le nouveau `PATH` et échoue (code 127) avant même que le script ne démarre.

**Résultat attendu :** le script s'exécute sous le `PATH` dégradé, signale que `git`, `docker` (et d'autres outils) sont introuvables, puis retourne un code non nul (`PREFLIGHT: FAIL`). Votre shell habituel n'est pas modifié : le nouveau `PATH` ne s'applique qu'à cette commande.

### Break B — Client présent, daemon inaccessible

Configurez le client pour utiliser un socket inexistant. Cette opération ne touche pas au moteur Docker réel :

```bash
DOCKER_HOST=unix:///nonexistent.sock docker info 2>&1 | tail -3; echo "exit=$?"
```

**Résultat attendu :**

```text
Cannot connect to the Docker daemon at unix:///nonexistent.sock. Is the docker daemon running?
```

Il s'agit du cas *client présent / moteur inaccessible*, différent du Break A.

⚠️ Ne désinstallez pas Docker, ne modifiez pas les services système et ne changez pas les permissions de l'hôte pour cet exercice.

## 11. FIX — Diagnostic et remédiation

Appliquez obligatoirement la chaîne de diagnostic :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

Exemples :

- `docker: command not found` indique un problème d'installation du client ou de `PATH`.
- Une erreur de connexion au daemon indique que le client existe, mais que le moteur est indisponible ou inaccessible.
- Une sous-commande Compose absente indique que le plugin Compose v2 n'est pas installé ou n'est pas détecté.

Les deux pannes précédentes sont limitées à l'invocation : aucune modification persistante n'est à annuler. Prouvez le retour à l'état normal en relançant les contrôles dans votre shell habituel :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
unset DOCKER_HOST   # si la variable a été définie dans votre session
docker info --format 'Server {{.ServerVersion}}'
bash "$R/labs/L00-01-workstation-readiness/validation/preflight.sh" | tail -3   # résultat attendu : PREFLIGHT: PASS
```

**Pourquoi ces commandes ?** `unset` retire une éventuelle variable persistante de la session ; la commande `docker info` vérifie le serveur réel ; le dernier pipeline confirme le résultat du contrôle complet.

## 12. EXPLAIN — Raisonnement d'ingénierie

Dans votre rapport, expliquez :

1. Pourquoi `docker --version` ne prouve-t-il pas que Docker est opérationnel ?
2. Quelle différence existe entre le client Docker et le daemon ?
3. Pourquoi une équipe de formation doit-elle collecter les preuves de l'environnement avant le démarrage d'un atelier ?
4. Quelles informations d'environnement faut-il enregistrer, et quelles informations sensibles faut-il exclure ?

## 13. CHALLENGE — Ingénierie autonome

Étendez le rapport de prévalidation avec un contrôle supplémentaire, non intrusif et adapté à votre système d'exploitation. Cette extension doit :

- échouer avec un message explicite si le prérequis est absent ;
- afficher la version ou l'état détecté lorsqu'il est disponible ;
- éviter d'imprimer des secrets d'environnement ;
- préserver des codes de sortie significatifs ;
- inclure une courte explication dans votre rapport.

Ne modifiez pas la solution de référence avant d'avoir remis votre propre implémentation.

## 14. SOLUTION — Implémentation de référence

Le script de référence est `validation/preflight.sh`. La solution du challenge indépendant appartient au formateur et n'est pas fournie dans le parcours apprenant.

## 15. CLEANUP — Nettoyage

Cet atelier ne crée aucune ressource cloud, aucun conteneur, aucune image et aucun identifiant. Supprimez toute surcharge temporaire de `PATH` et revenez à votre session shell normale.

## 16. Liste de contrôle des preuves

- [ ] Système d'exploitation et architecture enregistrés.
- [ ] Version Git enregistrée.
- [ ] Client Docker et serveur/daemon vérifiés.
- [ ] Docker Compose v2 vérifié.
- [ ] Panne contrôlée reproduite sans risque.
- [ ] Cause racine et remédiation documentées.
- [ ] Extension indépendante réalisée.
- [ ] Aucun identifiant ni secret dans les preuves.

## 17. Dépannage

| Symptôme | Preuve | Cause probable | Action suivante |
|---|---|---|---|
| Client Docker absent | `command -v docker` ne retourne rien | Docker non installé ou problème de PATH | Installer une distribution Docker prise en charge ou corriger PATH |
| Connexion au daemon impossible | `docker info` signale une erreur de connexion | Moteur arrêté ou accès indisponible | Démarrer Docker Engine/Desktop puis réessayer |
| Compose absent | `docker compose version` échoue | Plugin Compose v2 indisponible | Installer/activer Compose v2 |
| Permission refusée | Erreur d'accès au socket du daemon | Session/utilisateur sans accès | Suivre les recommandations Docker de la plateforme ; ne pas appliquer de permissions trop larges |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** [Run #47828759642](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759642) a exécuté la prévalidation sur le moteur Docker du runner, reproduit les scénarios de panne contrôlée et de récupération, puis téléversé des preuves assainies. Ce résultat valide uniquement le profil GitHub-hosted enregistré.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez l'atelier sur les deux snapshots propres :

| Profil | Exécution requise |
|---|---|
| WS-LINUX-2404 | Exécuter `bash `labs/L00-01-workstation-readiness/validation/preflight.sh`, les tests de panne contrôlée/récupération, puis `capture-vm-evidence.sh`. |
| WS-WIN11-WSL2 | Exécuter `capture-vm-evidence.ps1` depuis PowerShell ; ouvrir la distribution WSL2 et lancer la prévalidation Bash ainsi que les tests de panne/récupération contre le moteur Docker Desktop. |

**Commande de collecte Linux :**

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
bash "$R/labs/L00-01-workstation-readiness/validation/capture-vm-evidence.sh" /tmp/data2ai-evidence/L00-01/WS-LINUX-2404
```

**Commande de collecte Windows** (depuis la racine du dépôt, dans PowerShell) :

```powershell
.\labs\L00-01-workstation-readiness\validation\capture-vm-evidence.ps1 -OutputDirectory "$env:TEMP\data2ai-evidence\L00-01\WS-WIN11-WSL2"
```

L'utilitaire Windows vérifie Windows 11, Git, le client Docker, Compose v2, l'accessibilité du daemon Docker et la présence d'au moins une distribution WSL2. Exécutez également la prévalidation Bash à l'intérieur de cette distribution WSL2. Conservez le commit exact, l'identifiant du snapshot, les commandes, les résultats, la preuve de nettoyage et le manifeste SHA-256. Examinez les métadonnées de l'hôte avant tout partage.

**Critère d'acceptation :** les deux profils doivent réussir la prévalidation positive, la panne contrôlée, la récupération et le nettoyage. Un runner GitHub Actions ne remplace aucun des deux snapshots propres. Enregistrez honnêtement PASS/FAIL/BLOCKED/NOT RUN ; tant que les deux snapshots n'ont pas réussi, l'atelier reste **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L00-01/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant prouve que son poste est prêt, reproduit et diagnostique sans danger une panne contrôlée, restaure l'environnement, termine le challenge et remet un rapport de preuves expurgé de toute donnée sensible.
