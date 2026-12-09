# L01-04 — Secrets dynamiques PostgreSQL avec TTL

> **English version:** [README.md](README.md)
>
> **Statut :** BUILDING — workflow G2 GitHub-hosted ajouté, résultat en attente ; profils G3 sur postes propres Ubuntu/Windows non exécutés · Praticien · 2 h

## 1. Scénario métier

Les identifiants statiques de bases de données sont partagés, difficiles à renouveler et restent parfois valides bien après leur usage. La règle SecureBank est la suivante : *chaque identité de base de données doit avoir une durée de vie limitée, des privilèges minimaux et un mécanisme de révocation vérifiable*.

Le moteur Database Secrets de Vault crée un compte PostgreSQL unique pour chaque lease. PostgreSQL applique lui-même l'expiration via `VALID UNTIL`. Lors de la révocation, Vault exécute une instruction `DROP ROLE`.

## 2. Mission et livrables

Configurer le moteur Database Secrets de Vault avec PostgreSQL, générer un identifiant dynamique, démontrer que SELECT est autorisé et que les écritures sont refusées, puis révoquer le lease et prouver que le rôle PostgreSQL a disparu.

Livrables :
- `practice/database-role.sql` : instructions de création paramétrées par Vault.
- `practice/dynamic-creds-summary.json` : métadonnées expurgées du lease.
- `practice/revoke-evidence.txt` : preuve de révocation, de refus d'authentification et de suppression du rôle.
- `practice/validation-evidence.txt` : résultat du validateur pédagogique.

**Ne jamais committer ni téléverser** la réponse brute de Vault : elle contient un mot de passe et un lease ID. Le fichier local `practice/dynamic-creds.json` est ignoré par Git et doit être supprimé à la fin du laboratoire.

## 3. Objectifs pédagogiques

- Configurer le moteur Database Secrets de Vault avec un PostgreSQL accessible via un réseau Docker privé.
- Utiliser les variables de template Vault `{{name}}`, `{{password}}` et `{{expiration}}`.
- Lire les métadonnées d'un identifiant dynamique sans divulguer sa valeur.
- Vérifier `rolvaliduntil` dans PostgreSQL et imposer une autorisation SELECT uniquement.
- Révoquer le lease et vérifier que le rôle PostgreSQL est supprimé et ne peut plus s'authentifier.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Learner[Opérateur / Vault CLI] -->|read database/creds/app-readonly| V[Vault Database Engine]
  V -->|DNS Docker : lab-pg:5432| PG[(PostgreSQL 16)]
  V -->|CREATE ROLE + VALID UNTIL| PG
  V -->|identifiant + mot de passe + lease| Learner
  Learner -->|SELECT autorisé / INSERT refusé| PG
  Revoke[Vault lease revoke] -->|DROP ROLE| PG
```

**Invariant réseau :** Vault s'exécute dans un conteneur. Par conséquent, `127.0.0.1` depuis Vault désigne le conteneur Vault lui-même, et non PostgreSQL. L'URL de connexion doit utiliser l'alias DNS Docker `lab-pg`. Aucun port PostgreSQL n'est publié sur l'hôte.

**Invariants de sécurité :**
- Les mots de passe bootstrap sont générés localement et absents des artefacts.
- Les mots de passe dynamiques et lease IDs restent dans un fichier local avec permissions restrictives, ignoré par Git.
- PostgreSQL applique l'expiration via `VALID UNTIL`.
- Le rôle généré ne reçoit que SELECT sur la table de démonstration.
- La révocation doit supprimer réellement le rôle PostgreSQL.

## 5. Prérequis

- Docker Engine/Desktop et Docker Compose.
- Environnement Vault partagé du Module 01 (L01-01).
- `openssl`, `python3` et un shell.
- Accès Internet uniquement pour télécharger les images pédagogiques épinglées lors du premier lancement.

## 6. Environnement de départ

- `fixtures/postgres-init.sql` : table synthétique `accounts`.
- `starter/database-role.sql` : rôle volontairement incomplet, sans expiration côté PostgreSQL.
- `starter/revocation-statements.sql` : nettoyage incomplet qui échoue si des privilèges dépendent encore du rôle.
- `solution/database-role.sql` : définition complète du rôle.
- `solution/revocation-statements.sql` : supprime les privilèges et objets dépendants avant de supprimer le rôle.
- `solution/dynamic-creds.json` : illustration expurgée, pas un identifiant réel.
- `solution/dynamic-creds-summary.json` : exemple de métadonnées sûres.
- `validation/verify.py` : validateur positif/négatif des livrables.
- `scripts/` : assistants à l'épreuve du copier-coller — `start-postgres.sh`, `configure-database-engine.sh`, `reconfigure-role.sh`, `mint-dynamic-creds.sh`, `read-dynamic-creds.sh`, `check-role-expiry.sh`, `revoke-lease.sh`, `run-api.sh`, `cleanup.sh`.

## 7. LEARN — Comprendre

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant V as Vault
    participant PG as PostgreSQL
    participant App as Application
    V->>PG: CREATE ROLE {{name}} VALID UNTIL {{expiration}}
    PG-->>V: rôle créé (bail)
    V-->>App: username + password dynamiques (TTL)
    App->>PG: connexion + SELECT
    Note over V,PG: TTL expiré → bail révoqué
    V->>PG: DROP OWNED BY + DROP ROLE
    App->>PG: tentative de reconnexion
    PG-->>App: AUTHENTICATION_DENIED
```

Un mot de passe statique stocké dans KV est durable et nécessite une rotation manuelle. Un identifiant dynamique est créé à la demande : Vault exécute les `creation_statements` dans PostgreSQL, retourne le compte généré et l'associe à un lease.

Vault gère le TTL et l'état du lease. PostgreSQL fournit une seconde barrière via `VALID UNTIL` : même si Vault devient indisponible au moment de l'expiration, PostgreSQL refuse le compte expiré. Lors de la révocation, Vault exécute `revocation_statements` — ici `DROP ROLE` — et supprime l'identité.

## 8. BUILD — Réalisation

### Tâche 1 — Compléter les instructions de création

Depuis la racine du dépôt — synchronisez `main`, basculez sur votre branche, puis créez le dossier :

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L01-04 2>/dev/null || git switch practice/L01-04   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice"
```

Créez `practice/database-role.sql` — copiez ce code (les trois variables Vault + expiration PostgreSQL) :

```sql
-- Vault substitutes name, password and expiration when issuing a lease.
CREATE ROLE "{{name}}" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';
GRANT SELECT ON TABLE accounts TO "{{name}}";
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql")
```

Créez `practice/revocation-statements.sql` — copiez ce code (suppression sûre des dépendances) :

```sql
-- Remove grants and owned objects in the current database before dropping the role.
DROP OWNED BY "{{name}}";
DROP ROLE "{{name}}";
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql")
```

<details>
<summary>⚡ **Raccourci** — copier les fichiers prêts à l'emploi au lieu de coller</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/database-role.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/revocation-statements.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice"/
```

</details>

Ne pas accorder INSERT, UPDATE, DELETE, ALL, CREATEDB ou CREATEROLE.

PostgreSQL refuse `DROP ROLE` tant que des privilèges ou objets dépendent encore du rôle. `DROP OWNED BY` supprime ces dépendances dans la base courante avant la suppression du rôle.

### Tâche 2 — Démarrer PostgreSQL sur le réseau privé de Vault

Une seule commande — elle démarre l'environnement Vault partagé, découvre son réseau Compose, génère le mot de passe root local (ignoré par git, jamais affiché), lance `lab-pg` et attend sa disponibilité :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/start-postgres.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
bash scripts/start.sh
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"
cd ../..

umask 077
openssl rand -hex 32 > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password)"

docker run -d --name lab-pg --network "$VAULT_NETWORK" --network-alias lab-pg \
  -e POSTGRES_PASSWORD="$DB_ROOT_PASSWORD" -e POSTGRES_DB=appdb \
  -v "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/fixtures/postgres-init.sql:/docker-entrypoint-initdb.d/10-init.sql:ro" \
  postgres:16.4-alpine@sha256:5660c2cbfea50c7a9127d17dc4e48543eedd3d7a41a595a2dfa572471e37e64c

until docker exec lab-pg pg_isready -U postgres -d appdb; do sleep 1; done
```

</details>

**Interface web Vault** (le serveur dev la sert par défaut) : `http://127.0.0.1:8200/ui` — connexion avec le token de `grep VAULT_DEV_ROOT_TOKEN_ID "$(git rev-parse --show-toplevel)/labs/module-01-vault/.env"`. Depuis un navigateur Windows, tunnel d'abord : `vagrant ssh -- -L 8200:127.0.0.1:8200 -N` (laisser tourner). Une fois le moteur database configuré ci-dessous, parcourez **Secrets Engines → `database/`** pour voir `appdb` et le rôle `app-readonly`.

Configurer le moteur Database Secrets — une commande active le montage `database` (ignoré s'il existe déjà), écrit `database/config/appdb` vers l'alias DNS `lab-pg`, puis écrit `database/roles/app-readonly` depuis vos fichiers practice :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/configure-database-engine.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password")"

docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault secrets enable database
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/config/appdb \
  plugin_name=postgresql-database-plugin \
  allowed_roles=app-readonly \
  connection_url='postgresql://{{username}}:{{password}}@lab-pg:5432/appdb?sslmode=disable' \
  username=postgres password="$DB_ROOT_PASSWORD"

docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" "$(docker compose ps -q vault)":/tmp/database-role.sql
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql" "$(docker compose ps -q vault)":/tmp/revocation-statements.sql
docker exec -u 0 "$(docker compose ps -q vault)" chmod 644 /tmp/database-role.sql /tmp/revocation-statements.sql
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/roles/app-readonly \
  db_name=appdb \
  creation_statements=@/tmp/database-role.sql \
  revocation_statements=@/tmp/revocation-statements.sql \
  default_ttl=10m max_ttl=1h
cd ../..
```

</details>

### Tâche 3 — Lire un identifiant dynamique et vérifier SELECT seul

La réponse brute de Vault est un secret — le script la stocke dans un fichier local en mode 0600 sans jamais l'afficher. Il prouve ensuite que SELECT fonctionne, qu'un INSERT est refusé, que `rolvaliduntil` est renseigné, et écrit le résumé expurgé `dynamic-creds-summary.json` (sans nom de compte, mot de passe ni lease ID) :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/read-dynamic-creds.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
umask 077
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault read -format=json database/creds/app-readonly \
  > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
chmod 600 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
cd ../..

DYNAMIC_USERNAME="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['username'])")"
DYNAMIC_PASSWORD="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['data']['password'])")"
LEASE_ID="$(python3 -c "import json;print(json.load(open('labs/L01-04-dynamic-secrets/practice/dynamic-creds.json'))['lease_id'])")"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password)"

docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -v ON_ERROR_STOP=1 \
  -c 'SELECT * FROM accounts'
```

La lecture SELECT doit réussir. Une instruction INSERT doit échouer avec une erreur de permission PostgreSQL. Vérifier également que `rolvaliduntil` est dans le futur.

Créer un résumé sûr, sans nom de compte, mot de passe ni lease ID :

```bash
python3 - <<'PY'
import json
from pathlib import Path
raw=json.loads(Path("labs/L01-04-dynamic-secrets/practice/dynamic-creds.json").read_text())
summary={
  "username_prefix": "v-" if raw["data"]["username"].startswith("v-") else "invalid",
  "lease_id_present": bool(raw.get("lease_id")),
  "lease_duration": int(raw.get("lease_duration", 0)),
  "password_persisted": False
}
Path("labs/L01-04-dynamic-secrets/practice/dynamic-creds-summary.json").write_text(
    json.dumps(summary, indent=2) + "\n"
)
PY
```

</details>

### Tâche 4 — Révoquer le lease et prouver la suppression

Une seule commande — elle relit l'identifiant stocké, révoque le lease, prouve que l'authentification est désormais refusée, confirme que le rôle a disparu de `pg_roles` et écrit `revoke-evidence.txt` :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/revoke-lease.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault lease revoke -sync "$LEASE_ID"
cd ../..

# Attendu : l'authentification échoue, car PostgreSQL ne possède plus le rôle.
if docker exec -e PGPASSWORD="$DYNAMIC_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U "$DYNAMIC_USERNAME" -d appdb -c 'SELECT 1'; then
  echo "ERREUR : l'identifiant révoqué fonctionne encore"; exit 1
fi

ROLE_COUNT="$(docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
  "SELECT count(*) FROM pg_roles WHERE rolname = '$DYNAMIC_USERNAME'")"
test "$ROLE_COUNT" = "0"

cat > "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revoke-evidence.txt" <<'EOF'
LEASE_REVOKE=PASS
POST_REVOKE_AUTH=DENIED
POSTGRES_ERROR=AUTHENTICATION_DENIED
ROLE_REMOVED=PASS
EOF
```

</details>

### Tâche 5 — Lancer l'API conteneurisée (Vault → PostgreSQL de bout en bout)

> **Requiert les Tâches 2–3** (`lab-pg` lancé + rôle `app-readonly` émis) — `run-api.sh` vérifie les deux et échoue vite avec un message sinon ; l'API renvoie un `502` JSON expliquant la dépendance manquante plutôt qu'un 500 brut.

Votre séquence manuelle `vault read` + `psql` est exactement ce qu'un vrai service fait programmatiquement à chaque requête :

```mermaid
sequenceDiagram
    participant U as Vous (curl)
    participant A as conteneur vault-api
    participant V as conteneur vault (8200)
    participant P as conteneur lab-pg

    U->>A: GET /accounts
    A->>V: GET /v1/database/creds/app-readonly<br/>(header X-Vault-Token)
    V->>P: CREATE ROLE v-token-app-readonly-…<br/>VALID UNTIL now+TTL
    V-->>A: {username, password, lease_id, ttl}
    A->>P: psycopg2.connect(user=dynamique, password=dynamique)
    P-->>A: lignes + current_user
    A-->>U: 200 JSON {db_user, lease_id, accounts}
    Note over V,P: expiration ou révocation du lease → Vault DROP le rôle :<br/>plus rien à voler — aucun secret statique n'existe
```

Créez `practice/api/app.py` avec ce contenu — il exécute le jumeau HTTP de `vault read -format=json database/creds/app-readonly`, puis ouvre une session psycopg2 avec le username/password retournés :

```python
#!/usr/bin/env python3
"""L01-04 — minimal API reproducing the `vault read database/creds/app-readonly`
flow inside a container: fetch a dynamic lease from Vault, then use it to query
PostgreSQL — what a real service does per-request instead of holding static creds.
"""
import json
import os
import urllib.request

import psycopg2
from flask import Flask, jsonify

VAULT_ADDR = os.environ["VAULT_ADDR"]      # e.g. http://vault:8200 on the shared compose network
VAULT_TOKEN = os.environ["VAULT_TOKEN"]    # injected at runtime — never baked into the image
VAULT_ROLE = os.environ.get("VAULT_ROLE", "app-readonly")
DB_HOST = os.environ.get("DB_HOST", "lab-pg")
DB_NAME = os.environ.get("DB_NAME", "appdb")

app = Flask(__name__)


def dynamic_creds() -> dict:
    """HTTP twin of `vault read -format=json database/creds/<role>`."""
    req = urllib.request.Request(
        f"{VAULT_ADDR}/v1/database/creds/{VAULT_ROLE}",
        headers={"X-Vault-Token": VAULT_TOKEN},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.load(resp)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/accounts")
def accounts():
    try:
        creds = dynamic_creds()
    except urllib.error.HTTPError as exc:
        return jsonify(
            error=f"Vault creds fetch failed: HTTP {exc.code} — is database/creds/{VAULT_ROLE} configured? (Tasks 2-3)"
        ), 502
    data = creds["data"]
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=data["username"],
            password=data["password"],
            connect_timeout=5,
        )
    except psycopg2.OperationalError as exc:
        return jsonify(
            error=f"Postgres connect failed: {exc} — is lab-pg running on this network? (Task 2)"
        ), 502
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT id, owner, balance::text FROM accounts ORDER BY id")
            rows = [{"id": i, "owner": o, "balance": b} for i, o, b in cur.fetchall()]
            cur.execute("SELECT current_user")
            db_user = cur.fetchone()[0]
    finally:
        conn.close()
    return jsonify(
        db_user=db_user,  # proves the dynamic role connected — not 'postgres'
        lease_id=creds["lease_id"],
        lease_duration_s=creds["lease_duration"],
        accounts=rows,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```

…`practice/api/requirements.txt` :

```text
flask==3.0.3
psycopg2-binary==2.9.9
```

…et `practice/api/Dockerfile` :

```dockerfile
FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 65534:65534
EXPOSE 8000
CMD ["python", "app.py"]
```

<details>
<summary>⚡ <b>Raccourci</b> — copier la référence à la place</summary>

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/solution/api" \
      "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api"
```

</details>

Builder l'image, lancer le conteneur sur le réseau privé de Vault (pour résoudre `vault` et `lab-pg` par nom) et tester — une seule commande :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/run-api.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
VAULT_CID="$(docker compose ps -q vault)"
VAULT_NETWORK="$(docker inspect "$VAULT_CID" --format '{{range $name, $_ := .NetworkSettings.Networks}}{{println $name}}{{end}}' | head -n1)"

docker build -t d2ai-vault-api -f "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api/Dockerfile" \
  "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/api"
docker run -d --name vault-api --network "$VAULT_NETWORK" -p 127.0.0.1:8000:8000 \
  -e VAULT_ADDR=http://vault:8200 -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" \
  -e DB_HOST=lab-pg -e DB_NAME=appdb d2ai-vault-api
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/accounts
```

</details>

JSON `/accounts` attendu : `db_user` de forme `v-token-app-readonly-…` (un rôle **dynamique**, pas `postgres`), plus `lease_id`, `lease_duration_s` et les deux lignes de la fixture. Sauvegardez-le comme preuve :

```bash
curl -fsS http://127.0.0.1:8000/accounts | python3 -m json.tool | tee practice/api-evidence.json
```

> Note production : un vrai service s'authentifierait à Vault via AppRole/auth Kubernetes (token à courte durée), pas le token root dev — le point ici est la *récupération à l'exécution* : l'image ne porte aucun credential de base.

## 9. VALIDATE — Auto-évaluation

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/validation-evidence.txt"
```

Résultat attendu : `LAB SCORE: 7/7 PASS`. Le validateur contrôle le template SQL, le résumé expurgé, le refus d'authentification après révocation, le périmètre SELECT seul et le flux Vault→Postgres de l'API. Il n'a pas besoin du mot de passe brut ni du lease ID.

Questions :
1. Quel composant applique l'expiration : Vault, PostgreSQL ou les deux ?
2. Pourquoi `VALID UNTIL` constitue-t-il une défense en profondeur au-delà du TTL Vault ?
3. Quelle opération la révocation exécute-t-elle dans PostgreSQL ?
4. Pourquoi la réponse brute Vault doit-elle rester hors de Git et des artefacts CI ?

## 10. BREAK — Défaillance contrôlée

**Étape 1 — Affaiblissez le livrable, puis reconfigurez le rôle** — sauvegardez votre fichier corrigé, écrasez-le avec le starter (sans `VALID UNTIL`), puis poussez-le vers Vault :

```bash
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql.bak"
cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/starter/database-role.sql" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/reconfigure-role.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql" "$(docker compose ps -q vault)":/tmp/database-role.sql
docker cp "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/revocation-statements.sql" "$(docker compose ps -q vault)":/tmp/revocation-statements.sql
docker exec -u 0 "$(docker compose ps -q vault)" chmod 644 /tmp/database-role.sql /tmp/revocation-statements.sql
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault write database/roles/app-readonly \
  db_name=appdb \
  creation_statements=@/tmp/database-role.sql \
  revocation_statements=@/tmp/revocation-statements.sql \
  default_ttl=10m max_ttl=1h
```

</details>

**Étape 2 — Générez un nouvel identifiant et prouvez que `rolvaliduntil` est vide :**

```bash
BROKEN_USER="$(bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/mint-dynamic-creds.sh" /tmp/broken-creds.json)"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/check-role-expiry.sh" "$BROKEN_USER"
```

<details>
<summary>Les commandes brutes exécutées par les scripts</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault read -format=json database/creds/app-readonly \
  > /tmp/broken-creds.json
BROKEN_USER="$(python3 -c "import json;print(json.load(open('/tmp/broken-creds.json'))['data']['username'])")"
DB_ROOT_PASSWORD="$(cat "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password")"
docker exec -e PGPASSWORD="$DB_ROOT_PASSWORD" lab-pg \
  psql -h 127.0.0.1 -U postgres -d appdb -Atqc \
  "SELECT rolname, rolvaliduntil FROM pg_roles WHERE rolname = '$BROKEN_USER'"
```

</details>

**Attendu :** la ligne du rôle s'affiche avec un `rolvaliduntil` **vide** — PostgreSQL ne l'expirera jamais.

**Étape 3 — Lancez le validateur positif — la tâche 1 doit échouer :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice
```

**Attendu :** `[FAIL] Task 1` — la preuve `rolvaliduntil` est absente. Restaurez le rôle corrigé au §11 avant de continuer.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez votre fichier corrigé et reconfigurez le rôle :**

```bash
mv "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql.bak" \
   "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/database-role.sql"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/reconfigure-role.sh"
```

**Étape 2 — Générez un nouveau lease et répétez le cycle de vie complet** (SELECT réussit, INSERT refusé, `rolvaliduntil` renseigné, la révocation supprime le rôle) :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/read-dynamic-creds.sh"
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/revoke-lease.sh"
python3 "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/validation/verify.py" --target practice
```

**Étape 3 — Si l'échec persiste, diagnostiquez par symptôme :**

- **Connexion refusée :** l'URL côté Vault doit utiliser `lab-pg:5432`; les deux conteneurs doivent partager le même réseau Docker.
- **PostgreSQL n'est pas prêt :** attendre `pg_isready` et consulter les logs du conteneur.
- **Création du rôle en échec :** vérifier l'erreur du plugin Database et les privilèges du compte administrateur.
- **Le rôle subsiste après révocation :** vérifier le lease ID, les `revocation_statements` et les logs du plugin.
- **Un secret brut a été indexé par Git :** le retirer de l'index et révoquer/renouveler immédiatement le lease. Supprimer le fichier du répertoire de travail ne suffit pas à le retirer de l'historique Git.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquer la séparation des responsabilités : Vault contrôle l'émission et l'état du lease ; PostgreSQL applique l'expiration et les autorisations ; l'instruction de révocation supprime l'identité. Expliquer le risque résiduel d'une indisponibilité Vault et l'intérêt de l'expiration côté base.

## 13. CHALLENGE — Approfondissement

Ajouter une table d'audit PostgreSQL et une procédure de révocation testée. Vérifier l'ordre des opérations et les cas d'échec : une erreur de DROP ROLE ne doit jamais être présentée comme une révocation réussie. Restreindre ensuite la policy Vault pour que l'identité applicative puisse lire uniquement `database/creds/app-readonly`.

## 14. SOLUTION — Référence

- `solution/database-role.sql` : template SELECT seul avec `VALID UNTIL`.
- `solution/revocation-statements.sql` : supprime les dépendances avant le rôle.
- `solution/dynamic-creds.json` : illustration expurgée uniquement.
- `solution/dynamic-creds-summary.json` : métadonnées de lease sûres.
- `solution/revoke-evidence.txt` : résultat expurgé de révocation.

Aucun identifiant réel n'est fourni dans la solution. Les lease IDs et mots de passe réels ne doivent jamais être committés.

## 15. CLEANUP — Nettoyage

```bash
bash "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/scripts/cleanup.sh"
```

<details>
<summary>Les commandes brutes exécutées par le script</summary>

```bash
cd "$(git rev-parse --show-toplevel)/labs/module-01-vault"
set -a; . ./.env; set +a
docker compose exec -T -e VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID" vault vault secrets disable database || true
cd ../..
docker rm -f lab-pg vault-api
rm -f "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/.postgres-root-password" \
  "$(git rev-parse --show-toplevel)/labs/L01-04-dynamic-secrets/practice/dynamic-creds.json"
# Arrêter Vault uniquement si aucun autre laboratoire du Module 01 ne l'utilise.
```

</details>

## 16. Liste des preuves

- [ ] `practice/database-role.sql` — templates Vault, `VALID UNTIL`, SELECT seul.
- [ ] `practice/revocation-statements.sql` — `DROP OWNED BY` puis `DROP ROLE`.
- [ ] `practice/dynamic-creds-summary.json` — préfixe v-, lease présent, TTL positif, aucun mot de passe stocké.
- [ ] `practice/dynamic-creds.json` — local uniquement, ignoré par Git et supprimé après le lab.
- [ ] `practice/revoke-evidence.txt` — révocation réussie, authentification refusée, rôle supprimé.
- [ ] `practice/api/app.py` + `practice/api-evidence.json` — `db_user` dynamique + lease depuis la réponse `/accounts` réelle.
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 7/7 PASS`.

## 17. Dépannage

- **Connection refused :** l'URL côté Vault doit utiliser `lab-pg:5432`, jamais `127.0.0.1`; vérifier le réseau Docker partagé.
- **PostgreSQL indisponible :** contrôler `pg_isready`, le SQL d'initialisation et les logs.
- **Lease expiré ou révoqué :** demander un nouvel identifiant ; ne jamais réutiliser un mot de passe révoqué.
- **Rôle toujours présent :** vérifier le lease ID et les `revocation_statements`; exécuter `DROP OWNED BY` avant `DROP ROLE`, puis interroger `pg_roles` avec le compte administrateur. PostgreSQL refuse de supprimer un rôle si des privilèges ou objets en dépendent.
- **API `/accounts` renvoie 502 :** lisez le `error` JSON — `HTTP 404` sur `database/creds` = rôle non émis (Tâche 3) ; `Postgres connect failed` = `lab-pg` arrêté (Tâche 2). `run-api.sh` pré-vérifie les deux et échoue tôt.
- **API : `vault`/`lab-pg` irrésolvable ou refusé :** le conteneur `vault-api` doit rejoindre le réseau compose de Vault (`--network "$VAULT_NETWORK"`) ; contrôlez `docker logs vault-api` et que `VAULT_ADDR=http://vault:8200` (DNS conteneur), pas `127.0.0.1`.

## 18. Validation sur VM GitHub

Workflow dédié : `.github/workflows/l01-04-dynamic-secrets-github-vm.yml`.

La validation G2 est en attente d'exécution. Le workflow démarre Vault et PostgreSQL sur un réseau Docker privé avec images épinglées ; vérifie l'émission dynamique, l'expiration PostgreSQL, SELECT autorisé/INSERT refusé, la révocation et la suppression du rôle ; exécute les tests positifs/négatifs du validateur ; et ne publie que des preuves expurgées.

Les profils G3 sur snapshots propres Ubuntu et Windows 11/WSL2 restent **NON EXÉCUTÉS**.

## Definition of Done

Un identifiant dynamique est émis et utilisé ; l'expiration PostgreSQL est vérifiée ; les écritures sont refusées ; la révocation supprime le rôle et bloque l'authentification ; les preuves expurgées passent le validateur 4/4 ; tous les secrets et conteneurs locaux sont supprimés.
