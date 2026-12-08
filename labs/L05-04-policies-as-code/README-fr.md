# L05-04 — Politiques as Code avec OPA/Conftest

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (correcteur vérifié localement ; VM non exécutée) · **Niveau :** Praticien · **Durée :** 2,5 heures

## 1. Scénario métier

Les règles de déploiement de SecureBank (« pas de tags mutables, pas de conteneurs privilégiés, non-root uniquement ») vivent aujourd'hui dans la tête des relecteurs. La politique as code les déplace dans du Rego versionné et testable — le même fichier qui s'exécute en CI, bloque un manifeste défectueux en revue et produit le rapport de violations que lisent les auditeurs.

> 🚀 **Projet de release — Phase 5/5 — Pipeline sécurisé & release.** L05-01 a durci le workflow ; ses *règles* deviennent maintenant du code exécutable. **Entrée :** Deployments sûr + non sûr dans `fixtures/`. **Livrables :** `policy/securebank.rego` + preuves violation/passage — la contrepartie déclarative du contrôle d'admission CEL de L04-04. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Écrire des règles deny Rego (non-root, image épinglée par digest, non privilégiée), prouver que conftest signale le manifeste non sûr, et prouver que le manifeste sûr passe la même politique.

> 📦 **Livrables attendus :** `practice/policy/securebank.rego` (3 règles deny), `practice/conftest-report.json` (violations sur le non sûr), `practice/conftest-pass.txt` (propre sur le sûr).

> **Dépend de :** les concepts d'admission de L04-04 (CEL VAP). Alimente : le rapport de violations est une preuve que le manifeste de L05-02 peut lier.

## 3. Objectifs pédagogiques

- Exprimer des invariants de déploiement en règles Rego `deny`.
- Exécuter `conftest test` et interpréter des violations structurées.
- Prouver une politique dans les deux sens : elle doit échouer sur la mauvaise entrée ET passer la bonne.
- Positionner PaC vs admission : mêmes règles, point d'application différent (au CI vs à l'API).

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Man[Deployment YAML] --> CT[conftest test<br/>-p policy/]
  Rego[policy/securebank.rego<br/>règles deny] --> CT
  CT -->|violations| Rep[conftest-report.json<br/>porte CI : échec]
  CT -->|propre| Pass[conftest-pass.txt<br/>procéder à l'apply]
  Pass --> K8s[Admission L04-04 :<br/>mêmes règles à l'API]
```

La politique as code décale l'application des règles vers l'amont — le manifeste est rejeté *avant* d'atteindre le cluster, avec un rapport lisible par machine au lieu d'un refus à l'exécution.

## 5. Prérequis

Binaire `conftest` (ou `opa`) — installez via `go install github.com/open-policy-agent/conftest@latest`, le binaire de release, ou `brew install conftest`. Python 3.12+ pour le correcteur.

## 6. Environnement de départ

- `fixtures/insecure-deployment.yaml` : tag `latest`, `privileged: true`, `runAsNonRoot: false` — les trois violations.
- `fixtures/secure-deployment.yaml` : épinglé par digest, non-root, rootfs en lecture seule, limites de ressources — propre.
- `starter/policy/securebank.rego` : la règle runAsNonRoot faite ; deux TODOs.
- `solution/policy/securebank.rego` : les trois règles.

## 7. LEARN — Contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant M as Manifeste K8s
    participant O as OPA/conftest
    participant R as securebank.rego
    Dev->>R: règles deny (runAsNonRoot, digest, caps)
    M->>O: conftest test -p policy
    O->>R: évalue l'entrée vs règles deny
    alt violation
        R-->>O: messages deny
        O-->>Dev: FAIL avec message
    else conforme
        R-->>O: aucun deny
        O-->>Dev: PASS — déployable
    end
```

`deny contains msg if { ... }` en Rego se déclenche une fois par violation — les règles sont additives, trois règles produisent trois findings. `some c in input.spec.template.spec.containers` itère les conteneurs ; `sprintf` construit le message d'audit. Les mêmes invariants que L04-04 applique en `ValidatingAdmissionPolicy` CEL vivent ici en Rego — la politique déclarative est le langage commun ; le moteur diffère selon le point d'application.

> **Variante deck (atelier 05.2) :** « Politiques as code » (2,5 h) — même chaîne d'outils OPA/Conftest sur le pipeline de release.

## 8. BUILD — Tâches pas à pas

### Tâche 1 — Préparer la politique

- **Fichier cible :** `practice/policy/securebank.rego`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L05-04 2>/dev/null || git switch practice/L05-04   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L05-04-policies-as-code/practice/policy"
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


Créez `practice/policy/securebank.rego` — copiez ce code :

```rego
package main

# Deny containers that do not run as non-root.
deny contains msg if {
	some c in input.spec.template.spec.containers
	not c.securityContext.runAsNonRoot
	msg := sprintf("container %q must set securityContext.runAsNonRoot=true", [c.name])
}

# TODO: add a rule denying images not pinned by digest
# TODO: add a rule denying containers with elevated securityContext capabilities
```

```bash
code "$R/labs/L05-04-policies-as-code/practice/policy/securebank.rego"   # VS Code : collez → Ctrl+S (ou : nano "$R/labs/L05-04-policies-as-code/practice/policy/securebank.rego")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$R/labs/L05-04-policies-as-code/starter/policy/securebank.rego" "$R/labs/L05-04-policies-as-code/practice/policy/securebank.rego"
```

</details>

### Tâche 2 — Ajouter les règles deny digest-pin et privileged

- **Fichier cible :** `practice/policy/securebank.rego`

Complétez les deux TODOs — collez les deux règles après la règle `runAsNonRoot` existante :

```rego
deny contains msg if {
	some c in input.spec.template.spec.containers
	not contains(c.image, "@sha256:")
	msg := sprintf("container %q image %q must be pinned by digest (@sha256:)", [c.name, c.image])
}

deny contains msg if {
	some c in input.spec.template.spec.containers
	c.securityContext.privileged
	msg := sprintf("container %q must not set securityContext.privileged=true", [c.name])
}
```

La seconde règle capture `privileged: true` dans la fixture non sécurisée — trois violations au total à la tâche 3.

<details>
<summary>Note de version Rego</summary>

`deny contains msg if` est la syntaxe Rego v1 (conftest ≥0.49, défaut). Sur un conftest plus ancien utilisez `deny[msg] { ... }`. Vérifiez `conftest --version` si les règles ne se déclenchent pas silencieusement.

</details>

### Tâche 3 — Prouver que la politique signale le manifeste non sûr

- **Fichier cible :** `practice/conftest-report.json`

```bash
R="$(git rev-parse --show-toplevel)"
conftest test "$R/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" \
  -p "$R/labs/L05-04-policies-as-code/practice/policy" --output json \
  | tee "$R/labs/L05-04-policies-as-code/practice/conftest-report.json"
```

Attendu : les trois violations dans `failures`.

### Tâche 4 — Prouver que le manifeste sûr passe

- **Fichier cible :** `practice/conftest-pass.txt`

```bash
R="$(git rev-parse --show-toplevel)"
conftest test "$R/labs/L05-04-policies-as-code/fixtures/secure-deployment.yaml" \
  -p "$R/labs/L05-04-policies-as-code/practice/policy" \
  | tee "$R/labs/L05-04-policies-as-code/practice/conftest-pass.txt"
```

Une politique qui échoue sur tout n'apprend rien — le cas passant prouve que vos règles sont *sélectives*.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L05-04-policies-as-code/validation/verify.py" --target "$R/labs/L05-04-policies-as-code/practice" \
  | tee "$R/labs/L05-04-policies-as-code/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS`.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi l'atelier exige-t-il *à la fois* une capture d'échec et une de passage ?
2. Qu'ajoute le PaC en CI par-dessus les VAP d'admission de L04-04 ?

## 10. BREAK — Échec contrôlé

**Étape 1 — Sauvegardez votre politique, puis affaiblissez la règle digest** pour laisser passer `latest` :

```bash
R="$(git rev-parse --show-toplevel)"
cp "$R/labs/L05-04-policies-as-code/practice/policy/securebank.rego" /tmp/securebank.rego.bak
sed -i 's/@sha256:/:1.0.0/' "$R/labs/L05-04-policies-as-code/practice/policy/securebank.rego"
```

**Étape 2 — Retestez la fixture non sécurisée :**

```bash
conftest test "$R/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" -p "$R/labs/L05-04-policies-as-code/practice/policy"
```

**Attendu :** l'image reste `securebank-api:latest` mais la règle digest ne se déclenche plus → 2 violations.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez `@sha256:` depuis la sauvegarde :**

```bash
cp /tmp/securebank.rego.bak "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy/securebank.rego"
```

**Étape 2 — Relancez les deux captures conftest :**

```bash
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/insecure-deployment.yaml" -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"   # 3 violations de retour
conftest test "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/fixtures/secure-deployment.yaml" -p "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/practice/policy"     # toujours propre
```

**Étape 3 — Confirmez le correcteur :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-04-policies-as-code/validation/verify.py" --target practice
```

**Attendu :** `LAB SCORE: 5/5 PASS`. La leçon : un changement de politique élargit silencieusement ce qui est admissible — traitez le diff rego comme une revue de sécurité.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi exprimer ces règles en Rego *et* en CEL plutôt que d'en choisir un ? Que ne voit pas conftest que le contrôle d'admission voit (indice : état du cluster en direct, identité, jetons de fencing) ?

## 13. CHALLENGE — Ingénierie autonome

Étendez la politique : exigez `resources.limits` sur chaque conteneur et un label `data2ai.io/component` — puis branchez `conftest test` dans le workflow de L05-01 pour que la porte tourne en CI.

## 14. SOLUTION — Implémentation de référence

`solution/policy/securebank.rego` montre les trois règles ; les messages de violation y figurent sont ceux que le rapport capture. La *formulation* des règles vous appartient — la propriété notée est la couverture.

## 15. CLEANUP

```bash
# rien ne tourne — conftest est un évaluateur one-shot
```

## 16. Checklist de preuves

- [ ] `practice/policy/securebank.rego` — 3 règles deny
- [ ] `practice/conftest-report.json` — >=1 failures sur le fixture non sûr
- [ ] `practice/conftest-pass.txt` — le fixture sûr passe
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *Les règles ne se déclenchent pas* : Rego v1 exige `if` + `contains` — sur un vieux conftest il faut la syntaxe v0 `deny[msg]` ; vérifiez d'abord la version.
- *Erreurs de parse YAML* : conftest déduit le format de l'extension — gardez `.yaml`.

## 18. Validation sur VM

**Exécution enregistrée — 2026-12-08 (rédaction) :** correcteur vérifié localement — `practice/` vide échoue (0/5), `solution/` passe 5/5, `starter/` échoue (1/5). VM : **NON EXÉCUTÉE** — requiert le binaire conftest.

## Definition of Done

Trois règles deny ; manifeste non sûr signalé, sûr passant ; correcteur 5/5.
