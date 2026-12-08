# L01-02 — Configurer KV v2, AppRole et les politiques de moindre privilège

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Praticien · **Durée cible :** 120 minutes

## 1. Scénario métier

SecureBank a placé les secrets de base de données et d'intégration de paiement dans un service centralisé. L'équipe applicative doit recevoir uniquement l'identifiant de base de données dont elle a besoin. Elle ne doit ni lire les secrets de paiement ni administrer Vault.

> 🚀 **Projet de release — Phase 1/5 — Secrets à l'exécution.** Vault est opérationnel ; il faut maintenant donner à l'application une *identité machine* autorisée à lire un seul chemin, et rien d'autre. **Entrée :** Vault démarré (L01-01). **Livrables :** un moteur KV v2, une ACL de moindre privilège, le RoleID AppRole et un SecretID à usage unique — les fichiers d'identifiants consommés par l'application de L01-03. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Activer KV v2, créer des secrets synthétiques SecureBank, définir une politique ACL de portée étroite, configurer une AppRole avec un SecretID à durée de vie courte et à usage unique, puis prouver les accès autorisés et refusés.

> 📦 **Livrables attendus :**
> - `practice/policy-check.txt` — preuve du moindre privilège ;
> - `practice/approle-check.txt` — preuves d'accès positif et négatif ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

## 3. Objectifs pédagogiques

- Expliquer les différences de chemins API entre KV v1 et KV v2.
- Lire et interpréter les capacités d'une politique ACL Vault.
- Configurer l'authentification AppRole pour un workload machine.
- Distinguer RoleID, SecretID et token client.
- Appliquer des contraintes TTL et de nombre d'utilisations au cycle de vie du SecretID et du token.
- Prouver le moindre privilège par des tests positifs et négatifs.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Admin[Administrateur du laboratoire / token root] -->|configuration| Vault[Vault]
  Vault --> KV[Moteur de secrets KV v2]
  Vault --> Policy[Politique ACL app-read]
  App[Identité du workload SecureBank] -->|RoleID + SecretID AppRole| Auth[Authentification AppRole]
  Auth -->|token client à durée courte| Policy
  Policy -->|lecture seule| DB[(securebank/db)]
  Policy -. refus .-> Pay[(securebank/payments)]
```

L'administrateur configure Vault avec une identité privilégiée. L'application utilise une identité AppRole distincte et obtient un token client limité par les politiques et TTL de son rôle.

## 5. Prérequis

- Environnement L01-01 en fonctionnement.
- Python 3 et OpenSSL sur l'hôte.
- Plugin Docker Compose.
- Aucun secret réel ni identité de production.

## 6. Environnement de départ

Fichiers concernés :

- `labs/module-01-vault/policies/app-read.hcl`
- `labs/module-01-vault/scripts/configure-approle.sh`
- `labs/module-01-vault/scripts/validate-approle.sh`

Les scripts créent des valeurs secrètes synthétiques et aléatoires. Le SecretID AppRole est écrit dans un répertoire local ignoré par Git avec des permissions restrictives. Il ne doit jamais être versionné.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Adm as Admin
    participant V as Vault
    participant App as Application
    participant KV as secret/data/securebank/db
    Adm->>V: policy write app-read (lecture seule)
    Adm->>V: enable approle + création du rôle
    App->>V: POST /v1/auth/approle/login (role_id + secret_id)
    V-->>App: token (politique app-read)
    App->>KV: GET secret (X-Vault-Token)
    alt chemin autorisé
        KV-->>App: identifiants db
    else autre chemin
        KV-->>App: 403 refusé
    end
```

KV v2 stocke des versions des données secrètes et expose des chemins API distincts pour les données et les métadonnées. Une politique ACL qui autorise la lecture d'un secret KV v2 doit utiliser le chemin `secret/data/...`.

AppRole est une méthode d'authentification destinée aux machines :

- **RoleID :** identifie le rôle ;
- **SecretID :** fonctionne comme un justificatif utilisé pour s'authentifier ;
- **Token client :** est retourné après une connexion réussie et porte les politiques et contraintes TTL du rôle.

Un SecretID à usage unique convient à cette démonstration contrôlée, mais sa distribution est une étape critique pour la sécurité. En production, utilisez un mécanisme sécurisé de distribution ou de response wrapping, des TTL courts, la rotation et des contrôles d'identité du workload. N'intégrez jamais un SecretID dans une image ou dans le code source.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Écrire votre politique HCL de moindre privilège dans `practice/`

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L01-02-vault-approle-policy/practice/app-read.hcl` (à créer).
- **Objectif :** accorder `read` uniquement sur `secret/data/securebank/db` (jamais sur `secret/*`).

1. **Créer votre branche et le fichier de politique.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L01-02 2>/dev/null || git switch practice/L01-02   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice"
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


   Créez `practice/app-read.hcl` — copiez ce code :

   ```hcl
   path "secret/data/securebank/db" {
     capabilities = ["read"]
   }
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
   ```

   <details>
   <summary>⚡ **Raccourci** — écrire le fichier sans éditeur</summary>

   ```bash
   cat > "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl" <<'EOF'
   path "secret/data/securebank/db" {
     capabilities = ["read"]
   }
   EOF
   ```

   </details>

   **Explication :**
   - La branche isole votre exercice.
   - `mkdir -p` crée le répertoire de livrables.
   - La politique HCL n'accorde que `read` sur `secret/data/securebank/db`.
   - Le bloc `path` cible exactement le chemin de données du secret DB.
   - `capabilities = ["read"]` n'accorde que la lecture ; aucune écriture, suppression, liste ou administration n'est accordée.

2. **Appliquer la politique à Vault et configurer AppRole.**

   ```bash
   cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
   bash ./scripts/configure-approle.sh
   docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
     < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
   ```

   **Explication :**
   - `cd` positionne le shell dans l'environnement Vault partagé.
   - `configure-approle.sh` prépare les secrets synthétiques, le moteur KV v2, la politique/rôle de base et les identifiants locaux selon le script de référence.
   - `docker compose exec -T vault` exécute la commande dans le conteneur Vault sans pseudo-terminal.
   - `sh -c` lance un shell dans le conteneur ; il exporte le token de développement uniquement dans cet environnement de commande, puis exécute `vault policy write`.
   - Le tiret `-` indique à Vault de lire la politique depuis l'entrée standard ; la redirection `<` transmet le fichier HCL créé à l'étape précédente.

   ⚠️ Le token root n'est pas affiché par cette commande, mais reste un secret privilégié. Ne le copiez jamais dans le fichier HCL, les rapports ou le dépôt.

### Tâche 2 — Valider les autorisations positives et négatives

- **Répertoire de travail :** `labs/module-01-vault`/`.
- **Fichier cible :** `labs/L01-02-vault-approle-policy/practice/validation-output.txt` (à créer).

1. **Lancer le validateur AppRole et enregistrer sa sortie assainie.**

   ```bash
   bash ./scripts/validate-approle.sh | tee "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/validation-output.txt"
   ```

   Le validateur crée un SecretID temporaire distinct pour son propre test, puis le détruit. Il préserve ainsi le SecretID à usage unique de l'application qui sera consommé dans L01-03.

<details>
<summary>💡 Astuce — chemin de politique KV v2</summary>

KV v2 stocke les données secrètes sous `secret/data/...` et les métadonnées sous `secret/metadata/...`. Une politique définie sur `path "secret/securebank/db"` sera refusée avec `403 permission denied`, car le chemin API de données est incorrect.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Quel composant du chemin KV v2 (`data/`) doit apparaître dans la politique ACL, et pourquoi ?
2. Quelle différence existe entre une *lecture refusée* (politique) et un *secret absent* (chemin) ?

Depuis la racine du dépôt, lancez le correcteur :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/validation-evidence.txt"
```

**Explication :** `verify.py` inspecte les livrables du répertoire `practice`. `tee` conserve la sortie pour constituer une preuve vérifiable.

Sortie attendue :

```text
[PASS] Task 1 — app-read.hcl grants read to exact KV v2 path secret/data/securebank/db
[PASS] Task 1 — app-read.hcl avoids wildcard paths
[PASS] Task 2 — validation-output.txt records APPROLE LEAST-PRIVILEGE VALIDATION PASS
[PASS] Task 2 — validation-output.txt does not leak tokens or SecretIDs
LAB SCORE: 4/4 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Modifiez le fichier de politique vers un mauvais chemin.** Ouvrez votre fichier :

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
# VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
```

Changez uniquement la ligne `path` : `path "secret/data/securebank/db"` → `path "secret/data/securebank/database"` (volontairement incorrect — le reste du fichier est inchangé).

**Étape 2 — Téléversez votre politique modifiée dans Vault :**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
  < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
```

Attendu : `Success! Uploaded policy: app-read`. Téléverser `/vault/policies/app-read.hcl` — la copie intacte du conteneur — ne peut rien casser ; le refus n'apparaît que si *votre* fichier modifié est téléversé.

**Étape 3 — Réexécutez le validateur et observez le refus :**

```bash
bash ./scripts/validate-approle.sh; echo "exit=$?"
```

**Explication :**
- `vault policy write ... -` lit la politique sur stdin depuis votre fichier `practice/`.
- Le validateur tente ensuite l'accès attendu et expose le refus.

**Résultat attendu :** l'étape de lecture KV indique `permission denied`. Il s'agit d'un *refus de politique*, et non d'un secret inexistant. N'élargissez pas la politique à `secret/*` pour contourner le problème.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez le chemin exact des données DB.** Rouvrez le fichier :

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
# VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl")
```

Remettez la ligne `path` à `path "secret/data/securebank/db"`.

**Étape 2 — Retéléversez votre politique corrigée :**

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
docker compose exec -T vault sh -c 'export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"; exec vault policy write app-read -' \
  < "$(git rev-parse --show-toplevel)/labs/L01-02-vault-approle-policy/practice/app-read.hcl"
```

**Étape 3 — Revalidez :**

```bash
bash ./scripts/validate-approle.sh
```

Attendu : `RESULT: APPROLE LEAST-PRIVILEGE VALIDATION PASS`.

Expliquez la différence entre un secret absent, un mauvais chemin KV v2 et un refus de politique. Après correction, vérifiez à nouveau l'accès autorisé à la DB et le refus d'accès aux paiements.

## 12. EXPLAIN — Raisonnement d'ingénierie

1. Pourquoi la syntaxe de politique KV v2 inclut-elle `data/` ?
2. Pourquoi l'application ne doit-elle pas recevoir le token root ?
3. Quelle différence existe entre le TTL du SecretID, son nombre d'utilisations et le TTL du token client ?
4. Pourquoi le chemin payments est-il refusé alors que le même moteur KV le stocke ?
5. Quels contrôles supplémentaires sont nécessaires pour distribuer des SecretID AppRole en production ?

## 13. CHALLENGE — Ingénierie autonome

Créez un second rôle nommé `securebank-reporting`, capable de lire un nouveau secret synthétique de reporting, mais incapable de lire les chemins database ou payments.

**Critères d'acceptation :**

- politique et rôle séparés ;
- capacité de lecture sur un seul chemin de données KV v2 exact ;
- aucune capacité create, update, delete, list ou sudo ;
- test de lecture positif et tests négatifs sur les deux autres chemins ;
- paramètres de durée de vie du token et du SecretID documentés ;
- aucun secret versionné.

## 14. SOLUTION — Implémentation de référence

La politique et les scripts de référence se trouvent dans `labs/module-01-vault/policies`/` et `labs/module-01-vault/scripts`/`. La solution du challenge est réservée au matériel formateur.

## 15. CLEANUP — Nettoyage

Depuis le répertoire partagé du laboratoire Vault, exécutez `bash ./scripts/cleanup.sh`. Le script révoque, lorsque possible, le SecretID AppRole généré localement et supprime l'environnement éphémère.

## 16. Liste de contrôle des preuves

- [ ] Montage KV v2 vérifié.
- [ ] Politique ACL examinée.
- [ ] Configuration AppRole capturée sans secret.
- [ ] Lecture DB autorisée réussie.
- [ ] Lecture payments refusée.
- [ ] Échec de politique contrôlé et correction documentés.
- [ ] Challenge du rôle indépendant terminé.
- [ ] Nettoyage vérifié.

## 17. Dépannage

| Symptôme | Cause probable | Diagnostic |
|---|---|---|
| Permission denied lors de la lecture DB | Chemin de politique ou rattachement de politique incorrect | Inspecter la politique et les politiques du token de rôle |
| Permission denied à la connexion AppRole | RoleID/SecretID invalide, expiré ou déjà consommé | Générer un nouveau SecretID |
| Montage KV déjà existant | Script relancé | Confirmer le chemin du montage et continuer ; ne pas créer un doublon |
| Échec d'écriture de politique | Fichier de politique non monté | Inspecter le volume Compose et le chemin du fichier |
| SecretID invalide après validation | Ancien validateur a consommé le SecretID applicatif | Utiliser le validateur actuel, qui crée puis détruit un SecretID de test distinct ; relancer la configuration si nécessaire |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 4/4 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L01-02/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant configure KV v2 et AppRole, démontre un accès étroitement limité ainsi que les refus attendus, corrige une erreur de politique contrôlée, termine le challenge de rôle indépendant et nettoie l'environnement.
