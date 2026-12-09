# L03-01 — Analyse de sécurité du code source avec Semgrep (SAST)

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · Praticien · 90 minutes

## 1. Scénario métier

L'API de transactions SecureBank est examinée avant sa mise en production. L'équipe a besoin d'une détection reproductible au niveau du code source et de preuves de remédiation, sans considérer la sortie d'un scanner comme une preuve d'exploitabilité.

> 🚀 **Projet de release — Phase 3/5 — Tests de sécurité applicative.** Le code de l'artefact est analysé statiquement : écrivez une règle Semgrep qui détecte le sink HTML construit par interpolation f-string, puis prouvez que le nouveau scan ne remonte plus le finding après correction. **Entrée :** `fixtures/app.py` (sink XSS). **Livrables :** `practice/app.py` et une règle personnalisée — preuves SAST réutilisées par le capstone. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Détecter des motifs de code source dangereux, expliquer le flux de données, les corriger et prouver que l'implémentation corrigée ne déclenche plus les règles de formation.

> 📦 **Livrables attendus :**
> - `practice/app.py` — sortie HTML corrigée et échappée ;
> - `practice/python-security.yml` — au moins deux règles Semgrep ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

> 🔗 **Dépendance :** aucune (premier atelier du module). **Suite :** le même gate SAST est exécuté en CI et dans la politique de pipeline L05-01.

## 3. Objectifs pédagogiques

À la fin de l'atelier, vous serez capable de :

- expliquer le périmètre du SAST, les notions de source, sink et niveau de confiance d'une règle ;
- exécuter Semgrep sur des fixtures positives et négatives ;
- trier les faux positifs et documenter les préconditions d'exploitabilité ;
- corriger un finding et produire une preuve de retest reproductible.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Dev[Environnement développeur] -->|modifications source non fiables| Repo[Dépôt source soumis à revue]
  Repo -->|checkout en lecture seule| Scan[Moteur de règles Semgrep]
  Scan --> Findings[Rapport de findings]
  Findings --> Gate[Politique de findings fail-closed]
  Gate -->|pass| Review[Revue de code humaine]
  Gate -->|block| Fix[Remédiation]
  Fix --> Scan
```

Le dépôt source constitue une entrée non fiable pour le scanner. Les rapports peuvent contenir des extraits de code : assainissez-les avant tout partage externe.

## 5. Prérequis

- Python 3.12 ou supérieur.
- Git.
- CLI Semgrep **1.188.0** (version de référence CI).
- Shell Bash ou PowerShell.
- Un clone local du dépôt.

Aucun privilège élevé ni aucune cible externe ne sont nécessaires.

Vérifiez les versions avant de commencer :

```bash
python3 --version
git --version
semgrep --version
```

**Explication :** ces commandes affichent les versions réellement disponibles. Vérifiez que Python est en version 3.12 ou supérieure et que Semgrep correspond à la version de référence du cours. Ne supposez pas qu'une version installée globalement est identique à celle utilisée en CI.

Semgrep absent ? N'utilisez PAS `snap` (paquet non officiel, tire tout snapd) — le dépôt fournit un installateur venv épinglé :

```bash
bash "$(git rev-parse --show-toplevel)/env/vagrant/scripts/installer.sh" sast   # crée ~/venv-semgrep avec semgrep==1.118.0
export PATH="$HOME/venv-semgrep/bin:$PATH"                                      # requis par les commandes `semgrep` ci-dessous
```

## 6. Environnement de départ

Les ressources du laboratoire sont :

- `fixtures/vulnerable_app.py` : motifs volontairement vulnérables ;
- `fixtures/fixed_app.py` : référence de remédiation ;
- `rules/python-security.yml` : règles locales de formation ;
- `validation/verify.py` : correcteur local ;
- `practice/` : répertoire de travail de l'apprenant, à créer.

Conservez les rapports générés hors des répertoires versionnés, sauf s'ils ont été assainis. Les rapports Semgrep peuvent inclure des extraits du code analysé.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant Src as Code source
    participant SG as Semgrep + règles
    participant F as Findings (SARIF)
    Dev->>SG: semgrep --config <règles> <cible>
    SG->>Src: analyse motifs + taint
    Src-->>SG: correspondances par règle
    SG-->>F: findings tagués par sévérité
    F-->>Dev: fichier:ligne + règle → corriger ou justifier
```

Le SAST inspecte le code source sans exécuter l'application. Un finding est un signal qui doit être examiné, et non une vulnérabilité dont l'exploitation est automatiquement confirmée. La précision d'une règle dépend notamment de la syntaxe, du support du langage, du contexte et de la couverture.

### Règles locales vs packs du Registry

Cet atelier scanne avec un `python-security.yml` **local** — hermétique et déterministe (sans réseau, comportement épinglé). L'autre source `--config` est le **Semgrep Registry** : packs curés sous `p/<nom>` :

| Pack de règles | Objectif |
|---|---|
| `p/default` | Sécurité générale + qualité de code |
| `p/security-audit` | Audit de sécurité approfondi |
| `p/owasp-top-ten` | Classes de vulnérabilités OWASP Top 10 |
| `p/cwe-top-25` | Principales faiblesses CWE Top 25 |
| `p/python` / `p/javascript` | Règles spécifiques au langage |
| `p/secrets` | Détection de secrets codés en dur |
| `p/sql-injection` | Sinks d'injection SQL |
| `p/terraform` | Analyse de sécurité Terraform |

```bash
semgrep scan --config p/owasp-top-ten practice/app.py    # couverture large, nécessite le réseau
```

Les configs Registry envoient des métriques pseudonymes à semgrep.dev — `--metrics=off` pour désactiver (les fichiers locaux n'en émettent pas). Pattern production : épingler la version d'un pack ou vendorer ses règles dans le repo — ne jamais laisser une config mutable du registry changer silencieusement votre porte.

**Notions à maîtriser :**

- **Source :** origine d'une donnée, par exemple un paramètre HTTP contrôlé par un utilisateur.
- **Sink :** opération sensible dans laquelle la donnée est utilisée, par exemple l'insertion d'une chaîne non échappée dans une page HTML.
- **Finding :** correspondance entre un motif détecté et une règle.
- **Faux positif :** correspondance qui ne représente pas le risque supposé dans le contexte réel.
- **Faux négatif :** vulnérabilité réelle qui n'est pas détectée par la règle.

Une règle basée sur une expression régulière ou un motif syntaxique simplifié ne suit pas nécessairement le flux d'une valeur entre plusieurs variables. Il faut donc examiner le code et les limites de la règle avant de conclure.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Copier les fixtures dans `practice/` et analyser la baseline

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles :** `labs/L03-01-sast-semgrep/practice/app.py` et `practice/python-security.yml` (à créer).

1. **Créer une branche et le répertoire de travail.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L03-01 2>/dev/null || git switch practice/L03-01   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice"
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


   **Explication :**
   - `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
   - `mkdir -p` crée le répertoire `practice` et ne renvoie pas d'erreur s'il existe déjà.

2. **Copier le code vulnérable et les règles de départ.**

   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
   cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules/python-security.yml" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml"
   ```

   **Explication :**
   - Le premier `cp` copie la fixture vulnérable dans le fichier que vous allez modifier.
   - Le second copie la configuration de règles afin que vous puissiez l'étendre sans modifier la référence partagée.
   - Les fixtures originales restent inchangées et servent de référence de comparaison.

3. **Lancer Semgrep sur la baseline vulnérable.**

   ```bash
   semgrep scan --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml" "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
   ```

   **Explication :**
   - `semgrep scan` lance l'analyse statique.
   - `--config` désigne le fichier YAML contenant les règles.
   - Le dernier argument désigne le fichier source analysé.
   - La sortie doit montrer exactement un finding `d2ai.python.unsafe-html-interpolation` sur le code vulnérable copié.

   **Vérification de la Tâche 1 :** le scan doit signaler exactement un finding `d2ai.python.unsafe-html-interpolation`. Si vous obtenez `0 findings`, vérifiez le chemin de configuration et que `paths.include` couvre bien `practice/app.py`.

### Tâche 2 — Corriger `practice/app.py` avec un échappement HTML contextuel

- **Fichier cible :** `labs/L03-01-sast-semgrep/practice/app.py` (à modifier).
- **Objectif :** importer le module `html` et appliquer `html.escape(display_name, quote=True)` à la valeur `display_name` avant de construire le HTML.

1. **Modifier `practice/app.py`.** Remplacez l'interpolation non sûre par un échappement inline dans la f-string :

   ```python
   import html

   def render_profile(display_name: str) -> str:
       return f"<html><h1>{html.escape(display_name, quote=True)}</h1></html>"
   ```

   **Explication :**
   - `import html` importe le module standard Python dédié aux opérations HTML.
   - `html.escape(..., quote=True)` échappe les caractères spéciaux HTML, y compris les guillemets.
   - L'échappement est appliqué directement à la valeur interpolée dans la f-string, au point où elle atteint le sink HTML.
   - Ne supprimez pas l'échappement et ne faites pas confiance à une valeur simplement parce qu'elle est annotée `str`.

2. **Relancer Semgrep et vérifier la disparition du finding CWE-79.**

   ```bash
   semgrep scan --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/python-security.yml" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py" --json | python3 -c "import json,sys; print(len(json.load(sys.stdin)['results']), 'finding(s)')"
   ```

   **Explication :**
   - La première partie exécute Semgrep avec la même configuration, mais demande une sortie JSON.
   - Le caractère `|` transmet le JSON à Python via l'entrée standard.
   - `python3 -c` exécute une courte instruction Python.
   - `json.load(sys.stdin)` analyse le rapport JSON.
   - `['results']` récupère la liste des findings et `len(...)` en compte le nombre.

   <badge color="success">Sortie attendue</badge>

   ```text
   0 finding(s)
   ```

   > 📝 **Note sur la précision de la règle :** dans du code réel, `safe_name = html.escape(...)` suivi de `f"...{safe_name}..."` peut constituer une correction valide. Toutefois, la règle regex simplifiée ne sait pas prouver que `safe_name` a été échappé : elle continuera donc à détecter le motif. L'appel inline `html.escape(...)` est ce qui fait disparaître ce finding dans cet exercice. Cette limite illustre le comportement de faux positif à analyser dans EXPLAIN.

### Tâche 3 — Ajouter une deuxième règle Semgrep dans `practice/python-security.yml`

- **Fichier cible :** `labs/L03-01-sast-semgrep/practice/python-security.yml` (à modifier).
- **Objectif :** ajouter une deuxième règle sous `rules:`, par exemple pour détecter `subprocess.run(..., shell=True)` ou `eval(...)`.

La configuration de départ contient déjà `paths.include` couvrant `**/app.py`. Votre nouvelle règle doit déclarer son propre périmètre ou partager explicitement la liste d'inclusion existante.

Pour chaque règle, documentez :
- son identifiant unique ;
- le langage et les chemins concernés ;
- le motif détecté ;
- la sévérité et la catégorie CWE si elles sont pertinentes ;
- un exemple positif qui doit déclencher la règle ;
- un exemple négatif qui ne doit pas la déclencher ;
- les limites connues et les faux positifs possibles.

<details>
<summary>💡 Astuce — vérifier la syntaxe Python avant Semgrep</summary>

Exécutez `python3 -m py_compile `labs/L03-01-sast-semgrep/practice/app.py` pour détecter immédiatement les erreurs de syntaxe. Cette commande compile le fichier sans lancer l'application.

</details>

### Tâche 4 — Comparer avec un pack du Semgrep Registry *(optionnel, nécessite le réseau)*

- **Fichiers cibles :** `labs/L03-01-sast-semgrep/practice/registry-vulnerable.json`, `practice/registry-fixed.json` (à créer)
- **Objectif :** exécuter un pack curé `p/*` sur le même code et observer en quoi sa couverture diffère de votre règle locale.

1. Scannez la **baseline vulnérable** puis votre fichier **corrigé** avec le pack OWASP :

   ```bash
   semgrep scan --config p/owasp-top-ten --metrics=off \
     --json --output "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/registry-vulnerable.json" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/fixtures/vulnerable_app.py"

   semgrep scan --config p/owasp-top-ten --metrics=off \
     --json --output "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/registry-fixed.json" \
     "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py"
   ```

2. Listez les identifiants de règles déclenchées par le pack, puis comparez couverture locale vs registry :

   ```bash
   python3 -c "import json; print([r['check_id'] for r in json.load(open('practice/registry-vulnerable.json'))['results']])"
   ```

3. **Consignez dans votre evidence :** le pack peut **ne pas** détecter l'interpolation CWE-79 que votre règle locale attrape — les packs génériques ciblent des formes de sinks/sources courantes, pas le motif spécifique de votre application. C'est la leçon : les packs donnent de l'ampleur (des centaines de règles revues, zéro écriture), les règles locales donnent de la précision sur *votre* code. Un pipeline exécute les deux : le pack comme porte de base, le fichier local pour les motifs propres à l'organisation. Et comme `p/*` évolue entre deux exécutions, épinglez/vendorez les versions en CI — votre compte de findings ne doit pas dériver parce que le registry a changé.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi `html.escape(...)` placé dans la f-string satisfait-il la règle alors qu'une interpolation directe `{name}` ne la satisfait pas ?
2. Quelle différence existe entre un *finding* et une *vulnérabilité exploitable* dans un contexte SAST ?

Lancez le correcteur local depuis la racine du dépôt :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/validation-evidence.txt"
```

**Explication :**
- `python3` exécute le correcteur avec l'interpréteur Python 3.
- Le chemin après le nom du script désigne le répertoire du laboratoire.
- `--target practice` demande de vérifier les livrables de l'apprenant.
- `tee` affiche le résultat dans le terminal et l'enregistre dans `validation-evidence.txt`.

<badge color="success">Sortie attendue</badge>

```text
[PASS] Task 1 — practice/app.py compiles and escapes HTML output
[PASS] Task 2 — practice/python-security.yml defines >= 2 Semgrep rules
LAB SCORE: 2/2 PASS
```

Vérifiez également les fixtures de référence utilisées en CI :
- `fixtures/vulnerable_app.py` doit déclencher `d2ai.python.unsafe-html-interpolation` ;
- `fixtures/fixed_app.py` doit retourner zéro finding pour cette règle.

Un correcteur vert ne remplace pas l'analyse de la précision de vos règles : les cas positifs et négatifs doivent être compris et documentés.

## 10. BREAK — Panne contrôlée

**Étape 1 — Introduisez un deuxième sink non sûr dans une copie** du fichier corrigé (ne modifiez pas les preuves de baseline — travaillez sur la copie `/tmp`) :

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/practice/app.py" /tmp/app-broken.py
# Réintroduire une interpolation brute, par exemple remplacer la sortie escape(...) par {name}
sed -i 's/{html\.escape(/{/g' /tmp/app-broken.py 2>/dev/null || true
```

**Étape 2 — Rescannez la copie cassée — le finding doit réapparaître :**

```bash
~/venvs/semgrep-lab/bin/semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py 2>/dev/null || \
  python3 -m semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py
```

**Explication :**
- `cp` crée une copie temporaire du fichier corrigé ; le fichier de travail `practice/app.py` reste intact.
- Le commentaire indique le défaut à réintroduire : une interpolation brute non échappée.
- `sed -i` tente de modifier la copie temporaire. `2>/dev/null` masque les messages d'erreur de cette tentative et `|| true` évite d'interrompre l'exercice si le motif ne correspond pas exactement.
- La première invocation utilise le binaire Semgrep de l'environnement virtuel du laboratoire.
- Si ce binaire n'est pas disponible ou échoue, le second membre du `||` tente l'exécution via le module Python.

**Résultat attendu :** `python.unsafe-html-interpolation` doit réapparaître sur le chemin non échappé.

> ⚠️ Si le remplacement `sed` ne produit pas exactement le défaut attendu, éditez `/tmp/app-broken.py` manuellement, puis relancez Semgrep. Vérifiez le contenu de la copie avant de conclure que le scanner a détecté ou manqué le défaut.

## 11. FIX — Diagnostic et remédiation

Appliquez la chaîne obligatoire :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Corrigez le flux de données non sûr** dans la copie (encodage de sortie adapté au contexte via `html.escape`, ou accès paramétrés), puis relancez l'analyse dessus :

```bash
python3 -m semgrep --config "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/rules" /tmp/app-broken.py
```

**Attendu :** zéro finding lié à cette règle sur la copie corrigée.

**Étape 2 — Confirmez que votre `practice/` conserve les critères de réussite :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-01-sast-semgrep/validation/verify.py" --target practice
```

Documentez la preuve avant/après. Expliquez pourquoi le scanner a détecté le motif, ce que la correction change dans le flux source-sink et ce que la règle ne peut toujours pas démontrer.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez :

1. quel motif la règle détecte précisément ;
2. quels cas elle ne détecte pas ;
3. comment une entrée contrôlée par un attaquant peut atteindre un sink ;
4. pourquoi une correspondance peut être un faux positif ;
5. pourquoi un scan sans finding ne constitue pas une preuve de sécurité.

Distinguez la couverture de la règle, la couverture du code et la sécurité effective de l'application. Un scan propre peut signifier que le code est sûr pour le motif examiné, mais aussi que la règle est incomplète ou que le chemin vulnérable n'a pas été analysé.

## 13. CHALLENGE — Ingénierie autonome

Ajoutez une règle qui détecte une invocation dangereuse de sous-processus, par exemple `subprocess.run(..., shell=True)`.

Remettez :
- la règle et sa justification ;
- une fixture positive qui doit déclencher la règle ;
- une fixture négative qui ne doit pas la déclencher ;
- le résultat attendu et le résultat observé ;
- une discussion sur les faux positifs et les limites ;
- une preuve de non-régression après correction.

Ne copiez pas la solution de référence avant d'avoir terminé votre propre implémentation.

## 14. SOLUTION — Implémentation de référence

La référence formateur est constituée de `rules/python-security.yml` et de `fixtures/fixed_app.py`. Comparez le comportement des règles et la justification de la remédiation uniquement après avoir réalisé le challenge de façon autonome.

## 15. CLEANUP — Nettoyage

Supprimez les rapports générés contenant des extraits de code, les environnements virtuels temporaires et les variantes de challenge. Vérifiez qu'aucun identifiant, secret ou code source sensible n'a été ajouté à Git.

Exemples de contrôles :

```bash
git status --short
git diff --check
```

**Explication :** `git status --short` liste les fichiers modifiés ou non suivis ; `git diff --check` recherche les erreurs d'espacement dans les modifications. Ces contrôles ne remplacent pas une revue des fichiers avant commit.

## 16. Liste de contrôle des preuves

- [ ] Commit exact, système d'exploitation, architecture et version Semgrep consignés.
- [ ] Fixture vulnérable détectée avec l'identifiant de règle attendu.
- [ ] Fixture corrigée sans finding cible.
- [ ] Panne contrôlée et récupération documentées.
- [ ] Preuves de remédiation et de retest hachées.
- [ ] Rapports assainis et nettoyage vérifié.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| Aucun finding | Sortie de la règle et différence entre fixtures | Chemin de règle/configuration incorrect ou motif modifié | Vérifier le chemin de configuration et tester une fixture positive connue |
| La fixture corrigée est encore détectée | Étendue du match et contexte du code | Règle trop large ou remédiation incomplète | Affiner la règle ou corriger réellement le chemin source-sink |
| YAML invalide | Ligne et colonne du parseur | Erreur d'indentation ou de schéma | Valider le YAML de la règle avant le scan |
| Le rapport divulgue du code source | Présence d'extraits dans le JSON | Rapport brut partagé à l'extérieur | Assainir le rapport ou le conserver dans un emplacement privé |

> 🛡️ **Bonne pratique :** ne publiez pas automatiquement les rapports SAST bruts. Ils peuvent contenir du code propriétaire, des chemins internes ou des extraits sensibles.

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop.** Les preuves GitHub Actions ne satisfont pas cette matrice de postes de travail.

Exécutez le parcours apprenant complet sur les deux snapshots et capturez :
- système d'exploitation et build ;
- architecture ;
- SHA du commit exact ;
- versions des outils ;
- commandes réellement exécutées ;
- résultats positifs et négatifs ;
- nettoyage ;
- preuves SHA-256.

Consignez PASS/FAIL/BLOCKED/NOT RUN pour chaque plateforme. Ne déduisez jamais une réussite Windows d'une CI Linux.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 2/2 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L03-01/run-log.txt` sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

Les deux fixtures se comportent comme prévu, l'apprenant explique la couverture des règles et le risque résiduel, le challenge indépendant est accompagné de preuves, les rapports sont assainis et le nettoyage est vérifié.
