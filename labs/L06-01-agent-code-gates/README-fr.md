# L06-01 — Portes pour le code généré par agent

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Avancé · **Durée :** 2 heures

## 1. Scénario métier

SecureBank laisse désormais un agent de codage ouvrir des PRs. La bande passante de revue ne suit pas une machine qui ne dort jamais — les PRs d'agent reçoivent donc un traitement *plus strict* que les PRs humaines : label obligatoire, toutes les analyses appliquées, relecteur humain requis, et un jeton qui ne touche pas `main`. Le code d'agent n'a aucun passe-droit.

> 🚀 **Projet de release — Extension Phase 5/5 (IA).** Le pipeline durci (L05-01) fait face à une nouvelle classe d'auteur. **Entrée :** un agent qui ouvre des PRs. **Livrables :** `agent-pr.yml` + `CODEOWNERS` — la politique de porte qui rend les PRs d'agent sûres à fusionner. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Construire un workflow de PR qui ne se déclenche que pour les PRs `agent-generated`, impose SAST+secrets+SCA, garde les permissions au moindre privilège, et exige l'accord humain via CODEOWNERS.

> 📦 **Livrables attendus :** `practice/agent-pr.yml` (workflow à portes), `practice/CODEOWNERS` (règle de relecteur humain).

> **Dépend de :** L05-01 (confiance du pipeline). Alimente : le modèle d'autonomie graduée par risque formalisé en L06-03.

## 3. Objectifs pédagogiques

- Soumettre le CI au label `agent-generated` pour que les seules PRs d'agent paient le péage renforcé.
- Appliquer la batterie complète d'analyses (Semgrep, gitleaks, pip-audit) au code généré.
- Contraindre le jeton du workflow (`permissions:`) — les scopes d'écriture vivent sur les branches, jamais sur main.
- Exiger l'approbation humaine via CODEOWNERS comme bloqueur de merge.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Agent[L'agent ouvre une PR<br/>label : agent-generated] --> WF[agent-pr.yml :<br/>job soumis au label]
  WF --> S1[semgrep --error]
  WF --> S2[gitleaks --exit-code]
  WF --> S3[pip-audit --fail-level]
  S1 & S2 & S3 --> Green{analyses vertes ?}
  Green -->|oui| CO[CODEOWNERS :<br/>revue humaine requise]
  Green -->|non| Block[merge BLOQUÉ]
  CO --> Merge[merge autorisé]
```

Le label est le signal de confiance ; les analyses traitent le risque du code ; CODEOWNERS traite le vide de responsabilité — qui a approuvé du code écrit par machine.

## 5. Prérequis

Compréhension de GitHub Actions (L05-01). Pas de cluster — l'atelier est du travail YAML/artefacts pur ; le correcteur valide la structure.

## 6. Environnement de départ

- `starter/agent-pr.yml` : se déclenche sur toutes les PRs, aucune analyse, aucun bloc permissions.
- `starter/CODEOWNERS` : commentaire seul.
- `solution/` : workflow à portes + règle de propriétaire.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant A as Agent
    participant PR as PR + label agent-generated
    participant W as Portails du workflow
    participant H as Humain (CODEOWNERS)
    A->>PR: ouvre une PR avec changements
    PR->>W: si label agent-generated → portails lancés
    W-->>PR: checks rapportés
    PR->>H: CODEOWNERS exige une revue humaine
    alt approuvé
        H-->>PR: merge autorisé
    else non approuvé
        H-->>PR: bloqué — pas d'auto-merge agent
    end
```

Le code généré échoue différemment du code humain : plus de volume, des défauts plus subtils, des sorties plausibles-mais-fausses. Le modèle de contrôle inverse « faire confiance puis vérifier » en « toujours vérifier » — chaque PR d'agent porte un label de provenance, exécute toute la batterie, et attend un humain nommé. `pull_request` (et non `pull_request_target`) compte encore plus ici : les workflows écrits par agent ne doivent jamais obtenir les privilèges du jeton du dépôt sur du code non fiable.

> **Variante deck (atelier 06.1) :** la porte de PR d'agent du deck — label + analyses + CODEOWNER humain + jeton à portée branche. `gh pr checks 42` est la vue de vérification du relecteur.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Déclencher sur pull_request

- **Fichier cible :** `practice/agent-pr.yml`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L06-01 2>/dev/null || git switch practice/L06-01   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L06-01-agent-code-gates/practice"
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


Créez `practice/agent-pr.yml` — copiez ce code :

```yaml
name: agent-pr
on:
  pull_request:

jobs:
  agent-gates:
    runs-on: ubuntu-latest
    steps:
      - run: echo "todo"
```

```bash
code "$R/labs/L06-01-agent-code-gates/practice/agent-pr.yml"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L06-01-agent-code-gates/practice/agent-pr.yml")
```

Créez `practice/CODEOWNERS` — copiez ce code :

```text
# Require a human review on every PR — complete the owner rule.
```

```bash
code "$R/labs/L06-01-agent-code-gates/practice/CODEOWNERS"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L06-01-agent-code-gates/practice/CODEOWNERS")
```

<details>
<summary>⚡ **Raccourci** — copier les fichiers prêts à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L06-01-agent-code-gates/starter/agent-pr.yml" "$R/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
cp "$R/labs/L06-01-agent-code-gates/starter/CODEOWNERS" "$R/labs/L06-01-agent-code-gates/practice/CODEOWNERS"
```

</details>

### Tâche 2 — Soumettre au label `agent-generated`

- **Fichier cible :** `practice/agent-pr.yml`

Ajoutez la condition du job : `if: contains(github.event.pull_request.labels.*.name, 'agent-generated')`.

<details>
<summary>Pourquoi une porte à label ?</summary>

Les PRs humaines ne devraient pas payer pour des analyses conçues pour la sortie machine ; les PRs non labellisées ne devraient pas non plus les sauter en silence — le bot doit labelliser ses propres PRs (ou une étape de triage le fait).

</details>

### Tâche 3 — Appliquer les trois analyses

- **Fichier cible :** `practice/agent-pr.yml`

Étapes : `semgrep --config rules/ --error`, `gitleaks git --exit-code 1`, `pip-audit --requirement requirements.txt --fail-level high`. Chacune doit pouvoir faire échouer le job.

### Tâche 4 — Déclarer `permissions:` en moindre privilège

- **Fichier cible :** `practice/agent-pr.yml`

`permissions: contents: read` au niveau workflow. Les permissions d'écriture (commentaires, mises à jour de PR) vont sur l'étape/le job précis qui en a besoin — sur la *branche* de l'agent, jamais sur main.

### Tâche 5 — Exiger un humain dans CODEOWNERS

- **Fichier cible :** `practice/CODEOWNERS`

Ajoutez une règle de propriétaire, ex. `* @d2-secu` — avec la protection de branche « require review from code owners », cela devient un bloqueur de merge.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L06-01-agent-code-gates/validation/verify.py" --target "$R/labs/L06-01-agent-code-gates/practice" \
  | tee "$R/labs/L06-01-agent-code-gates/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi `pull_request` et jamais `pull_request_target` pour le code d'agent ?
2. Qu'ajoute CODEOWNERS que les paramètres de relecteurs requis seuls n'apportent pas ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Sauvegardez le workflow, puis supprimez la porte à label** (le workflow s'applique à toutes les PRs — ou aucune) :

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L06-01-agent-code-gates/practice/agent-pr.yml" /tmp/agent-pr.yml.bak
sed -i "/agent-generated/d" "$R/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
```

**Étape 2 — Lancez le correcteur — la tâche 2 doit échouer :**

```bash
python3 "$R/labs/L06-01-agent-code-gates/validation/verify.py" --target "$R/labs/L06-01-agent-code-gates/practice"
```

**Attendu :** `[FAIL] Task 2`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez la ligne `if:` depuis la sauvegarde :**

```bash
cp /tmp/agent-pr.yml.bak "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/practice/agent-pr.yml"
```

**Étape 2 — Relancez et confirmez 5/5 :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L06-01-agent-code-gates/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`. Seconde panne optionnelle : supprimez une étape d'analyse — la tâche 3 échoue ; la porte n'est aussi forte que son maillon le plus faible.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi les PRs d'agent sont-elles *plus strictes* plutôt que dignes de confiance à égalité ? Lequel des quatre contrôles est celui de responsabilité vs ceux de correction ?

## 13. CHALLENGE — Ingénierie autonome

Ajoutez une étape de commentaire bot style `gh pr checks` qui poste le résumé des analyses sur la PR, pour que le relecteur humain voie la preuve sans ouvrir les logs de CI.

## 14. SOLUTION — Implémentation de référence

`solution/agent-pr.yml` + `solution/CODEOWNERS` montrent une porte conforme — l'ordre des étapes et les pins d'actions peuvent différer.

## 15. CLEANUP

Rien ne tourne — artefacts YAML seulement.

## 16. Checklist de preuves

- [ ] `practice/agent-pr.yml` — porte à label, 3 analyses, bloc permissions
- [ ] `practice/CODEOWNERS` — règle de propriétaire humain
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *Job sauté sur de vraies PRs* : le label doit exister sur la PR — les agents ou un workflow labeler doivent poser `agent-generated`.
- *Syntaxe `labels.*.name`* : c'est `github.event.pull_request.labels.*.name` à l'intérieur de `contains(...)`.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (1/5). VM : **NON EXÉCUTÉE** — atelier de forme d'artefacts.

## Definition of Done

Workflow soumis au label ; les trois analyses ; permissions au moindre privilège ; relecteur humain CODEOWNERS ; correcteur 5/5.
