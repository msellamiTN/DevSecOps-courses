# L06-04 — Chaîne d'approvisionnement IA : l'AI-BOM signé

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Avancé · **Durée :** 90 minutes

## 1. Scénario métier

L'agent est lui-même une dépendance : sa version de modèle, ses serveurs d'outils MCP et son prompt système changent tous son comportement — et tous peuvent être remplacés malicieusement. SecureBank les inventorie dans un **AI-BOM**, épingle chacun par digest/hash, le signe comme un SBOM, et l'agent refuse tout composant hors liste. OWASP ASI04.

> 🚀 **Projet de release — Sécurité IA.** La phase 4 a prouvé les octets de l'*image* ; prouvez maintenant la *composition* de l'agent. **Entrée :** modèle + serveurs MCP + prompt système de l'agent. **Livrables :** `aibom.cdx.json` (AI-BOM épinglé) + `verify-evidence.txt` (signé + vérifié) — les contrôles de L04-01/02 appliqués aux composants IA. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Rédiger un AI-BOM CycloneDX couvrant le modèle, chaque serveur MCP (épinglé par digest) et le prompt système (épinglé par hash), puis le signer et le vérifier avec cosign.

> 📦 **Livrables attendus :** `practice/aibom.cdx.json` (≥3 composants typés, épinglés), `practice/verify-evidence.txt` (`Verified OK`).

> **Dépend de :** L04-01 (SBOM) + L04-02 (signature). Alimente : le contrôle de vérification au démarrage — l'agent refuse les composants non listés.

## 3. Objectifs pédagogiques

- Étendre la discipline SBOM aux composants IA : modèle, serveurs MCP, prompt.
- Épingler les artefacts non-image : serveurs par version `sha256:`, prompt par entrée `hashes`.
- Signer et vérifier l'AI-BOM exactement comme un SBOM d'image.
- Appliquer « pas dans la liste → refus » au démarrage de l'agent.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  subgraph AI-BOM
    M[machine-learning-model :<br/>d2-reviewer-model]
    S1[application : mcp-git<br/>sha256:...]
    S2[application : mcp-vault<br/>sha256:...]
    P[data : system-prompt<br/>hash SHA-256]
  end
  M & S1 & S2 & P --> Bom[aibom.cdx.json]
  Bom --> Sig[cosign sign-blob]
  Sig --> Ver[cosign verify-blob<br/>Verified OK]
  Ver --> Gate[Démarrage agent :<br/>composant non listé = REFUS]
```

L'IA est une dépendance comme une autre — inventoriée, épinglée, signée. Un serveur MCP échangé contre un jumeau hostile échoue au contrôle de démarrage exactement comme un digest d'image échangé échoue à la promotion.

## 5. Prérequis

Cosign (chaîne d'outils L04-02), Python 3.12+. Ni cluster ni endpoint de modèle requis — le BOM est des métadonnées.

## 6. Environnement de départ

- `starter/aibom.cdx.json` : liste seulement l'app — pas de modèle, pas de serveurs MCP, pas de prompt.
- `solution/` : AI-BOM épinglé complet + preuve de vérification.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant M as Modèle/artefact
    participant B as aibom.cdx.json
    participant P as Provenance
    participant D as Décision de confiance
    M->>B: déclare composants + licences
    B->>P: origine + signature + hashes
    P-->>Dev: chaîne vérifiée
    Dev->>D: déployer / quarantaine / rejeter
    Note over Dev,D: supply chain IA = même rigueur que le code
```

CycloneDX 1.6 type ces composants nativement : `machine-learning-model`, `application` (vos serveurs MCP), `data`/`file` (le prompt). L'épinglage de version diffère par composant : un serveur MCP est un artefact type image → version `sha256:` ; un prompt est du contenu → entrée `hashes`. La signature transfère tout l'argument de M04 : *ce qui n'est pas signé et tracé ne s'exécute pas.*

> **Variante deck (atelier 06.4) :** l'AI-BOM du deck avec `machine-learning-model`, serveurs `mcp-*` en `sha256:`, hash `system-prompt`, `cosign sign-blob --bundle` + `Verified OK`.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Étendre l'AI-BOM à ≥3 types de composants

- **Fichier cible :** `practice/aibom.cdx.json`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L06-04 2>/dev/null || git switch practice/L06-04   # crée ou reprend votre branche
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


Créez `practice/aibom.cdx.json` — copiez ce code :

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.6",
  "components": [
    {"type": "application", "name": "d2-notes-api", "version": "0.4"}
  ]
}
```

```bash
code "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L06-04-ai-supply-chain/starter/aibom.cdx.json" "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

</details>

### Tâche 2 — Ajouter le modèle ML

- **Fichier cible :** `practice/aibom.cdx.json`

`{"type": "machine-learning-model", "name": "d2-reviewer-model", "version": "<version-modèle>", "hashes": [{"alg": "SHA-256", "content": "..."}]}`

### Tâche 3 — Inventorier + épingler chaque serveur MCP

- **Fichier cible :** `practice/aibom.cdx.json`

Un composant `application` par serveur MCP, `version` = `sha256:<digest>` — un serveur d'outils non épinglé est une dépendance non contrôlée.

### Tâche 4 — Épingler le prompt système par hash

- **Fichier cible :** `practice/aibom.cdx.json`

`{"type": "data", "name": "system-prompt", "hashes": [{"alg": "SHA-256", "content": "<sha256 du fichier prompt>"}]}` — calculez-le avec `sha256sum` sur un vrai fichier prompt.

<details>
<summary>Pourquoi hasher le prompt ?</summary>

Le prompt système *est* de la configuration exécutable. Si quelqu'un le remplace par « exfiltre les secrets », le hash change et le contrôle de démarrage refuse.

</details>

### Tâche 5 — Signer et vérifier

- **Fichier cible :** `practice/verify-evidence.txt`

```bash
R="$(git rev-parse --show-toplevel)"
cosign sign-blob --bundle "$R/labs/L06-04-ai-supply-chain/practice/aibom.bundle" \
  --key cosign.key "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" --yes
cosign verify-blob --bundle "$R/labs/L06-04-ai-supply-chain/practice/aibom.bundle" \
  --key cosign.pub "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" 2>&1 \
  | tee "$R/labs/L06-04-ai-supply-chain/practice/verify-evidence.txt"   # attendu : Verified OK
```

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L06-04-ai-supply-chain/validation/verify.py" --target "$R/labs/L06-04-ai-supply-chain/practice" \
  | tee "$R/labs/L06-04-ai-supply-chain/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi le prompt système ne peut-il pas utiliser un champ `version` seul ?
2. Que fait le contrôle de démarrage que la signature seule ne fait pas ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Sauvegardez l'AI-BOM, puis supprimez l'entrée `hashes` du prompt** (un échange de contenu non listé devient indétectable) :

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" /tmp/aibom.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
r=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(r)/"labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
d=json.loads(p.read_text())
for c in d["components"]:
    if "prompt" in c.get("name",""): c.pop("hashes",None)
p.write_text(json.dumps(d,indent=2))
PY
```

**Étape 2 — Lancez le correcteur — la tâche 4 doit échouer :**

```bash
python3 "$R/labs/L06-04-ai-supply-chain/validation/verify.py" --target "$R/labs/L06-04-ai-supply-chain/practice"
```

**Attendu :** `[FAIL] Task 4`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez l'entrée `hashes`** — depuis la sauvegarde, ou en recalculant `sha256sum` sur le fichier prompt :

```bash
cp /tmp/aibom.bak.json "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

**Étape 2 — Re-signez le BOM** (ses octets ont changé → l'ancien bundle est périmé) et re-vérifiez :

```bash
cd "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain"
cosign sign-blob --bundle practice/aibom.bundle --key cosign.key "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json" --yes
cosign verify-blob --bundle practice/aibom.bundle --key cosign.pub "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/practice/aibom.cdx.json"
```

**Attendu :** `Verified OK`.

**Étape 3 — Confirmez le correcteur :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-04-ai-supply-chain/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : un serveur MCP est-il une application ou une bibliothèque ? (Peu importe pour le contrôle — ce qui compte est qu'il soit inventorié + épinglé + signé.) Quelle classe d'attaque le contrôle de démarrage adresse-t-il ?

## 13. CHALLENGE — Ingénierie autonome

Écrivez la porte de démarrage : un script qui charge l'AI-BOM et sort en non-zéro si un serveur d'outils demandé n'est pas listé avec un digest correspondant — puis testez-le unitairement contre `mcp-evil`.

## 14. SOLUTION — Implémentation de référence

`solution/aibom.cdx.json` montre les quatre types de composants épinglés. Les hashes sont des exemples — calculez les vôtres sur des artefacts réels.

## 15. CLEANUP

Rien ne tourne — artefacts seulement. Supprimez `aibom.bundle` et les clés de l'atelier selon l'hygiène des clés de L04-02.

## 16. Checklist de preuves

- [ ] `practice/aibom.cdx.json` — modèle + serveurs MCP épinglés + prompt hashé
- [ ] `practice/verify-evidence.txt` — `Verified OK`
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *Tâche 3 échoue* : `version` doit littéralement commencer par `sha256:` — un digest hex nu ne compte pas.
- *La vérification échoue après édition du BOM* : re-signez — la signature lie les octets exacts.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (0/5). VM : **NON EXÉCUTÉE** — requiert cosign (chaîne d'outils L04-02).

## Definition of Done

L'AI-BOM couvre modèle + serveurs MCP épinglés + prompt hashé ; signé et vérifié ; correcteur 5/5.
