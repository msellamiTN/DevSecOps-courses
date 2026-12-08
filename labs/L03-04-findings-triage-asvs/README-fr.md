# L03-04 — Triage des findings et correspondance OWASP ASVS

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Praticien · **Durée :** 2 heures

## 1. Scénario métier

Le module 03 a produit des findings issus de trois outils en trois formats. Avant la revue de release de SecureBank, chaque finding doit être normalisé dans un registre unique et mappé à une exigence OWASP ASVS — pour qu'un tiers vérifie chaque décision contre un contrôle numéroté plutôt que de croire le scanner sur parole.

> 🚀 **Projet de release — Phase 3/5 — Tests de sécurité applicative.** Les trois analyses sont faites ; prouvez maintenant que chaque finding a été *tranché*, pas seulement détecté. **Entrée :** findings SAST + SCA + DAST dans `fixtures/` (6 au total). **Livrables :** `findings-register.json` + `triage-summary.md` — le dossier de triage auditable que la porte du capstone ingère. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Normaliser chaque finding SAST/SCA/DAST dans un registre unique — chaque entrée mappée à une exigence ASVS, dotée d'une décision et appuyée par une preuve — puis résumer les décisions.

> 📦 **Livrables attendus :** `practice/findings-register.json` (complet, valide au schéma), `practice/triage-summary.md` (décisions par sévérité), `practice/validation-evidence.txt` (sortie du correcteur).

> **Dépend de :** L03-01/02/03 (les findings eux-mêmes). Alimente : le format du registre est ce que le manifeste de L05-02 consomme comme preuves sast/sca/dast.

## 3. Objectifs pédagogiques

- Normaliser des sorties de scanners hétérogènes dans un registre unique de findings.
- Mapper chaque finding à une exigence OWASP ASVS (`Vx.y.z`) pour des décisions vérifiables par un tiers.
- Appliquer une taxonomie de décision cohérente : fix / mitigate / accept / exception.
- Exiger une justification écrite pour les décisions d'acceptation de risque, et une preuve pour toutes.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  SAST[sast-findings.json] --> Reg[findings-register.json]
  SCA[sca-findings.json] --> Reg
  DAST[dast-findings.json] --> Reg
  Reg -->|chaque finding| Map[Exigence ASVS Vx.y.z]
  Reg -->|chaque finding| Dec[Décision + preuve]
  Map --> Sum[triage-summary.md]
  Dec --> Sum
  Sum --> Gate[Revue de release :<br/>non mappé ou non prouvé = REJET]
```

La sortie du scanner est une entrée non fiable — ids, sévérités et même l'existence sont des affirmations que le registre doit capturer fidèlement (rien manquant, rien d'inventé) avant décision.

## 5. Prérequis

Python 3.12+, Git, un éditeur de texte. L03-01→L03-03 terminés (vous reconnaissez les types de findings). La familiarité avec les noms de sections ASVS aide mais le mappage est guidé.

## 6. Environnement de départ

- `fixtures/sast-findings.json`, `sca-findings.json`, `dast-findings.json` : 6 findings répartis sur les trois outils.
- `starter/findings-register.json` : une entrée incomplète — étendez-la ; ne soyez pas surpris qu'elle échoue.
- `solution/` : un registre complet + résumé pour comparaison.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant F as Fixtures (sast/sca/dast)
    participant R as findings-register.json
    participant A as Correspondance ASVS
    participant G as Portail
    F-->>Dev: 6 findings bruts
    Dev->>R: couvre chaque id une fois
    Dev->>A: classe de faiblesse → Vx.y.z
    Dev->>R: décision + justification + preuve
    R->>G: couverture + mapping + règles d'audit
    G-->>Dev: triage défendable ou FAIL
```

Un finding sans décision est pire qu'aucune analyse : il prouve que vous saviez et n'avez rien fait. ASVS donne à chaque décision un ancrage vérifiable — « corrigé selon V5.3.3 » se contrôle ; « XSS corrigé » non. La taxonomie compte : `fix` supprime la cause, `mitigate` réduit l'exploitabilité, `accept`/`exception` acceptent un risque résiduel et exigent donc une justification écrite (même règle que le registre d'exceptions de L02-04).

> **Variante deck (atelier 03.4) :** cet atelier implémente « Triage et correspondance ASVS » (2 h) — `evidence/03.3-triage.md` du deck équivaut à `practice/triage-summary.md` ici.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Initialiser le registre

- **Répertoire de travail :** racine du dépôt
- **Fichier cible :** `labs/L03-04-findings-triage-asvs/practice/findings-register.json` (à créer)

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L03-04 2>/dev/null || git switch practice/L03-04   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L03-04-findings-triage-asvs/practice"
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


Créez `practice/findings-register.json` — copiez ce code :

```json
{
  "register": "securebank findings triage",
  "findings": [
    {
      "id": "SAST-001",
      "source": "sast",
      "severity": "HIGH",
      "asvs": "",
      "decision": "accept",
      "justification": "",
      "evidence": ""
    }
  ]
}
```

```bash
code "$R/labs/L03-04-findings-triage-asvs/practice/findings-register.json"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L03-04-findings-triage-asvs/practice/findings-register.json")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L03-04-findings-triage-asvs/starter/findings-register.json" \
   "$R/labs/L03-04-findings-triage-asvs/practice/findings-register.json"
```

</details>

```bash
for f in "$R"/labs/L03-04-findings-triage-asvs/fixtures/*.json; do
  echo "== $f"; python3 -c "import json,sys; [print(' ', x['id'], x['severity'], '-', x['title']) for x in json.load(open('$f'))['findings']]"
done | tee "$R/labs/L03-04-findings-triage-asvs/practice/findings-review.txt"
```

### Tâche 2 — Couvrir chaque finding du fixture exactement une fois

- **Fichier cible :** `practice/findings-register.json`

Les 6 ids du fixture doivent apparaître dans le registre — aucun manquant, aucun inventé. Laisser tomber un finding, c'est comme cela que les avertissements des scanners meurent en silence ; en inventer un empoisonne la piste d'audit.

### Tâche 3 — Mapper chaque finding à ASVS et une décision

- **Fichier cible :** `practice/findings-register.json`

Par entrée renseignez : `source` (`sast`/`sca`/`dast`), `asvs` (format `Vx[.y[.z]]`, ex. `V5.3.3` encodage de sortie, `V5.3.4` injection SQL, `V14.2.1` hygiène des dépendances, `V14.4.3` en-têtes de sécurité), `decision` (`fix`/`mitigate`/`accept`/`exception`), `evidence` (le fichier/la commande prouvant la décision).

<details>
<summary>Choisir une exigence ASVS</summary>

Cherchez la *classe de faiblesse* du finding, pas sa sévérité outil : injection/XSS → V5.3.x, composants vulnérables → V14.2.x, en-têtes de sécurité manquants → V14.4.x. Les ids de niveau section comme `V5.3` sont acceptés quand un contrôle précis n'est pas évident.

</details>

### Tâche 4 — Justifier toute décision accept/exception

- **Fichier cible :** `practice/findings-register.json`

Les entrées avec `decision` `accept` ou `exception` exigent `justification` >= 20 car. — même règle d'audit que L02-04. Les entrées fix/mitigate n'en ont pas besoin ; leur `evidence` est la preuve.

### Tâche 5 — Rédiger le résumé de triage

- **Fichier cible :** `practice/triage-summary.md` (à créer)

Résumez les décisions regroupées par sévérité, en citant l'exigence ASVS de chacune — le document qu'un relecteur lit avant d'ouvrir le registre.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L03-04-findings-triage-asvs/validation/verify.py" --target "$R/labs/L03-04-findings-triage-asvs/practice" \
  | tee "$R/labs/L03-04-findings-triage-asvs/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi le correcteur rejette-t-il un id de finding inventé ?
2. Qu'est-ce qui distingue `mitigate` de `exception` ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Sauvegardez le registre, puis supprimez un finding :**

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L03-04-findings-triage-asvs/practice/findings-register.json" /tmp/register.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
r=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(r)/"labs/L03-04-findings-triage-asvs/practice/findings-register.json"
d=json.loads(p.read_text()); d["findings"]=d["findings"][:-1]
p.write_text(json.dumps(d,indent=2))
PY
```

**Étape 2 — Lancez le correcteur — la couverture doit échouer :**

```bash
python3 "$R/labs/L03-04-findings-triage-asvs/validation/verify.py" --target "$R/labs/L03-04-findings-triage-asvs/practice"
```

**Attendu :** `[FAIL] Task 2`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez l'entrée supprimée depuis la sauvegarde :**

```bash
cp /tmp/register.bak.json "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-register.json"
```

**Étape 2 — Relancez et confirmez 5/5 :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`. Seconde panne optionnelle : mettez l'`asvs` d'une entrée en texte libre (ex. `"xss"`) et regardez la tâche 3 échouer — le schéma est ce qui rend les décisions vérifiables par machine.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi la vérification de couverture (ni manquant *ni* inventé) est-elle la propriété d'intégrité d'un registre de triage ? Pourquoi un ancrage ASVS rend-il une décision vérifiable alors que « corrigé » seul ne l'est pas ?

## 13. CHALLENGE — Ingénierie autonome

Régénérez le registre depuis la *vraie* sortie des scanners : exécutez Semgrep sur le fixture de L03-01 et pip-audit sur celui de L03-02, écrivez un petit normaliseur mappant leur JSON au schéma de ce registre.

## 14. SOLUTION — Implémentation de référence

`solution/findings-register.json` et `solution/triage-summary.md` montrent des décisions conformes. Les mappages ASVS peuvent différer de façon défendable — le correcteur vérifie format et complétude, pas le contrôle choisi.

## 15. CLEANUP

```bash
rm -f "$(git rev-parse --show-toplevel)/labs/L03-04-findings-triage-asvs/practice/findings-review.txt"
# conservez les artefacts practice/ comme preuves d'atelier
```

## 16. Checklist de preuves

- [ ] `practice/findings-register.json` — les 6 findings, mappés ASVS, décisions + preuves
- [ ] `practice/triage-summary.md` — décisions par sévérité citant ASVS
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *Tâche 2, ids « inventés »* : les ids doivent correspondre exactement aux fixtures (`SAST-001`, pas `sast-1`).
- *Tâche 3 rejette votre id ASVS* : le format est `V` + chiffres + parties `.pointillées` optionnelles — `V5`, `V5.3`, `V5.3.3` valides ; `5.3.3` ou `xss` non.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (1/5). VM : **NON EXÉCUTÉE** — aucun outil externe requis, artefacts pure-Python.

## Definition of Done

Les 6 findings normalisés ; chaque entrée mappée ASVS avec décision et preuve ; les entrées d'acceptation de risque justifiées ; résumé rédigé ; correcteur 5/5.
