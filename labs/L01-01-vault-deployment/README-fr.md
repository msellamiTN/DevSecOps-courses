# L01-01 — Déployer Vault dans un laboratoire isolé

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Fondations · **Durée cible :** 75 minutes

## 1. Scénario métier

L'équipe d'ingénierie SecureBank a besoin d'un service centralisé de gestion des secrets pour le développement local. Avant d'intégrer les applications, l'ingénieur plateforme doit déployer une instance Vault isolée, comprendre son cycle de vie et prouver que l'API n'est accessible que depuis le poste local.

> 🚀 **Projet de release — Phase 1/5 — Secrets à l'exécution.** L'API a besoin d'un identifiant de base de données, mais la politique interdit les secrets dans le code source, les couches d'image et les journaux. SecureBank utilise donc Vault. **Entrée :** un poste validé (phase 0). **Livrables :** un Vault dev sain, lié à l'interface loopback, ainsi que `compose-check.txt` et `vault-status.txt`. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Démarrer un serveur Vault de développement jetable avec Docker Compose, inspecter son état de santé et ses propriétés d'exécution, puis documenter pourquoi cet environnement ne doit jamais être utilisé en production.

> 📦 **Livrables attendus :**
> - `practice/compose-check.txt` — preuve de liaison loopback ;
> - `practice/vault-status.txt` — état du service, sans token ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

## 3. Objectifs pédagogiques

À la fin de l'atelier, vous serez capable de :

- expliquer à haut niveau le serveur Vault, son API, son stockage, le seal et l'authentification ;
- distinguer le mode développement d'un déploiement de production ;
- démarrer et inspecter un conteneur Vault local ;
- vérifier que le port publié sur l'hôte est lié uniquement à loopback ;
- identifier où le token root local de développement est stocké et comment il est protégé ;
- nettoyer l'environnement éphémère.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Learner[Poste ingénieur] -->|127.0.0.1:8200| API[API Vault]
  subgraph Docker
    API --> Dev[Serveur Vault 2.2.2 en mode dev]
    Dev --> Mem[Stockage en mémoire]
    Dev --> Auth[Token root de développement]
  end
  API -. aucune liaison publique .-> Internet[(Réseau externe)]
```

Le port Vault est lié à `127.0.0.1`, et non à `0.0.0.0` sur l'hôte. Le serveur de développement utilise un stockage éphémère en mémoire ; son initialisation et son déverrouillage (unseal) sont automatiques.

## 5. Prérequis

- Git et Docker CLI.
- Docker Engine/Desktop et le plugin Docker Compose.
- Shell compatible Bash.
- OpenSSL, Python 3 et curl pour la manipulation locale des tokens/identifiants et les contrôles API.
- Dépôt cloné localement.

## 6. Environnement de départ

Répertoire d'environnement partagé : `labs/module-01-vault`/`.

Fichiers importants :

- `compose.yaml`
- `scripts/start.sh`
- `scripts/cleanup.sh`
- `.env.example`

Le fichier réel `.env` est généré localement et ignoré par Git. Il contient un token root aléatoire réservé au développement et doit être créé avec des permissions restrictives.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Op as Opérateur
    participant CP as docker compose
    participant V as Vault (dev)
    participant API as API Vault :8200
    Op->>CP: scripts/start.sh
    CP->>V: démarre le conteneur vault
    V->>V: init + descellement auto (mode dev)
    Op->>API: GET /v1/sys/health
    API-->>Op: sealed=false, initialized=true
```

Vault centralise l'accès aux secrets à travers des requêtes API authentifiées et l'évaluation de politiques. Un déploiement de production exige une conception rigoureuse du backend de stockage, du mécanisme de seal, de TLS, de l'authentification, de l'audit, de la disponibilité, des sauvegardes, de la reprise et des contrôles opérationnels.

Cet atelier utilise volontairement le mode développement pour réduire les difficultés d'installation. Il ne représente pas une architecture de production :

- le stockage est en mémoire et disparaît à l'arrêt du conteneur ;
- l'initialisation et le déverrouillage sont automatiques ;
- le token root est une commodité d'amorçage ;
- aucune configuration de TLS de production, haute disponibilité, stockage durable ou audit n'est fournie.

> ⚠️ **Règle de sécurité :** ne réutilisez jamais le token root de développement dans une application, un dépôt, un ticket ou un rapport.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Créer votre branche de travail et démarrer Vault

- **Répertoire de travail :** racine du dépôt, puis `labs/module-01-vault`/`.
- **Fichier cible :** `labs/L01-01-vault-deployment/practice/compose-check.txt` (à créer).

1. **Créer une branche et un espace de travail.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L01-01 2>/dev/null || git switch practice/L01-01   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice"
   ```

   **Explication :** `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs. `mkdir -p` crée le répertoire de preuves sans échouer s'il existe déjà.

2. **Démarrer le conteneur Vault isolé et enregistrer la configuration Compose résolue.**

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"   # anchored — works from any directory
   bash ./scripts/start.sh
   docker compose config > "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/compose-check.txt"
   ```

   **Explication :**
   - `cd` entre dans le répertoire de l'environnement Vault partagé.
   - `bash ./scripts/start.sh` exécute le script d'amorçage qui prépare l'environnement local puis démarre le service.
   - `docker compose config` affiche la configuration Compose résolue après traitement des variables et fichiers.
   - `>` redirige cette sortie vers le fichier de preuve. Ce fichier permet de vérifier la configuration effective sans recopier le contenu du fichier secret `.env`.

3. **Vérifier la Tâche 1 :** confirmer la liaison loopback `127.0.0.1:8200`.

   ```bash
   grep -n "127.0.0.1" "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/compose-check.txt"
   ```

   **Explication :** `grep -n` recherche la chaîne et affiche le numéro de ligne. La configuration doit montrer une publication sur `127.0.0.1`, pas sur toutes les interfaces.

4. **Lancez l'interface web Portainer pour visualiser la stack.** `start.sh` a aussi démarré le conteneur `data2ai-portainer` (service défini dans `compose.yaml`) :

   ```bash
   docker compose ps portainer   # doit afficher "running"
   docker logs data2ai-portainer 2>&1 | grep setup_token   # requis à la première connexion
   hostname -I | cut -d' ' -f1   # IP de la VM pour l'accès depuis l'hôte
   ```

   Dans le navigateur, ouvrez **`https://localhost:9443`** depuis la VM, ou **`https://<ip-de-la-vm>:9443`** depuis l'hôte (IP affichée par la commande ci-dessus ; certificat auto-signé — acceptez l'avertissement). Alternative `localhost` à chaud sans reload : `vagrant ssh devsec -- -L 9443:localhost:9443`. À la première visite, collez le `setup_token` affiché par la commande ci-dessus, puis créez le mot de passe admin local. Ensuite **Home → local** liste `data2ai-vault-lab` : cliquez dessus pour l'état, les logs et les stats en direct. Gardez cet onglet — les conteneurs de tous les labs suivants y apparaîtront aussi.

### Tâche 2 — Inspecter la santé de Vault, son statut et l'isolation de `.env`

- **Répertoire de travail :** `labs/module-01-vault`/`.
- **Fichier cible :** `labs/L01-01-vault-deployment/practice/vault-status.txt` (à créer).

1. **Capturer le statut Vault, l'état du conteneur et la preuve d'exclusion de `.env`.** Ne copiez jamais le contenu de `.env`.

   ```bash
   {
     docker compose ps
     docker compose exec -T vault vault status
     git check-ignore -v .env
   } > "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/vault-status.txt"
   ```

   **Explication :**
   - `docker compose ps` affiche l'état des services Compose.
   - `docker compose exec -T vault vault status` exécute `vault status` dans le conteneur ; `-T` désactive l'allocation d'un pseudo-terminal, ce qui convient à une redirection.
   - `git check-ignore -v .env` indique quelle règle ignore le fichier local.
   - Les accolades regroupent les trois commandes et leur sortie est enregistrée dans le rapport.
   
2. **Inspecter le point de santé API depuis l'hôte.**

   ```bash
   curl -i http://127.0.0.1:8200/v1/sys/health
   ```

   **Explication :** `curl -i` envoie une requête HTTP GET et affiche les en-têtes ainsi que le corps de réponse. Le point `/v1/sys/health` expose l'état de santé Vault. Vérifiez le code HTTP et interprétez-le avec l'état du serveur.

<details>
<summary>💡 Astuce — masquer les tokens dans les journaux</summary>

Le mode développement Vault peut afficher le token root initial dans la sortie de démarrage. Ne publiez jamais les journaux du conteneur et ne copiez jamais `VAULT_DEV_ROOT_TOKEN_ID` dans des notes, une conversation ou Git. Les preuves de cet atelier doivent être assainies.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Pourquoi la liaison de Vault à `127.0.0.1` est-elle importante sur une VM partagée ou distante ?
2. Quelle preuve montre que le token root de développement n'a pas été divulgué dans votre rapport ?

Depuis la racine du dépôt, lancez le correcteur local :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-01-vault-deployment/practice/validation-evidence.txt"
```

**Explication :** le script Python contrôle les livrables dans `practice`. `tee` affiche le résultat et l'enregistre dans le fichier de preuves pour audit ultérieur.

Sortie attendue :

```text
[PASS] Task 1 — compose-check.txt verifies loopback 127.0.0.1:8200 binding
[PASS] Task 1 — compose-check.txt has no leaked root token
[PASS] Task 2 — vault-status.txt confirms initialized=true, sealed=false, and .env ignored
[PASS] Task 2 — vault-status.txt has no leaked root token
LAB SCORE: 4/4 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Arrêtez le service Vault :**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose stop vault
```

**Étape 2 — Prouvez que le service est arrêté (deux signaux) :**

```bash
docker compose exec -T vault vault status; echo "exit=$?"
curl -s -o /dev/null -w "health -> %{http_code}\n" http://127.0.0.1:8200/v1/sys/health || true
```

**Explication :**
- `docker compose stop vault` arrête le service sans supprimer le conteneur.
- La commande `exec` doit échouer car le conteneur n'est plus en fonctionnement.
- `curl -s` réduit la sortie ; `-o /dev/null` ignore le corps ; `-w` affiche le code HTTP.
- `|| true` évite que le shell interrompe l'exercice lorsque curl ne peut pas joindre le service.

**Résultat attendu :** curl indique `000` ou une connexion refusée et la commande `exec` échoue. Il s'agit d'un service arrêté, et non d'un problème d'authentification ou de politique. Notez la différence entre ces symptômes.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Redémarrez le service :**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose start vault
docker compose ps
```

**Étape 2 — Confirmez que Vault répond à nouveau :**

```bash
docker compose exec -T vault vault status
curl -s -o /dev/null -w "health -> %{http_code}\n" http://127.0.0.1:8200/v1/sys/health
```

**Attendu :** `vault status` affiche le tableau de scellement et le health renvoie `200`.

**Explication :** `start` redémarre le conteneur existant ; `ps` permet de contrôler son état ; `vault status` vérifie que Vault a retrouvé un état opérationnel.

Utilisez la chaîne de dépannage obligatoire :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

Documentez le symptôme avant correction, la preuve observée, la cause racine et le résultat après redémarrage.

## 12. EXPLAIN — Raisonnement d'ingénierie

1. Pourquoi un serveur en mode développement ne fournit-il pas une durabilité de niveau production ?
2. Que signifient `initialized` et `unsealed` ?
3. Pourquoi le token root est-il inadapté à l'authentification d'une application ?
4. Quel risque est réduit en liant le port hôte à loopback ?
5. Quels contrôles supplémentaires sont obligatoires pour un service Vault de production ?

## 13. CHALLENGE — Ingénierie autonome

Adaptez le contrôle de santé Compose afin d'exposer clairement un état unhealthy lorsque Vault est arrêté. Démontrez la transition de healthy vers unhealthy, puis le retour à healthy. N'élargissez pas la liaison du port hôte.

**Critères d'acceptation :**

- le health check utilise le point de statut Vault ou son CLI ;
- l'échec est observable via `docker compose ps` ;
- le rétablissement est observable après redémarrage ;
- aucun token root n'est affiché ni versionné.

## 14. SOLUTION — Implémentation de référence

L'implémentation de référence partagée se trouve dans `labs/module-01-vault/compose.yaml` et `scripts/start.sh`. La solution du challenge indépendant reste réservée au formateur.

## 15. CLEANUP — Nettoyage

Depuis `labs/module-01-vault`/`, exécutez :

```bash
bash ./scripts/cleanup.sh
```

Ce script supprime le conteneur, le token root généré et les identifiants AppRole locaux.

## 16. Liste de contrôle des preuves

- [ ] Conteneur Vault démarré.
- [ ] Statut initialized/unsealed capturé sans secret.
- [ ] Liaison loopback vérifiée.
- [ ] Fichier `.env` ignoré par Git.
- [ ] Arrêt/redémarrage contrôlé reproduit.
- [ ] Challenge terminé.
- [ ] Nettoyage vérifié.

## 17. Dépannage

| Symptôme | Preuve | Cause probable | Action |
|---|---|---|---|
| Daemon Docker indisponible | `docker info` échoue | Docker Engine arrêté | Démarrer Docker Desktop/Engine |
| Port déjà utilisé | Compose signale une erreur de bind | Un autre processus utilise 8200 | Identifier le processus ; l'arrêter ou adapter le mapping du port du laboratoire |
| Vault unhealthy | `docker compose logs vault` | Problème de démarrage ou de configuration | Examiner les journaux sans exposer de variables secrètes ; ne pas désactiver le health check |
| API inaccessible | Erreur de connexion curl | Conteneur arrêté ou mapping incorrect | Examiner l'état Compose et la liaison loopback |
| Permission sur `.env` | Accès au fichier refusé | Permissions restrictives | Conserver le mode 0600 ; ne pas élargir inutilement les accès |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 4/4 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L01-01/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant déploie et inspecte Vault, démontre une panne contrôlée du service et sa récupération, explique les limites du mode développement et supprime toutes les ressources éphémères.
