# L01-03 — Intégrer une application conteneurisée avec Vault

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Praticien · **Durée cible :** 105 minutes

## 1. Scénario métier

L'API de transactions SecureBank a besoin d'un identifiant de base de données à l'exécution. L'équipe plateforme interdit les secrets dans le code source, les couches de conteneur, les fichiers d'environnement versionnés et les journaux applicatifs.

> 🚀 **Projet de release — Phase 1/5 — Secrets à l'exécution.** Il faut boucler le scénario : l'application conteneurisée s'authentifie avec AppRole, lit l'identifiant DB, masque sa valeur dans la sortie et révoque son propre token. **Entrée :** fichiers de politique et AppRole (L01-02). **Livrables :** `app.py` et `app-output.txt`, qui montrent la récupération à l'exécution avec `[REDACTED]`. C'est le modèle à suivre pour les services SecureBank. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Exécuter une application conteneurisée minimale qui s'authentifie auprès de Vault avec AppRole, récupère à l'exécution un enregistrement de base de données KV v2 et prouve que le mot de passe n'apparaît pas dans la sortie de l'application.

> 📦 **Livrables attendus :** `practice/app.py` (client AppRole fonctionnel), `practice/app-output.txt` (preuve d'exécution avec secret masqué), `practice/validation-evidence.txt` (sortie du correcteur).

## 3. Objectifs pédagogiques

- Expliquer la différence entre secrets au build et secrets à l'exécution.
- Authentifier une application au moyen d'AppRole.
- Récupérer un secret KV v2 avec l'API HTTP Vault.
- Garder les identifiants applicatifs hors de l'image et monter les fichiers en lecture seule.
- Exécuter l'application avec une identité non-root et des privilèges de conteneur réduits.
- Expliquer les limites d'un SecretID distribué par fichier et proposer une alternative de workload identity pour la production.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Creds[Fichiers locaux d'identifiants AppRole] -->|montage lecture seule| App[Conteneur Python SecureBank]
  App -->|connexion AppRole| Vault[API Vault]
  Vault -->|token à durée courte| App
  App -->|lecture KV v2| Vault
  Vault -->|nom utilisateur + mot de passe| App
  App -->|sortie masquée uniquement| Evidence[Preuves du laboratoire]
```

Le token root n'est pas monté dans le conteneur applicatif. L'application reçoit uniquement son RoleID et son SecretID à usage unique.

## 5. Prérequis

- L01-01 et L01-02 terminés.
- Conteneur Vault en fonctionnement.
- Fichiers `.app-credentials/role_id` et `.app-credentials/secret_id` présents.
- Docker BuildKit / plugin Docker Compose disponible.

## 6. Environnement de départ

- `labs/module-01-vault/app/Dockerfile`
- `labs/module-01-vault/app/app.py`
- `labs/module-01-vault/compose.yaml`

L'exemple Python utilise uniquement la bibliothèque standard. L'image utilise par défaut l'UID/GID 10001. Compose remplace ces valeurs par l'UID/GID non-root de l'hôte, enregistrés dans le fichier `.env` ignoré par Git, afin que les fichiers d'identifiants montés restent lisibles sans élargir leurs permissions.

Le conteneur conserve néanmoins un système de fichiers en lecture seule, les capacités Linux supprimées, l'option no-new-privileges et un petit système de fichiers temporaire.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant App as app.py
    participant V as Vault :8200
    participant KV as secret KV v2
    App->>V: POST /v1/auth/approle/login
    V-->>App: token client
    App->>KV: GET /v1/secret/data/securebank/db
    KV-->>App: username + password [REDACTED]
    App->>V: POST /v1/auth/token/revoke-self
    V-->>App: token révoqué — moindre privilège honoré
```

Un secret doit être récupéré à l'exécution via un canal authentifié et autorisé. Intégrer un secret dans une image le rend accessible à toute personne capable d'inspecter les couches de l'image ou les métadonnées de build. Le passage de secrets par les arguments de ligne de commande ou les journaux peut également les exposer.

AppRole est utilisé ici pour enseigner l'authentification machine. En production, privilégiez un mécanisme natif d'identité tel que Kubernetes auth, JWT/OIDC ou l'identité de workload cloud, selon le contexte. Si AppRole est utilisé, la distribution, le wrapping, le stockage, le renouvellement et la révocation du SecretID doivent être conçus explicitement.

> 📝 **Variante du support de cours (lab 01.4) :** le support étend cette intégration avec **Vault Agent** (sidecar qui s'authentifie, rend le secret dans un fichier et renouvelle le token afin que l'application ne gère jamais elle-même l'authentification). Ici, l'application appelle directement Vault pour observer tout le cycle AppRole login → lecture → revoke-self. La rotation via Vault Agent est prévue dans un atelier ultérieur.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Implémenter la récupération Vault à l'exécution dans `practice/app.py`

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L01-03-vault-app-integration/practice/app.py` (à créer à partir de `starter/app.py.template`).
- **Objectif :** s'authentifier via `/v1/auth/approle/login`, lire `secret/data/securebank/db`, afficher `Database password: [REDACTED]` et appeler `/v1/auth/token/revoke-self`.

1. **Créer votre branche et `practice/app.py`** — copiez ce squelette :

   ```bash
   git checkout -b practice/L01-03
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice"
   ```

   ```python
   #!/usr/bin/env python3
   """L01-03: complete the TODO sections below."""
   from __future__ import annotations

   import json
   import os
   import urllib.request
   from pathlib import Path


   def vault_request(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None) -> dict:
       headers = {"Content-Type": "application/json"}
       if token:
           headers["X-Vault-Token"] = token
       data = json.dumps(payload).encode("utf-8") if payload is not None else None
       req = urllib.request.Request(url, data=data, headers=headers, method=method)
       with urllib.request.urlopen(req, timeout=5) as resp:
           body = resp.read().decode("utf-8")
           return json.loads(body) if body else {}


   def main() -> int:
       vault_addr = os.environ["VAULT_ADDR"].rstrip("/")
       kv_path = os.environ["VAULT_KV_PATH"].lstrip("/")
       role_id = Path(os.environ["VAULT_ROLE_ID_FILE"]).read_text(encoding="utf-8").strip()
       secret_id = Path(os.environ["VAULT_SECRET_ID_FILE"]).read_text(encoding="utf-8").strip()

       # TODO Task 1: POST to f"{vault_addr}/v1/auth/approle/login" with role_id and secret_id
       # TODO Task 2: GET f"{vault_addr}/v1/{kv_path}" using X-Vault-Token
       # TODO Task 3: POST to f"{vault_addr}/v1/auth/token/revoke-self"
       raise NotImplementedError("Complete Tasks 1-3 in practice/app.py")


   if __name__ == "__main__":
       raise SystemExit(main())
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py")
   ```

   ??? "Raccourci — copier le squelette prêt à l'emploi au lieu de coller"
       ```bash
       cp "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/starter/app.py.template" \
         "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"
       ```

   **Explication :** la branche isole votre travail ; `mkdir -p` prépare le répertoire ; le squelette fournit `vault_request()` pour ne réécrire que les trois opérations.

2. **Modifier `practice/app.py`** (`code` à nouveau). Remplacez les trois blocs `# TODO` par l'implémentation complète ci-dessous — connexion AppRole, lecture KV v2, révocation du token. Le mot de passe n'est jamais affiché, seulement `[REDACTED]` :

   ```python
   #!/usr/bin/env python3
   """L01-03: AppRole login + KV v2 read + token self-revocation (stdlib only)."""
   from __future__ import annotations

   import json
   import os
   import urllib.request
   from pathlib import Path


   def vault_request(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None) -> dict:
       headers = {"Content-Type": "application/json"}
       if token:
           headers["X-Vault-Token"] = token
       data = json.dumps(payload).encode("utf-8") if payload is not None else None
       req = urllib.request.Request(url, data=data, headers=headers, method=method)
       with urllib.request.urlopen(req, timeout=5) as resp:
           body = resp.read().decode("utf-8")
           return json.loads(body) if body else {}


   def main() -> int:
       vault_addr = os.environ["VAULT_ADDR"].rstrip("/")
       kv_path = os.environ["VAULT_KV_PATH"].lstrip("/")
       role_id = Path(os.environ["VAULT_ROLE_ID_FILE"]).read_text(encoding="utf-8").strip()
       secret_id = Path(os.environ["VAULT_SECRET_ID_FILE"]).read_text(encoding="utf-8").strip()

       login = vault_request(
           f"{vault_addr}/v1/auth/approle/login",
           method="POST",
           payload={"role_id": role_id, "secret_id": secret_id},
       )
       client_token = login.get("auth", {}).get("client_token")
       if not client_token:
           raise RuntimeError("AppRole login response contained no client token")
       print("APPROLE_LOGIN: PASS")

       secret = vault_request(f"{vault_addr}/v1/{kv_path}", token=client_token)
       fields = secret.get("data", {}).get("data", {})
       username = fields.get("username")
       password = fields.get("password")
       if not username or not password:
           raise RuntimeError("Expected database fields missing from KV v2 response")
       print("KV_V2_READ: PASS")
       print(f"Database username: {username}")
       print("Database password: [REDACTED]")

       vault_request(f"{vault_addr}/v1/auth/token/revoke-self", method="POST", payload={}, token=client_token)
       print("TOKEN_REVOKE: PASS")
       return 0


   if __name__ == "__main__":
       raise SystemExit(main())
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py")
   ```

   ??? "Référence — la baseline vit dans labs/module-01-vault/app/app.py"
       L'image du conteneur embarque le même flux dans `labs/module-01-vault/app/app.py`. Comparez le vôtre — les marqueurs requis sont `APPROLE_LOGIN`, `KV_V2_READ`, `TOKEN_REVOKE`, `Database username:` et `Database password: [REDACTED]`.

3. **Vérifier la syntaxe Python.**

   ```bash
   python3 -m py_compile "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py"
   ```

   **Explication :** `py_compile` compile le fichier sans exécuter l'application. L'absence de sortie et un code de retour nul indiquent que la syntaxe est correcte.

### Tâche 2 — Construire et exécuter le conteneur avec votre `practice/app.py`

- **Répertoire de travail :** `labs/module-01-vault`/`.
- **Fichier cible :** `labs/L01-03-vault-app-integration/practice/app-output.txt` (à créer).

1. **Construire et exécuter le conteneur non-root et en lecture seule.**

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
   docker compose --profile application build app
   docker compose --profile application run --rm \
     -v "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py:/app/app.py:ro" \
     app | tee "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app-output.txt"
   ```

   **Explication :**
   - `docker compose --profile application build app` active le profil applicatif et construit l'image du service `app`.
   - `run --rm` lance un conteneur ponctuel et le supprime après son arrêt.
   - `-v ...:/app/app.py:ro` monte votre fichier Python dans le conteneur en lecture seule (`ro`).
   - `tee` affiche et enregistre la sortie dans le fichier de preuve.

   Le SecretID est configuré pour une seule utilisation. Pour répéter l'exercice, exécutez `bash ./scripts/configure-approle.sh` afin d'émettre un nouveau SecretID à usage unique.

??? tip "💡 Astuce — consulter la référence uniquement après votre tentative"
    Si vous êtes bloqué sur le payload JSON `urllib`, inspectez `labs/module-01-vault/app/app.py` après avoir tenté votre propre implémentation. Ne copiez pas de credentials dans votre code.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Pourquoi une lecture Vault à l'exécution est-elle plus sûre que l'intégration du secret dans l'image au moment du build ?
2. Quelle preuve dans `app-output.txt` démontre que le mot de passe a été récupéré sans être divulgué ?

Depuis la racine du dépôt, lancez le correcteur :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/validation-evidence.txt"
```

Sortie attendue :

```text
[PASS] Task 1 — practice/app.py compiles and implements AppRole login + revoke-self
[PASS] Task 2 — app-output.txt records PASS markers and [REDACTED] password
[PASS] Task 2 — app-output.txt contains no leaked token or password
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Masquez le fichier SecretID.** Ne le supprimez pas : renommez-le afin de pouvoir le restaurer :

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
mv .app-credentials/secret_id .app-credentials/secret_id.bak
```

**Étape 2 — Lancez l'application et observez l'échec de connexion :**

```bash
docker compose --profile application run --rm \
  -v "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py:/app/app.py:ro" app 2>&1 | tail -5; echo "exit=$?"
```

**Explication :** `mv` retire temporairement le fichier attendu de son emplacement ; le montage de credentials ne fournit donc plus le SecretID. Le pipeline affiche les dernières lignes de l'erreur pour identifier l'étape défaillante.

**Résultat attendu :** l'application échoue à l'étape `APPROLE_LOGIN` (identifiants absents/invalides, HTTP 400/403). N'affichez et ne copiez jamais le vrai SecretID dans la transcription du terminal ou les preuves.

**Autre panne possible :** consommez le SecretID à usage unique une première fois, puis relancez l'application sans en générer un nouveau. La deuxième exécution doit être rejetée puisque le SecretID a déjà été consommé.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez le fichier d'identifiants :**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
mv .app-credentials/secret_id.bak .app-credentials/secret_id 2>/dev/null || true
```

**Étape 2 — Regénérez un SecretID à usage unique :**

```bash
bash ./scripts/configure-approle.sh
```

**Étape 3 — Relancez l'application :**

```bash
docker compose --profile application run --rm \
  -v "$(git rev-parse --show-toplevel)/labs/L01-03-vault-app-integration/practice/app.py:/app/app.py:ro" app | tail -5
```

**Attendu :** `APPROLE_LOGIN`, `KV_V2_READ`, `TOKEN_REVOKE` tous `PASS`.

Utilisez la chaîne de dépannage et expliquez si l'échec se produit avant l'authentification, pendant l'authentification ou lors de l'autorisation de lecture du secret.

## 12. EXPLAIN — Raisonnement d'ingénierie

1. Pourquoi un montage en lecture seule est-il préférable à la copie des identifiants dans l'image ?
2. Pourquoi l'application n'a-t-elle pas besoin du token root ?
3. Quels risques subsistent lorsqu'un SecretID est distribué sous forme de fichier local ?
4. Pourquoi masquer le mot de passe dans les journaux est-il nécessaire mais insuffisant ?
5. Comment Kubernetes auth ou une identité de workload cloud modifierait-il le processus d'amorçage ?

## 13. CHALLENGE — Ingénierie autonome

Modifiez l'application pour récupérer une deuxième valeur de configuration, autorisée séparément, sans afficher sa valeur. Prouvez qu'une identité sans la politique nécessaire ne peut pas la récupérer.

**Critères d'acceptation :**

- aucun secret dans le code source, le Dockerfile, les arguments de build ou les journaux ;
- aucun token root dans l'environnement applicatif ;
- capacités de politique minimales ;
- test d'autorisation négatif ;
- preuves masquées et risque résiduel documenté.

## 14. SOLUTION — Implémentation de référence

L'application de base et le Dockerfile sont dans `labs/module-01-vault/app`/`. La solution du challenge indépendant est réservée au formateur.

## 15. CLEANUP — Nettoyage

Depuis `labs/module-01-vault`/` :

```bash
bash ./scripts/cleanup.sh
```

Le script tente de révoquer le SecretID local, supprime les conteneurs et efface les credentials locaux ainsi que le token de développement généré.

## 16. Liste de contrôle des preuves

- [ ] Image applicative construite.
- [ ] Connexion AppRole à l'exécution réussie.
- [ ] Lecture KV v2 réussie.
- [ ] Mot de passe et token non affichés.
- [ ] Contrôles non-root et lecture seule inspectés.
- [ ] Échec d'authentification contrôlé reproduit.
- [ ] Challenge indépendant terminé.
- [ ] Nettoyage vérifié.

## 17. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| L'application ne joint pas Vault | Nom de service ou réseau conteneur incorrect | Utiliser `http://vault:8200` dans le réseau Compose |
| Connexion AppRole rejetée | SecretID absent, expiré ou déjà consommé | Reconfigurer AppRole pour générer un nouveau SecretID à usage unique |
| Lecture KV refusée | La politique n'autorise pas le chemin demandé | Inspecter le chemin de données KV v2 et la politique |
| Permission refusée sur le fichier credential | Problème de montage ou de mode de fichier | Vérifier les permissions locales et le montage en lecture seule |
| Application arrêtée avec champs manquants | Schéma du secret ou chemin KV incorrect | Inspecter les noms de clés sans afficher les valeurs secrètes |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L01-03/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant intègre l'application avec Vault, prouve l'authentification à l'exécution et la récupération du secret en moindre privilège, diagnostique un échec d'authentification, explique les risques résiduels et nettoie l'environnement.
