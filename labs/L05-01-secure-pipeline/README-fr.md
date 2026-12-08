# L05-01 — Baseline de sécurité du pipeline CI/CD

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM propre à exécuter) · Praticien · 90–120 minutes, à mesurer

## 1. Scénario métier

SecureBank dispose d'un pipeline GitHub Actions qui construit et teste une API de transactions. Le workflow existant possède des permissions de jeton excessives, des références d'actions mutables et une gestion dangereuse des secrets. La mission consiste à établir une baseline de sécurité vérifiable avant d'ajouter les contrôles spécifiques à l'application.

> 🚀 **Projet de release — Phase 5/5 — Pipeline sécurisé et release.** Le pipeline qui exécute les contrôles constitue lui-même une surface d'attaque : pull_request_target, write-all, actions mutables et secrets interpolés dans run. Corrigez le workflow et prouvez que le validateur rejette chaque variante affaiblie. **Entrée :** workflow starter non sécurisé. **Sorties :** secure-pipeline.yml et rapports de politique. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Examiner le workflow starter, exécuter le validateur de politique, corriger chaque violation et démontrer que le validateur rejette des variantes volontairement affaiblies.

> 📦 **Livrables attendus :**
> - practice/secure-pipeline.yml — workflow conforme ;
> - practice/validation-evidence.txt — sortie du correcteur ;
> - rapports JSON avant/après de workflow_policy.py.

> 🔗 **Dépendances :** aucune directement ; la politique enveloppe les contrôles de tous les modules. **Suite :** ce workflow constitue le contrat CI référencé par le capstone L05-02.

## 3. Objectifs pédagogiques

- Réduire les permissions du jeton GitHub Actions au minimum nécessaire.
- Expliquer les risques des tags d'actions mutables et des déclencheurs de pull request privilégiés.
- Séparer la validation des pull requests non fiables des opérations de release de confiance.
- Manipuler les secrets via des variables d'environnement étroitement limitées et des identités de courte durée.
- Produire des résultats de politique lisibles par machine.

## 4. Frontières de confiance

~~~mermaid
flowchart LR
  PR[Pull request non fiable] --> CI[Job validation en lecture seule]
  CI --> Test[Tests et contrôles sécurité]
  Main[Branche protégée] --> Release[Job release de confiance]
  Release --> OIDC[Identité OIDC courte durée]
  OIDC --> Registry[Registre artefacts]
  Registry --> Verify[Vérification digest et provenance]
~~~

Les pull requests provenant de forks sont des entrées non fiables. Elles ne doivent recevoir ni credentials de déploiement, ni permissions d'écriture, ni accès à des environnements protégés. La validation des contributions externes doit être séparée des jobs qui publient, signent ou déploient des artefacts.

## 5. Prérequis

- Bases de Git et GitHub Actions.
- Python 3.12.
- PyYAML (fourni par les dépendances de documentation/tests Academy).
- Checkout du dépôt.
- Connaissance des permissions GitHub Actions et du modèle de secrets GitHub.

Aucun secret réel, credential cloud ou déploiement n'est nécessaire.

## 6. Environnement de départ

- `labs/L05-01-secure-pipeline/starter/insecure-pipeline.yml` — workflow volontairement non sécurisé ;
- `labs/L05-01-secure-pipeline/fixtures/secure-pipeline.yml` — fixture conforme de référence ;
- `labs/L05-01-secure-pipeline/policy/workflow-security-policy.json` — politique lisible par machine ;
- scripts/module-05/workflow_policy.py — validateur ;
- `labs/L05-01-secure-pipeline/validation/verify.py` — correcteur local.

La politique impose l'absence de pull_request_target et workflow_run, des permissions explicites et minimales, l'absence de write-all, des références d'actions externes épinglées sur 40 caractères SHA, persist-credentials: false pour actions/checkout, l'absence de secrets interpolés directement dans run et des jobs OIDC contraints à un contexte de confiance.

## 7. LEARN — Contrôles de sécurité

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant PR as Pull Request
    participant W as Workflow
    participant P as workflow_policy.py
    participant S as Secrets
    PR->>W: déclencheur (pull_request)
    W->>P: permissions write-all ? secrets affichés ?
    alt non sécurisé
        P-->>PR: findings — moindre privilège violé
        PR->>W: corrige : permissions job + secrets masqués
        W->>P: re-vérifie → propre
    else sécurisé
        P-->>PR: politique PASS
    end
```

### Permissions GITHUB_TOKEN

Un job qui ne fait que checkout, compiler et tester le code ne doit pas recevoir de permissions package-write ou deployment. Déclarez explicitement les permissions :

~~~yaml
permissions:
  contents: read
~~~

Ajoutez des permissions spécifiques au niveau job uniquement lorsqu'une opération le nécessite. Évitez les permissions d'écriture globales. Le moindre privilège s'applique à chaque job, pas uniquement au workflow dans son ensemble.

### Confiance des événements

- pull_request déclenche une validation dans un contexte adapté au traitement du code contributeur comme entrée non fiable.
- pull_request_target s'exécute dans le contexte du dépôt de base et peut disposer de permissions/secrets plus élevés ; exécuter le code d'un fork dans ce contexte crée un risque d'escalade.
- workflow_run peut déclencher un workflow privilégié après un workflow précédent ; les artefacts et données consommés doivent être considérés comme non fiables jusqu'à validation.

### Actions épinglées

Une référence telle que actions/checkout@v4 est mutable. Une référence complète à 40 caractères SHA fixe la révision réellement exécutée. Le SHA doit provenir d'une révision vérifiée et approuvée. L'épinglage ne remplace ni la revue ni la mise à jour régulière des dépendances.

### Checkout et persistance des credentials

Définissez persist-credentials: false pour éviter que le credential GitHub du checkout soit conservé dans la configuration Git locale après l'action. Un job de build/test n'a généralement pas besoin de ce credential persistant.

### Secrets et OIDC

N'interpolez pas directement une expression GitHub Secrets dans le texte d'un script run. Cela peut exposer une valeur dans le contexte du shell ou des logs. Si un secret est strictement nécessaire, transmettez-le via une variable env limitée à l'étape qui l'utilise, évitez tout echo et réduisez sa durée de vie.

Pour accéder à un fournisseur cloud, privilégiez une identité OIDC de courte durée plutôt qu'une clé statique. Un job avec id-token: write ou attestations: write doit être restreint à un événement/ref de confiance. La politique recherche une garde de ref de confiance ou un workflow limité à push/workflow_dispatch.

> ⚠️ Un environnement GitHub protégé est une couche supplémentaire, pas un substitut aux permissions minimales, à la séparation des événements et aux conditions OIDC.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Copier le workflow starter dans practice/ et lancer le scan initial

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L05-01-secure-pipeline/practice/secure-pipeline.yml` (à créer depuis starter/insecure-pipeline.yml).

~~~bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L05-01 2>/dev/null || git switch practice/L05-01   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice"
~~~

Créez `practice/secure-pipeline.yml` — copiez ce code (volontairement non sécurisé — vous le corrigez tâche par tâche) :

```yaml
name: insecure-training-pipeline

on:
  pull_request_target:
  push:
    branches: [main]

permissions: write-all

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Print deployment token
        run: echo "${{ secrets.DEPLOY_TOKEN }}"
      - name: Build
        run: echo "training build"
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


```bash
code "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml")
```

<details>
<summary>⚡ **Raccourci** — copier le fichier prêt à l'emploi au lieu de coller</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/starter/insecure-pipeline.yml" \
  "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml"
```

</details>

~~~bash
python3 scripts/module-05/workflow_policy.py \
  --workflow "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json" \
  --output "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/before-policy-report.json" || true
~~~

**Explication :**
- `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
- mkdir -p crée le répertoire practice.
- cp copie le workflow non sécurisé sans modifier le starter original.
- --workflow indique le YAML à analyser.
- --policy indique la politique JSON.
- --output enregistre le rapport JSON avant correction.
- || true permet de poursuivre lorsque le validateur retourne un code non nul en présence de violations. Cela ne transforme pas FAIL en PASS.

Le starter contient volontairement pull_request_target, permissions write-all, actions/checkout@v4 et une commande qui affiche le secret de déploiement. Il s'agit d'exemples à corriger, pas de modèles à réutiliser.

Inspectez le rapport JSON. Le validateur retourne status FAIL, finding_count et une liste findings avec code, message et emplacement. Le code retour est 1 lorsqu'une violation est détectée et 2 en cas d'erreur de parsing/chargement.

### Tâche 2 — Corriger déclencheurs, permissions, actions et secrets

- **Fichier cible :** `labs/L05-01-secure-pipeline/practice/secure-pipeline.yml` (à modifier).

Appliquez ces corrections :

1. Remplacez pull_request_target par pull_request, ou séparez validation PR non fiable et release protégée.
2. Remplacez permissions: write-all par des permissions explicites, par exemple contents: read.
3. Épinglez chaque action externe uses: sur un SHA complet de 40 caractères et définissez with.persist-credentials: false pour actions/checkout.
4. Retirez les expressions GitHub Secrets directement interpolées dans les commandes run.

Exemple de baseline conforme pour un job de validation sans déploiement :

~~~yaml
name: secure-training-pipeline

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  validate:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
    steps:
      - name: Checkout
        uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          persist-credentials: false
      - name: Validate
        run: python -m unittest discover -s tests
~~~

**Explication :**
- pull_request déclenche une validation non privilégiée des contributions.
- push limité à main valide les changements intégrés à la branche principale.
- permissions.contents: read donne les droits de lecture nécessaires sans écriture.
- runs-on: ubuntu-24.04 fixe une image runner documentée.
- uses référence une révision exacte de l'action checkout.
- persist-credentials: false évite la conservation du credential Git local.
- la commande Validate exécute les tests sans exposer de secret.

Cette baseline est un exemple de validation sans publication. Si vous ajoutez signature, attestation ou déploiement, créez un job distinct avec permissions minimales et garde de confiance explicite ; ne donnez pas id-token: write à tout le workflow.

### Tâche 3 — Définir correctement la frontière OIDC

Si un job nécessite id-token: write ou attestations: write, vérifiez que son exécution est restreinte à un contexte de confiance. Le validateur reconnaît une garde qui vérifie à la fois que l'événement n'est pas pull_request et que le dépôt source de la pull request correspond au dépôt courant, ou un workflow dont les seuls événements sont push et/ou workflow_dispatch.

Vérifiez la ref, le dépôt source, les règles de protection de branche et l'environnement ciblé. N'ajoutez pas de permissions OIDC au job validate de l'exemple ci-dessus.

<details>
<summary>💡 Astuce — vérifier les frontières des jobs OIDC</summary>

Si un job déclare id-token: write ou attestations: write, workflow_policy.py exige une garde de ref de confiance ou un workflow limité à push/workflow_dispatch. Un job d'analyse d'une pull request de fork ne doit pas recevoir une identité de publication.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi pull_request_target est-il dangereux même lorsque le job ne déclare pas de secret ? Quelle autorité le contexte du dépôt de base peut-il donner au code du fork ?
2. actions/checkout est épinglé sur un SHA : pourquoi persist-credentials: false reste-t-il important ?

Lancez le correcteur depuis la racine du dépôt. Ne copiez pas la fixture conforme avant d'avoir corrigé votre propre workflow :

~~~bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/validation-evidence.txt"
~~~

<badge color="success">Sortie attendue</badge>

~~~text
[PASS] Task 1 — workflow_policy.py passes on practice/secure-pipeline.yml
LAB SCORE: 1/1 PASS
~~~

Le correcteur exécute workflow_policy.py sur le fichier practice et considère le code retour 0 comme une validation réussie. Academy Quality applique également cette politique à tous les workflows sous .github/workflows/. Une réussite locale sur un fichier ne prouve donc pas que chaque workflow du dépôt est conforme.

Produisez le rapport après correction :

~~~bash
python3 scripts/module-05/workflow_policy.py \
  --workflow "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json" \
  --output "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/after-policy-report.json"
~~~

Le rapport final doit contenir status PASS, finding_count égal à 0 et findings vide.

## 10. BREAK — Panne contrôlée

**Étape 1 — Copiez votre workflow dans un fichier jetable :**

~~~bash
cp "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" /tmp/weakened.yml
~~~

**Étape 2 — Introduisez UNE violation (une option à la fois, repartez de la copie conforme entre chaque essai) :**

~~~bash
# Option 1 — référence d'action mutable
sed -i 's#actions/checkout@[0-9a-f]\{40\}#actions/checkout@v4#' /tmp/weakened.yml

# Option 2 — permissions write-all
sed -i 's/^permissions:/permissions: write-all\n# disabled:/' /tmp/weakened.yml

# Option 3 — événement privilégié
sed -i 's/^  pull_request:/  pull_request_target:/' /tmp/weakened.yml

python3 "$(git rev-parse --show-toplevel)/scripts/module-05/workflow_policy.py \
  --workflow /tmp/weakened.yml \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json"
echo "exit=$?"
~~~

**Important :** exécutez une seule option à la fois en repartant de la copie conforme originale. Les trois modifications cumulées peuvent produire plusieurs findings.

Résultats attendus :
- action mutable : ACTION-001 ;
- permissions write-all : PERM-002 ;
- déclencheur interdit : TRIGGER-001 ;
- secret interpolé dans run : SECRET-001 ;
- permissions d'écriture globales interdites : PERM-003 ;
- OIDC non restreint : OIDC-001 ;
- checkout sans persist-credentials: false : CHECKOUT-001.

Le rapport doit afficher status FAIL, finding_count, les codes et emplacements. Le code retour est non nul lorsqu'une violation est détectée. Ne modifiez pas la politique pour faire disparaître les findings.

## 11. FIX — Diagnostic et remédiation

Utilisez la séquence :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Relancez le validateur sur votre fichier `practice/` intact** (les pannes vivaient dans `/tmp` — rien à restaurer) :

~~~bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-05/workflow_policy.py \
  --workflow "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/practice/secure-pipeline.yml" \
  --policy "$(git rev-parse --show-toplevel)/labs/L05-01-secure-pipeline/policy/workflow-security-policy.json"
~~~

**Attendu :** `status: PASS`.

**Étape 2 — Rédigez le diagnostic :** corrigez la frontière de confiance, pas uniquement la ligne signalée. Pour chaque finding, identifiez l'acteur qui contrôle l'entrée, l'événement déclencheur, les permissions GITHUB_TOKEN, les secrets/identités accessibles et la capacité de publication/déploiement. Comparez les rapports JSON avant/après.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi une action épinglée par SHA doit toujours être revue et mise à jour, pourquoi OIDC est préférable aux credentials cloud de longue durée et pourquoi un environnement protégé ne remplace pas les permissions minimales.

Distinguez l'intégrité de la référence d'action, l'autorisation du jeton, la confiance de l'événement, l'accès aux secrets et l'identité cloud. Expliquez pourquoi validation PR et release doivent être séparées et pourquoi persist-credentials: false réduit la persistance de l'autorité Git dans le workspace.

## 13. CHALLENGE — Ingénierie autonome

Étendez le validateur pour contrôler un risque supplémentaire de workflow. Ajoutez :
- une fixture positive ;
- une fixture négative ;
- un test de régression ;
- un finding avec code et emplacement stables ;
- une documentation des faux positifs et compromis.

Exemples de risques à examiner : permissions au niveau job, actions locales non fiables, commandes shell dangereuses, absence de timeout-minutes ou utilisation d'un runner non maîtrisé. Choisissez un contrôle réellement testable sans affaiblir les règles existantes.

## 14. SOLUTION — Implémentation de référence

Le validateur et la politique de référence sont dans scripts/module-05/ et `labs/L05-01-secure-pipeline/policy/.` La fixture conforme est `labs/L05-01-secure-pipeline/fixtures/secure-pipeline.yml.`

Réalisez le challenge avant de consulter la fixture de référence. Comparez sa structure et ses permissions avec votre propre workflow.

## 15. CLEANUP — Nettoyage

Aucune ressource cloud ni credential n'est créé. Supprimez les rapports temporaires et variantes de workflow de test. Conservez uniquement les preuves assainies nécessaires à la remise.

~~~bash
rm -f /tmp/weakened.yml
git status --short
git diff --check
~~~

Ne copiez aucun secret réel dans les fichiers de preuve et ne publiez aucune valeur de secret dans les logs.

## 16. Liste de contrôle des preuves

- [ ] Fixture non sécurisée rejetée avec findings explicites.
- [ ] Workflow conforme accepté.
- [ ] Références d'actions épinglées sur des SHA complets vérifiées.
- [ ] Permissions et confiance des événements examinées.
- [ ] persist-credentials: false présent pour checkout.
- [ ] Secret-in-run absent.
- [ ] Tests BREAK/FIX de régression réussis.
- [ ] Aucun secret réel dans les logs ou artefacts.
- [ ] Rapports JSON avant/après conservés et assainis.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Remédiation |
|---|---|---|---|
| Erreur de parsing YAML | Ligne/colonne du parseur | Indentation ou scalaire invalide | Corriger la structure YAML |
| Finding action mutable | Valeur uses: | Action référencée par un tag | Épingler un SHA complet de commit vérifié |
| Finding de privilège | write-all ou scopes larges | Autorité excessive du jeton | Déclarer les permissions minimales |
| Finding secret-in-run | Expression GitHub Secrets dans run | Secret exposé au contexte de commande/log | Transmettre uniquement la valeur nécessaire via env limité et ne jamais l'afficher |
| Finding checkout | persist-credentials absent ou true | Credential conservé dans Git local | Définir persist-credentials: false |
| Finding OIDC | id-token: write sans garde | Job accessible depuis un contexte non fiable | Séparer le job et contraindre la ref/événement |
| Clé on interprétée comme booléen | Clé True dans le document chargé | Règles YAML 1.1 de PyYAML | Utiliser le validateur fourni, qui traite cette représentation |

## 18. Validation sur VM réelle — GitHub-hosted et postes propres

### G2 — Runtime GitHub-hosted

Exécution de référence documentée dans le guide anglais : [Run #47828759610](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759610).

Cette exécution a validé sur Ubuntu 24.04 les fixtures workflow conforme et non sécurisé, une référence d'action mutable injectée et les tests de régression. Il s'agit d'une preuve GitHub-hosted, pas d'une validation des deux postes propres.

### G3 — Matrice de postes propres : NON EXÉCUTÉE

Sur les snapshots WS-LINUX-2404 et WS-WIN11-WSL2 :

1. Exécutez le validateur sur le starter non sécurisé : il doit être rejeté.
2. Exécutez-le sur la fixture conforme : elle doit être acceptée.
3. Injectez une violation contrôlée supplémentaire : le validateur doit échouer en mode fail-closed.
4. Capturez version Python, OS/build, commit exact, ID de snapshot, sortie JSON, codes retour, correction et preuves SHA-256.

Aucun credential de déploiement ni secret réel n'est requis. Le résultat GitHub Actions est une preuve G2 uniquement. Conservez BUILDING jusqu'à la réussite des deux profils propres et à l'archivage des preuves assainies.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH devsecops, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 1/1 PASS sur le commit 9320386.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans ~/evidence/L05-01/run-log.txt sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste BUILDING jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant remet un workflow conforme, un rapport de politique réussi, une variante non sécurisée rejetée, des tests de régression et une explication concise des frontières de confiance.
