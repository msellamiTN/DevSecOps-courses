# L06-02 — Identité d'agent et secrets à courte durée

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Avancé · **Durée :** 2 heures

## 1. Scénario métier

L'agent de revue de SecureBank a besoin de secrets CI pour travailler — mais une identité d'agent est une identité *machine* : elle a son propre AppRole, lit exactement un chemin, et détient un jeton qui meurt en 15 minutes. Elle ne doit jamais emprunter les identifiants d'un humain, jamais toucher la prod, et jamais voir un secret dans le contexte de son prompt.

> 🚀 **Projet de release — Extension Phase 1/5 (IA).** L01-02 a donné une identité machine à l'app ; l'agent reçoit le même traitement avec TTL et portée resserrés. **Entrée :** Vault en cours (L01-01). **Livrables :** `agent-reviewer.hcl` + `approle-config.txt` + `deny-evidence.txt` — une identité, un chemin, jetons de 15 minutes, refus prouvé sur la prod. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Écrire une politique Vault deny-by-default lisant uniquement `secret/data/d2-app/ci`, créer un AppRole dédié `agent-reviewer` avec TTL de 15 minutes, et prouver que le jeton de l'agent obtient un 403 sur le chemin prod.

> 📦 **Livrables attendus :** `practice/agent-reviewer.hcl` (politique moindre privilège), `practice/approle-config.txt` (preuve rôle + TTL), `practice/deny-evidence.txt` (403 sur prod).

> **Dépend de :** L01-02 (AppRole + politiques). Alimente : la passerelle (L06-03) émet des appels d'outils sous cette identité.

## 3. Objectifs pédagogiques

- Donner à chaque agent une identité dédiée — jamais un compte humain ou pipeline partagé.
- Écrire une politique Vault où le seul chemin accordé est celui requis par la tâche.
- Borner la durée de vie du jeton (TTL 15 min) pour qu'un contexte divulgué meure vite.
- Prouver un négatif : le chemin prod renvoie 403 pour l'agent.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Agent[Agent de revue<br/>son propre AppRole] -->|login| AR[auth/approle/role/<br/>agent-reviewer]
  AR -->|jeton 15m<br/>politique : agent-reviewer| V[Vault]
  V -->|lecture| CI[secret/data/d2-app/ci<br/>AUTORISÉ]
  V -->|403 deny-by-default| Prod[secret/data/d2-app/prod<br/>REFUSÉ]
  Prod -.x.- Ctx[contexte du prompt :<br/>le jeton n'y entre jamais]
```

Le deny-by-default est la frontière de confiance : tout ce que la politique ne nomme pas est refusé — une instruction injectée ne peut pas élargir l'accès de l'agent, seulement ses demandes.

## 5. Prérequis

Serveur Vault dev en cours (L01-01), `VAULT_ADDR`/`VAULT_TOKEN` définis, concepts AppRole de L01-02.

## 6. Environnement de départ

- `starter/agent-reviewer.hcl` : volontairement trop large — wildcard `d2-app/*` + accès `sys/*`.
- `solution/` : politique deny-by-default + captures rôle/refus.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant A as Agent
    participant V as Vault
    participant P as agent-reviewer.hcl
    participant S as Secrets
    A->>V: login AppRole (identité agent)
    V->>P: politique attachée — lecture seule, un chemin
    P-->>V: capabilities [read] sur d2-app seul
    A->>S: GET secret/data/d2-app/*
    S-->>A: autorisé
    A->>S: GET sys/* ou tentative d'écriture
    S-->>A: 403 — identité limitée appliquée
```

Le rayon de blast d'un agent = portée de son jeton × TTL. L'identité par agent rend l'attribution exacte ; le deny-by-default rend les injections inoffensives (pire cas : l'agent *demande* la prod, reçoit 403, et la demande est journalisée) ; le TTL court borne toute fuite ; « pas de secret dans le contexte » garde les jetons dans les outils, jamais dans les prompts où la sortie pourrait les exfiltrer.

> **Variante deck (atelier 06.2) :** le flux du deck — `policies/agent-reviewer.hcl` lisant `secret/data/d2-app/ci`, `token_ttl=15m`, et le `403` prouvé sur `secret/d2-app/prod`.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Écrire la politique deny-by-default

- **Fichier cible :** `practice/agent-reviewer.hcl`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L06-02 2>/dev/null || git switch practice/L06-02   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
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


Créez `practice/agent-reviewer.hcl` — copiez ce code :

```hcl
# Agent policy — TOO BROAD: tighten to one read-only path.
path "secret/data/d2-app/*" {
  capabilities = ["read", "list"]
}
path "sys/*" {
  capabilities = ["read"]
}
```

```bash
code "$R/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L06-02-agent-identity/practice/agent-reviewer.hcl")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L06-02-agent-identity/starter/agent-reviewer.hcl" "$R/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
```

</details>

Remplacez les deux blocs wildcard par exactement un :

```hcl
path "secret/data/d2-app/ci" {
  capabilities = ["read"]
}
```

### Tâche 2 — Appliquer la politique + créer l'AppRole 15m

- **Fichier cible :** `practice/approle-config.txt`

```bash
R="$(git rev-parse --show-toplevel)"
vault policy write agent-reviewer "$R/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
{ vault write auth/approle/role/agent-reviewer \
    token_policies="agent-reviewer" token_ttl=15m token_max_ttl=30m
  vault read auth/approle/role/agent-reviewer; } \
  | tee "$R/labs/L06-02-agent-identity/practice/approle-config.txt"
```

<details>
<summary>Pourquoi 15 minutes ?</summary>

Le TTL borne la fenêtre de dégâts d'un jeton divulgué — et le jeton d'un agent peut être divulgué par sa propre sortie. Le renouvellement se fait sous l'identité AppRole, pas par réémission d'identifiants.

</details>

### Tâche 3 — S'authentifier comme l'agent

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/agent-reviewer/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/agent-reviewer/secret-id)
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

### Tâche 4 — Prouver que le chemin prod refuse

- **Fichier cible :** `practice/deny-evidence.txt`

```bash
R="$(git rev-parse --show-toplevel)"
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod \
  2>&1 | tee "$R/labs/L06-02-agent-identity/practice/deny-evidence.txt"
# attendu : Code: 403. permission denied
# contraste : VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/ci  → lit sans souci
```

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L06-02-agent-identity/validation/verify.py" --target "$R/labs/L06-02-agent-identity/practice" \
  | tee "$R/labs/L06-02-agent-identity/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 4/4 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi le deny-by-default est-il plus fort que lister les chemins refusés ?
2. Que prouve le 403 qu'une revue de politique seule ne prouve pas ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Téléversez la politique starter trop large** (wildcard `secret/data/d2-app/*`) :

```bash
vault policy write agent-reviewer "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/starter/agent-reviewer.hcl"
```

**Étape 2 — Reconnectez-vous en tant qu'agent** (nouveau jeton lié à la politique mise à jour) :

```bash
ROLE_ID=$(vault read -field=role_id auth/approle/role/agent-reviewer/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/agent-reviewer/secret-id)
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

**Étape 3 — Tentez la lecture hors de la voie — elle réussit maintenant :**

```bash
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod
```

**Attendu :** le secret **se lit** — l'agent a quitté sa voie (c'est la violation, pas une réussite).

**Étape 4 — Lancez le correcteur — la tâche 2 doit échouer :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/validation/verify.py" --target practice
```

**Attendu :** `[FAIL] Task 2`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Ré-appliquez votre politique moindre privilège :**

```bash
vault policy write agent-reviewer "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/practice/agent-reviewer.hcl"
```

**Étape 2 — Créez un jeton frais :**

```bash
export AGENT_TOKEN=$(vault write -field=token auth/approle/login role_id=$ROLE_ID secret_id=$SECRET_ID)
```

**Étape 3 — Recapturez le 403 sur le chemin prod :**

```bash
VAULT_TOKEN=$AGENT_TOKEN vault kv get secret/d2-app/prod   # attendu : Code: 403
```

**Étape 4 — Confirmez le correcteur :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-02-agent-identity/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 4/4 PASS`. Réflexe de diagnostic : `vault token capabilities $AGENT_TOKEN secret/data/d2-app/prod` montre exactement ce qu'un jeton peut faire.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi « l'agent ne voit jamais le jeton » compte-t-il (le jeton vit dans l'enveloppe d'outil, pas le prompt) ? Lequel d'identité/portée/TTL/hygiène-du-contexte couvre quel échec ?

## 13. CHALLENGE — Ingénierie autonome

Ajoutez la revue `vault audit` (le périphérique d'audit de L01-01) : produisez une ligne de log prouvant que la lecture prod refusée a été *enregistrée*, pas seulement refusée.

## 14. SOLUTION — Implémentation de référence

`solution/` montre la politique deny-by-default, la config de rôle (15m) et la capture du 403. Vos ids de rôle/jetons diffèrent — attendu.

## 15. CLEANUP

```bash
vault policy delete agent-reviewer; vault delete auth/approle/role/agent-reviewer
```

## 16. Checklist de preuves

- [ ] `practice/agent-reviewer.hcl` — chemin unique en lecture seule
- [ ] `practice/approle-config.txt` — rôle dédié, token_ttl=15m
- [ ] `practice/deny-evidence.txt` — 403 sur prod
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 4/4 PASS`

## 17. Dépannage

- *`403` sur le chemin CI aussi* : le jeton n'a pas été créé avec `token_policies=agent-reviewer` — re-login après correction du rôle.
- *Accès large persistant* : les changements de politique s'appliquent aux *nouveaux* jetons — révoquez/re-login avant de retester.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/4), `solution/` passe 4/4, `starter/` échoue (0/4). VM : **NON EXÉCUTÉE** — requiert Vault (disponible via L01-01).

## Definition of Done

AppRole d'agent dédié, politique deny-by-default, TTL 15m, 403 prouvé sur prod ; correcteur 4/4.
