# L05-03 — Dossier de preuves de release

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Praticien · **Durée :** 90 minutes

## 1. Scénario métier

L'autorité de release de SecureBank n'acceptera pas un « les ateliers ont passé » verbal — il faut un dossier : chaque artefact collecté, indexé et lié par digest pour que quiconque puisse recalculer les hachés et détecter une altération. C'est le dossier que l'auditeur ouvre en premier.

> 🚀 **Projet de release — Phase 5/5 — Pipeline sécurisé & release.** Avant la décision du capstone, assemblez la preuve. **Entrée :** artefacts produits aux phases 0–4 (jeu d'exemples fourni). **Livrables :** `evidence/` + `evidence-index.json` + `manifest.md` — la même discipline de liaison par digest que le manifeste du capstone L05-02 applique à l'échelle. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Collecter les artefacts des ateliers dans `practice/evidence/`, indexer chacun avec son digest sha256 et une description, et rédiger le manifeste qui explique ce que chaque artefact prouve.

> 📦 **Livrables attendus :** `practice/evidence/` (fichiers artefacts), `practice/evidence-index.json` (index des digests), `practice/manifest.md` (résumé pour le relecteur), `practice/validation-evidence.txt` (sortie du correcteur).

> **Dépend de :** artefacts d'ateliers antérieurs (fixtures fournis — l'atelier fonctionne de façon autonome). Alimente : L05-02 — le format d'index reflète les entrées de preuves du manifeste du capstone.

## 3. Objectifs pédagogiques

- Assembler un dossier de preuves prêt pour revue avec un nommage cohérent.
- Lier chaque artefact par sha256 pour rendre détectables obsolescence et altération.
- Distinguer *index* (vérifiable par machine) et *manifeste* (résumé humain).
- Comprendre pourquoi « collecter les preuves à la fin » échoue — elles se produisent par phase.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  subgraph Phases
    A[l00-01 readiness] --> EV
    B[l02-01 triage] --> EV
    C[l04-02 signing policy] --> EV
    D[l05-01 policy report] --> EV
  end
  EV[dossier evidence/] --> Hash[sha256 par fichier]
  Hash --> Idx[evidence-index.json<br/>vérifiable par machine]
  Idx --> Man[manifest.md<br/>résumé pour relecteur]
  Man --> Gate[Autorité de release :<br/>recalculer, comparer, décider]
```

Le digest est la frontière de confiance : l'index n'est honnête que si recalculer le haché de chaque fichier reproduit la valeur consignée. Cette propriété permet au relecteur de vérifier le dossier sans faire confiance à l'auteur.

## 5. Prérequis

Python 3.12+, Git, `sha256sum` (coreutils — présent sous Linux/macOS/WSL2 ; Git Bash l'a aussi). Aucun service externe requis — les artefacts d'exemple sont fournis.

## 6. Environnement de départ

- `fixtures/sample-evidence/` : quatre artefacts tenant lieu de sorties d'ateliers antérieurs.
- `starter/evidence-index.json` : une entrée incomplète (sha256/description vides).
- `solution/` : un dossier complet, aux hachés valides.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant E as Fichiers de preuve
    participant H as sha256sum
    participant X as evidence-index.json
    participant G as Portail
    Dev->>E: collecte les sorties par atelier
    E->>H: hache chaque artefact
    H-->>Dev: valeurs sha256
    Dev->>X: entrées : fichier + hash + description
    X->>G: complétude + intégrité
    G-->>Dev: pack infalsifiable
```

Un dossier de preuves répond à « prouvez-le » une fois, de façon permanente : plutôt que de ré-exécuter chaque atelier, le relecteur recalcule les digests. Deux documents, deux publics — l'**index** est un JSON qu'une porte consomme ; le **manifeste** est la prose qu'un humain lit. C'est exactement ce que `capstone-manifest.json` de L05-02 fait sur 13 contrôles.

> **Variante deck (atelier 05.3) :** « Dossier de preuves » (1,5 h) — même livrable ; le deck collecte des fichiers `evidence/NN.*` par module.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Préparer le dossier de preuves

- **Répertoire de travail :** `labs/L05-03-evidence-pack`
- **Cible :** `practice/evidence/`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L05-03 2>/dev/null || git switch practice/L05-03   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L05-03-evidence-pack/practice/evidence"
cp "$R"/labs/L05-03-evidence-pack/fixtures/sample-evidence/* "$R/labs/L05-03-evidence-pack/practice/evidence/"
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


Créez `practice/evidence-index.json` — copiez ce code :

```json
{
  "pack": "securebank release evidence index",
  "entries": [
    {
      "lab": "L00-01",
      "file": "l00-01-readiness.txt",
      "sha256": "",
      "description": ""
    }
  ]
}
```

```bash
code "$R/labs/L05-03-evidence-pack/practice/evidence-index.json"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L05-03-evidence-pack/practice/evidence-index.json")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L05-03-evidence-pack/starter/evidence-index.json" "$R/labs/L05-03-evidence-pack/practice/evidence-index.json"
```

</details>

### Tâche 2 — Compléter les champs de l'index

- **Fichier cible :** `practice/evidence-index.json`

Calculez les vrais digests et remplissez chaque entrée : `lab`, `file`, `sha256` (64 hex minuscules), `description`.

```bash
cd "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence" && sha256sum *
```

<details>
<summary>Discipline du digest</summary>

Collez la sortie de `sha256sum` telle quelle — retaper un haché fait toujours échouer la vérification. Tout l'enjeu est la liaison vérifiable par machine.

</details>

### Tâche 3 — Vérifier que chaque haché correspond au fichier

- **Fichier cible :** `practice/evidence-index.json`

Le correcteur recalcule chaque digest sur `practice/evidence/<file>` — une discordance signifie que l'artefact a changé après indexation (preuve obsolète) ou que le fichier n'a pas été copié (référence cassée).

### Tâche 4 — Couvrir les quatre artefacts requis

- **Fichier cible :** `practice/evidence-index.json`

Le dossier doit indexer `l00-01-readiness.txt`, `l02-01-triage-summary.md`, `l04-02-signing-policy.json`, `l05-01-policy-report.json` — un dossier qui laisse tomber une phase cache une lacune.

### Tâche 5 — Rédiger manifest.md

- **Fichier cible :** `practice/manifest.md` (à créer)

Pour chaque artefact : ce qu'il prouve, quel contrôle il atteste, pourquoi le sha256 le lie. Plus qu'un listing — le résumé exécutif du relecteur.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L05-03-evidence-pack/validation/verify.py" --target "$R/labs/L05-03-evidence-pack/practice" \
  | tee "$R/labs/L05-03-evidence-pack/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi une discordance de haché échoue-t-elle fermé plutôt que d'avertir ?
2. Pour quoi l'index et le manifeste sont-ils chacun optimisés ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Altérez un artefact après indexation** (la liaison hash doit casser) :

```bash
R="$(git rev-parse --show-toplevel)"
echo "tampered" >> "$R/labs/L05-03-evidence-pack/practice/evidence/l00-01-readiness.txt"
```

**Étape 2 — Lancez le correcteur — la tâche 3 doit échouer :**

```bash
python3 "$R/labs/L05-03-evidence-pack/validation/verify.py" --target "$R/labs/L05-03-evidence-pack/practice"
```

**Attendu :** `[FAIL] Task 3`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez l'artefact depuis la fixture :**

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/fixtures/sample-evidence/l00-01-readiness.txt" "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/practice/evidence/l00-01-readiness.txt"
```

**Étape 2 — Relancez le correcteur — confirmez 5/5 :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-03-evidence-pack/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`. La leçon : une mutation post-indexation est indiscernable d'une altération malveillante.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi collecter les preuves par phase plutôt que de les reconstruire à la fin ? Qu'est-ce qu'un digest *ne peut pas* prouver sur un artefact (indice : authenticité du contenu vs intégrité des octets) ?

## 13. CHALLENGE — Ingénierie autonome

Générez `evidence-index.json` par programmation : un petit script qui parcourt `evidence/`, calcule les digests et émet l'index — car les index maintenus à la main dérivent.

## 14. SOLUTION — Implémentation de référence

`solution/` contient un dossier aux hachés valides. Vos descriptions peuvent différer ; les digests doivent correspondre octet pour octet puisque les fixtures sont fixes.

## 15. CLEANUP

```bash
# le contenu d'evidence/ constitue vos artefacts d'atelier — conservez-le
```

## 16. Checklist de preuves

- [ ] `practice/evidence/` — les quatre artefacts
- [ ] `practice/evidence-index.json` — champs complets, digests valides
- [ ] `practice/manifest.md` — résumé pour le relecteur
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *Discordance sha256 après copie* : vérifiez la conversion de fins de ligne (Git autocrlf réécrit les fichiers texte — hachez le fichier *en place*, pas avant de copier).
- *Fichier requis « manquant »* : les noms doivent correspondre exactement, casse comprise.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (1/5). VM : **NON EXÉCUTÉE** — artefacts pure-Python, aucun outil externe.

## Definition of Done

Dossier préparé, indexé avec des digests valides, tous les artefacts requis couverts, manifeste rédigé, correcteur 5/5.
