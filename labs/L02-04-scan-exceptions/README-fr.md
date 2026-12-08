# L02-04 — Gouvernance des exceptions d'analyse

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Praticien · **Durée :** 90 minutes

## 1. Scénario métier

Le portail d'images de SecureBank ne sera jamais totalement propre — les vraies releases portent toujours des findings non exploitables dans leur contexte. Les régulateurs n'acceptent des exceptions fondées sur le risque **que** si chacune est justifiée, approuvée, limitée dans le temps et auditable. Une exception sans expiration est un angle mort permanent.

> 🚀 **Projet de release — Phase 2/5 — Build & durcissement.** Vos analyses (L02-01, L02-03) ont produit des findings impossibles à patcher aujourd'hui ; la release exige tout de même une décision défendable par finding. **Entrée :** `fixtures/scan-report.json` (4 findings). **Livrables :** `exceptions.json` + `triage-note.md` — le registre de risques gouverné que l'autorité de release examine. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Construire un registre d'exceptions gouverné : chaque exception justifiée, approuvée, limitée dans le temps et liée à un finding réel ; chaque CRITICAL non excepté fait l'objet d'une décision écrite.

> 📦 **Livrables attendus :** `practice/exceptions.json` (registre validé), `practice/triage-note.md` (décisions par finding), `practice/validation-evidence.txt` (sortie du correcteur).

> **Dépend de :** L02-01/L02-03 (findings d'analyse). Alimente : la gestion des exceptions est exercée par la porte de preuves du capstone L05-02.

## 3. Objectifs pédagogiques

- Distinguer findings atteignables et non atteignables, et ne justifier des exceptions que pour les seconds.
- Rédiger des exceptions avec id, justification, expiration et approbateur — le dossier auditable minimal.
- Échouer fermé sur une acceptation de risque expirée ou injustifiée.
- Trancher par écrit chaque finding restant (corriger / atténuer / excepter).

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Report[scan-report.json<br/>sortie scanner externe] --> Triage[Triage ingénierie :<br/>atteignable ? exploitable ?]
  Triage --> Exc[exceptions.json<br/>justifié + approuvé + expirant]
  Triage --> Note[triage-note.md<br/>décision par finding]
  Exc --> Gate[Porte de release :<br/>expiré ou injustifié = REJET]
  Note --> Gate
```

Le rapport d'analyse est une entrée externe — traitez ses étiquettes de sévérité comme des affirmations à vérifier, pas comme la vérité. Les exceptions sont la frontière de confiance : elles contournent délibérément une porte et exigent donc la piste d'audit la plus forte.

## 5. Prérequis

Python 3.12+, Git, un éditeur de texte. L02-01 et L02-03 terminés (vous savez ce que signifient les findings). Aucun scanner requis — le fixture de rapport est fourni.

## 6. Environnement de départ

- `fixtures/scan-report.json` : rapport de style trivy — 4 findings (2 CRITICAL, 1 HIGH, 1 MEDIUM) avec notes d'atteignabilité.
- `starter/exceptions.json` : volontairement cassé — justification vide, date expirée, approbateur manquant.
- `solution/` : un registre conforme + note de triage.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant SR as scan-report.json
    participant EX as exceptions.json
    participant G as Portail
    Dev->>SR: analyse les findings
    Dev->>EX: justification + expires + approver par id
    EX->>G: valide (champs, dates, longueur)
    alt expiré/vide
        G-->>Dev: FAIL — non défendable
    else gouverné
        G-->>Dev: PASS — acceptation de risque auditée
    end
```

Un CRITICAL du scanner n'est pas votre CRITICAL : la sévérité est calculée sans contexte d'atteignabilité. Une **exception** consigne « nous acceptons ce risque résiduel, pour cette raison, jusqu'à cette date, approuvé par cette personne ». En environnements régulés (PCI-DSS, SOC 2) les exceptions sont elles-mêmes des preuves d'audit — les non signées ou perpétuelles font échouer les audits et, pire, suppriment les findings pour toujours. L'expiration force la révision ; `.trivyignore` de trivy et les déclarations VEX sont les équivalents opérationnels de ce registre.

> **Variante deck (atelier 02.4) :** cet atelier implémente « Gérer les exceptions » (1,5 h) — le deck applique le même registre à la politique de porte CI introduite au module 05.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Initialiser le registre depuis le starter

- **Répertoire de travail :** racine du dépôt
- **Fichier cible :** `labs/L02-04-scan-exceptions/practice/exceptions.json` (à créer)

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L02-04 2>/dev/null || git switch practice/L02-04   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L02-04-scan-exceptions/practice"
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


Créez `practice/exceptions.json` — copiez ce code (volontairement incomplet — vous corrigez chaque champ en Tâche 2) :

```json
{
  "register": "securebank scan exceptions",
  "exceptions": [
    {
      "id": "CVE-2026-10001",
      "justification": "",
      "expires": "2025-01-01",
      "approver": ""
    }
  ]
}
```

```bash
code "$R/labs/L02-04-scan-exceptions/practice/exceptions.json"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L02-04-scan-exceptions/practice/exceptions.json")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L02-04-scan-exceptions/starter/exceptions.json" \
   "$R/labs/L02-04-scan-exceptions/practice/exceptions.json"
```

</details>

```bash
cat "$R/labs/L02-04-scan-exceptions/fixtures/scan-report.json" | python3 -c "import json,sys; [print(f['id'], f['severity'], '-', f['note']) for f in json.load(sys.stdin)['findings']]" | tee practice-review.txt
```

### Tâche 2 — Compléter chaque exception avec les quatre champs

- **Fichier cible :** `practice/exceptions.json`

Pour chaque exception renseignez : `id` (CVE-xxxx-nnnn), `justification` (>=20 car., fondée sur l'atteignabilité), `expires` (`YYYY-MM-DD`, future), `approver`. L'entrée du starter est volontairement cassée — corrigez-la plutôt que de l'étendre.

<details>
<summary>Qu'est-ce qu'une justification défendable ?</summary>

Elle doit expliquer *pourquoi le finding n'est pas exploitable dans ce déploiement* (ex. « TLS se termine à l'ingress ; le service ne parse jamais les certificats clients ») — pas « priorité basse » ni « sera corrigé plus tard ». Un tiers lisant seulement la justification doit pouvoir vérifier l'affirmation.

</details>

### Tâche 3 — Fixer l'expiration pour qu'une acceptation obsolète échoue fermé

- **Fichier cible :** `practice/exceptions.json`

Chaque `expires` doit être une date ISO future. Le correcteur compare à aujourd'hui — une date comme le `2025-01-01` du starter échoue. Utilisez un horizon de revue réaliste (6–12 mois).

### Tâche 4 — N'excepter que des findings existants

- **Fichier cible :** `practice/exceptions.json`

Chaque `id` doit apparaître dans `fixtures/scan-report.json`. Les ids inventés ou fautifs sont rejetés — une exception vers rien est la façon dont de vrais findings se font supprimer.

### Tâche 5 — Trancher chaque CRITICAL non excepté dans triage-note.md

- **Fichier cible :** `practice/triage-note.md` (à créer)

Chaque finding CRITICAL non couvert par une exception doit apparaître dans `triage-note.md` avec une décision (remédier / atténuer / accepter-trajectoire). Format recommandé : tableau id, sévérité, atteignabilité, décision — comme dans `solution/triage-note.md`.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L02-04-scan-exceptions/validation/verify.py" --target "$R/labs/L02-04-scan-exceptions/practice" \
  | tee "$R/labs/L02-04-scan-exceptions/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi l'`id` d'une exception doit-il être présent de façon prouvable dans le rapport d'analyse ?
2. Que casse-t-on si `expires` autorise des dates passées ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Sauvegardez votre registre, puis expirez la première exception :**

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L02-04-scan-exceptions/practice/exceptions.json" /tmp/exceptions.bak.json
python3 - <<'PY'
import json,pathlib,subprocess
r=subprocess.check_output(["git","rev-parse","--show-toplevel"],text=True).strip()
p=pathlib.Path(r)/"labs/L02-04-scan-exceptions/practice/exceptions.json"
d=json.loads(p.read_text()); d["exceptions"][0]["expires"]="2020-01-01"
p.write_text(json.dumps(d,indent=2))
PY
```

**Étape 2 — Lancez le correcteur — la tâche 3 doit échouer :**

```bash
python3 "$R/labs/L02-04-scan-exceptions/validation/verify.py" --target "$R/labs/L02-04-scan-exceptions/practice"
```

**Attendu :** `[FAIL] Task 3` — l'exception expirée est rejetée.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez l'expiration future.** `git checkout` n'aidera pas — `practice/` vous appartient ; restaurez depuis la sauvegarde (ou rééditez la date avec `code`) :

```bash
cp /tmp/exceptions.bak.json "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/practice/exceptions.json"
```

**Étape 2 — Relancez le correcteur — confirmez 5/5 :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-04-scan-exceptions/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`. Seconde panne optionnelle : retirez un champ `justification` et observez la tâche 2 échouer.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi l'« atteignabilité » est-elle la seule base honnête d'une exception ? Pourquoi l'expiration convertit-elle un angle mort permanent en revue planifiée ? Différence entre exception (acceptation de risque) et faux positif (erreur du scanner) ?

## 13. CHALLENGE — Ingénierie autonome

Convertissez `practice/exceptions.json` en `.trivyignore` opérationnel (ids seuls) plus une déclaration VEX (champs `analysis` CycloneDX) pour les mêmes findings — les deux formes natives industrie de ce registre.

## 14. SOLUTION — Implémentation de référence

`solution/exceptions.json` et `solution/triage-note.md` montrent une décision conforme. Le raisonnement d'atteignabilité varie — le vôtre est noté sur structure et complétude, pas sur la formulation.

## 15. CLEANUP

```bash
rm -f practice-review.txt
# conservez les artefacts practice/ comme preuves d'atelier
```

## 16. Checklist de preuves

- [ ] `practice/exceptions.json` — tous les champs, aucune entrée expirée, uniquement des ids de findings réels
- [ ] `practice/triage-note.md` — chaque CRITICAL non excepté tranché
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *La tâche 4 échoue sur un CVE plausible* : l'id doit correspondre exactement au fixture — copiez-le depuis `scan-report.json`, ne le retapez pas.
- *La tâche 3 échoue sans raison* : cherchez des dates avec espaces finaux ou des formats non-ISO comme `30/06/2027`.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (2/5). VM : **NON EXÉCUTÉE** — aucun outil externe requis, artefacts pure-Python.

## Definition of Done

Le registre passe le correcteur ; chaque exception est justifiée + approuvée + non expirée + liée à un finding réel ; chaque CRITICAL restant est tranché par écrit.
