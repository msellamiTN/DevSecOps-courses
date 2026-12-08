# L05-02 — Capstone SecureBank : livraison sécurisée de bout en bout

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM propre non exécutée) · Avancé · 3–4 heures, à mesurer

## 1. Scénario métier

SecureBank prépare une release de son API de transactions. L'équipe Engineering doit démontrer que le code source, les dépendances, l'image conteneur, l'infrastructure, les secrets, le SBOM, les signatures, la provenance, les décisions VEX, la promotion et le déploiement sont gouvernés par un processus de release auditable.

Un build réussi ne suffit pas : l'artefact exact qui est déployé doit être celui qui a passé tous les contrôles requis.

> 🚀 **Projet de release — Phase 5/5 — Pipeline sécurisé et release.** Assemblez les preuves réelles de toutes les phases dans capstone-manifest.json : 13 contrôles liés à un seul digest d'artefact. Laissez le gate décider. **Entrée :** tous les artefacts produits par les Phases 0 à 4. **Sortie :** dossier de preuves de release auditable et décision go/no-go soumise à l'autorité de release. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Intégrer les Modules 01 à 04 et les contrôles de politique/preuves du Module 05 dans une décision de release fail-closed. Produire un dossier de preuves vérifiable depuis la révision source protégée jusqu'au digest de l'image déployée.

Rejeter toute preuve absente, périmée, révoquée, rejouée, incohérente ou non authentifiée.

> 📦 **Livrables attendus :**
> - practice/evidence/ — fichiers de preuves des 13 contrôles ;
> - practice/capstone-manifest.json — manifeste lié à un digest d'artefact unique ;
> - practice/validation-evidence.txt — sortie du gate.

> 🔗 **Dépendances :** tous les ateliers précédents. La révision source, le digest image, les hashes SBOM, la signature et la provenance doivent tous se rapporter au même artefact immuable.

## 3. Objectifs pédagogiques

À la fin du capstone, l'apprenant doit pouvoir :
- composer les contrôles secrets, SAST, SCA, conteneurs, IaC, SBOM, signature, provenance et déploiement ;
- distinguer identité de build, identité d'artefact, identité de promotion et identité runtime ;
- lier commit source, digest image, SBOM, signature, provenance, décision VEX et déploiement ;
- appliquer les contrôles d'admission Kubernetes et de fencing PostgreSQL à la promotion ;
- démontrer le comportement fail-closed, les exceptions contrôlées, le rollback et le nettoyage ;
- expliquer les limites et risques résiduels de la chaîne de preuves.

## 4. Architecture et frontières de confiance

~~~mermaid
flowchart LR
  SRC[Commit source protégé] --> BUILD[Build et tests unitaires]
  BUILD --> SAST[SAST et SCA]
  SAST --> IMAGE[Conteneur durci]
  IMAGE --> SBOM[SBOM et politique de risque]
  SBOM --> SIGN[Signature Cosign]
  SIGN --> PROV[Provenance SLSA]
  PROV --> VERIFY[Vérification indépendante]
  VEX[Approbation VEX authentifiée] --> VERIFY
  VERIFY --> FENCE[Promotion fenced PostgreSQL]
  FENCE --> K8S[Admission Kubernetes]
  K8S --> DEPLOY[Deployment épinglé par digest]
  DEPLOY --> DAST[DAST isolé et retest]
  DAST --> EVID[Dossier de preuves et décision release]
~~~

Frontières de confiance :

- Le code source et le contenu des pull requests sont non fiables jusqu'à leur revue et acceptation selon la politique de branche protégée.
- L'identité du workflow de build est distincte de l'identité développeur et de l'identité de déploiement.
- Les artefacts de registre, SBOM, signatures, attestations et approbations VEX sont des objets de preuve distincts ; chacun doit être lié au même digest d'artefact.
- L'état de promotion PostgreSQL et l'admission Kubernetes sont des points d'application de politique, pas de simples systèmes de reporting.
- Le DAST est limité à la cible éphémère du capstone. Les cibles de production et les systèmes tiers sont hors périmètre.

## 5. Prérequis

Avoir terminé ou révisé L01-01 à L04-04 et L05-01.

Connaissances requises : GitHub Actions, Docker, Kubernetes, Vault, SAST/SCA/DAST, CycloneDX/SPDX, Cosign, provenance SLSA, fencing PostgreSQL et politiques d'admission.

Lire la [référence avancée sur la confiance VEX et l'ingénierie de promotion de release](../../docs/vex-trust-and-release-promotion.md). Cette référence est un prérequis d'ingénierie du Module 05 : comprendre l'authentification de l'approbation, le périmètre exact vulnérabilité/PURL/digest, l'expiration, la révocation, l'anti-rejeu et le fencing de promotion avant de tenter le parcours du capstone intégrant VEX.

> ⚠️ **État de maturité VEX :** la référence VEX indique explicitement DESIGN / IMPLEMENTATION BACKLOG. L'évaluateur VEX courant est un sous-ensemble de politique au format OpenVEX ; il n'authentifie pas l'auteur de l'approbation et ne vérifie pas les signatures VEX. Ne présentez pas les métadonnées descriptives owner/reviewer comme une preuve d'identité authentifiée. Le capstone doit distinguer les contrôles réellement exécutés des contrôles VEX encore en conception.

## 6. Environnement de départ

Utilisez :

- `labs/L05-02-securebank-capstone/starter/capstone-manifest.template.json` — modèle du contrat de preuves ;
- scripts/module-05/capstone_evidence_gate.py — validateur fail-closed du dossier de preuves ;
- scripts/module-05/workflow_policy.py — validateur de politique de sécurité des workflows ;
- fixtures et politiques SAST/SCA/DAST du Module 03 ;
- assets SBOM, risque, signature, provenance, VEX, PostgreSQL et Kubernetes du Module 04 ;
- code source, images et preuves SecureBank synthétiques uniquement.

N'insérez jamais de credentials réels, clés privées, données client ou artefacts de production.

## 7. LEARN — Modèle d'assurance de release

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant G as Portails (unit/sast/sca)
    participant I as Image
    participant SC as Chaîne (sbom/sign/prov)
    participant K as K8s + admission
    participant M as capstone-manifest.json
    Dev->>G: contrôles pré-build → PASS
    G->>I: build + scan conteneur
    I->>SC: sbom + signature + provenance
    SC->>K: promotion → admission → déploiement
    K->>K: dast + nettoyage
    Dev->>M: statut de chaque contrôle + sha256 de preuve
    M-->>Dev: release défendable
```

Une chaîne de preuves de release n'est jamais plus forte que sa liaison de confiance la plus faible :

- Un digest identifie des octets ; il ne prouve pas qui les a construits.
- Une signature prouve qu'une clé/identité a signé un payload selon un modèle de confiance ; elle ne prouve pas que l'artefact est sûr.
- La provenance formule des déclarations sur la source et le builder ; elle doit être vérifiée cryptographiquement et contrainte au dépôt, workflow et commit attendus.
- Un SBOM inventorie les composants ; il ne garantit ni l'exhaustivité ni l'absence de vulnérabilités.
- VEX modifie la décision d'applicabilité d'une vulnérabilité dans un périmètre précis ; il n'efface pas les résultats du scanner et n'autorise pas une suppression générale.
- Le fencing empêche les demandes de promotion périmées/rejouées ; l'admission Kubernetes applique indépendamment la frontière de déploiement.

Le gate de release doit échouer en mode fail-closed lorsqu'une identité, un digest, une expiration, une révocation, une autorisation ou une relation de preuve obligatoire manque ou est incohérente.

### Les 13 contrôles du manifeste

| Contrôle | Preuve attendue |
|---|---|
| unit | Tests unitaires |
| sast | Analyse statique de code |
| sca | Analyse des dépendances |
| container | Contrôles de l'image conteneur |
| iac | Analyse de l'infrastructure as code |
| sbom | SBOM et décision de risque |
| signature | Vérification Cosign, identité et issuer |
| provenance | Vérification de provenance, builder et source |
| promotion | UID de demande, idempotency key et fencing token |
| deployment | Namespace, Deployment et digest image |
| admission | Preuves des décisions admission allow/deny |
| dast | Résultat DAST lié à la cible et au digest testé |
| cleanup | Preuve de suppression des ressources temporaires |

Le gate actuel contrôle ces 13 entrées, leurs statuts, les chemins de fichiers, les hashes SHA-256 et plusieurs liaisons de digest/source/signature/provenance/promotion/deployment/DAST. Il ne remplace pas les vérificateurs cryptographiques indépendants qui produisent les preuves.

## 8. BUILD — Implémentation intégrée

Ne contournez pas un gate pour rendre le pipeline vert. Si une dépendance ou un service externe est indisponible, consignez BLOCKED avec les preuves correspondantes.

### Tâche 1 — Initialiser practice/ et enregistrer l'identité de la source protégée

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles :** practice/capstone-manifest.json et practice/evidence/source.txt (à créer).

~~~bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L05-02 2>/dev/null || git switch practice/L05-02   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"
git rev-parse HEAD | tee "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence/source.txt"
~~~

Créez `practice/capstone-manifest.json` — copiez le gabarit ci-dessous (vous remplissez chaque champ `NOT_RUN`/`null`/`""` tâche par tâche) :

```json
{
  "schema_version": 1,
  "source": {
    "repository": "Data2AI-SARL/securebank",
    "revision": "<full-40-character-commit-sha>"
  },
  "artifact": {
    "name": "securebank-api",
    "digest": "sha256:<64-lowercase-hex>"
  },
  "controls": {
    "unit": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sast": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sca": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "container": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "iac": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null },
    "sbom": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>"
    },
    "signature": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "verified": false, "signer_identity": "", "issuer": ""
    },
    "provenance": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "source_revision": "<same-source-commit-sha>",
      "verified": false, "builder_identity": "",
      "source_repository": "Data2AI-SARL/securebank"
    },
    "promotion": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "promotion_request_uid": "", "idempotency_key": "", "fencing_token": 0
    },
    "deployment": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "namespace": "", "deployment_name": "", "image_digest": "sha256:<same-artifact-digest>"
    },
    "admission": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>"
    },
    "dast": {
      "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null,
      "artifact_digest": "sha256:<same-artifact-digest>",
      "target": "", "tested_artifact_digest": "sha256:<same-artifact-digest>",
      "result": "NOT_RUN"
    },
    "cleanup": { "status": "NOT_RUN", "evidence_file": null, "evidence_sha256": null }
  }
}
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
code "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json")
```

<details>
<summary>⚡ **Raccourci** — copier le gabarit prêt à l'emploi au lieu de coller</summary>

```bash
cp "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/starter/capstone-manifest.template.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/capstone-manifest.json"
```

</details>

**Explication :**
- `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
- mkdir -p crée le répertoire de preuves.
- cp copie le contrat de preuve initial ; il ne faut pas modifier le template.
- git rev-parse HEAD retourne le commit actuellement checkouté.
- tee affiche et enregistre le SHA complet.

Enregistrez les 40 caractères du SHA de commit. Le champ source.revision du manifeste doit correspondre exactement à cette valeur. Le champ source.repository doit identifier le dépôt SecureBank réel ou le dépôt synthétique utilisé dans votre scénario ; ne conservez pas une valeur fictive sans la justifier.

### Tâche 2 — Contrôles pré-build : tests unitaires, SAST et SCA

- **Fichiers cibles :** practice/evidence/unit-tests.txt, sast.txt et sca.txt.

Exécutez la suite de tests du cours depuis un checkout propre. Les répertoires practice renseignés peuvent volontairement invalider l'invariant de cycle de vie du correcteur ; utilisez donc un clone temporaire propre :

~~~bash
git clone -q ~/DevSecOps-courses /tmp/pristine-repo
cd /tmp/pristine-repo
python3 -m unittest discover -s tests 2>&1 | tail -4 \
  | tee ~/DevSecOps-courses/labs/L05-02-securebank-capstone/practice/evidence/unit-tests.txt
cd ~/DevSecOps-courses
~~~

**Explication :**
- git clone crée une copie propre séparée de votre espace de pratique.
- python3 -m unittest discover -s tests découvre et exécute les tests du dépôt.
- 2>&1 fusionne stderr et stdout.
- tail -4 conserve les dernières lignes du résultat pour la preuve de synthèse.
- tee affiche et écrit la sortie dans le dossier evidence.
- cd revient au dépôt de travail.

Exécutez ensuite les contrôles L03-01 SAST et L03-02 SCA. Le scénario du cours prévoit une fixture SAST qui déclenche la règle et un practice/app.py propre ; pour SCA, la dépendance urllib3 1.25.8 déclenche de nombreux avis, tandis que 2.8.0 constitue le cas corrigé de référence.

Consignez dans les trois fichiers : outil, version, commande, résultat avant/après et nombre de findings. Ne présentez pas une sortie de fixture comme un scan du code applicatif réel.

### Tâche 3 — Contrôles artefact : conteneur, IaC et SBOM

- **Fichiers cibles :** practice/evidence/container.txt, iac.txt et sbom-risk-decision.json.

Vérifiez l'identité runtime de l'image durcie, rescanner l'IaC corrigé en L02-03 et réexécutez le gate SBOM de L04-01. Tous les contrôles liés à l'artefact doivent se rapporter à la même image.

Exemple de vérification du conteneur :

~~~bash
docker run --rm --read-only --cap-drop ALL securebank-api:hardened-ci id 2>/dev/null || true
~~~

**Explication :**
- docker run exécute un conteneur temporaire depuis l'image.
- --rm supprime le conteneur à sa sortie.
- --read-only monte le système de fichiers racine en lecture seule.
- --cap-drop ALL retire toutes les Linux capabilities.
- id affiche l'identité effective du processus.
- 2>/dev/null masque stderr dans cet exemple de vérification exploratoire.
- || true permet de poursuivre si le conteneur ne démarre pas ; ce n'est pas une preuve PASS. Consignez séparément tout échec.

Copiez ensuite la décision SBOM validée de L04-01 :

~~~bash
cp "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"/
~~~

**Explication :** cp réutilise la preuve de décision existante. Vérifiez qu'elle concerne le digest de l'image qui sera utilisé dans le capstone ; un fichier existant ne garantit pas que son contenu est encore pertinent.

### Tâche 4 — Contrôles de confiance : signature et provenance

- **Fichiers cibles :** practice/evidence/signature-verify.txt et provenance-evidence.json.

Réutilisez uniquement les sorties réellement vérifiées. Ne fabriquez jamais une vérification qui n'a pas été exécutée :

~~~bash
cp "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/verification-evidence.txt" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence/signature-verify.txt"
cp "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json" \
  "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"/
~~~

**Explication :**
- la preuve de signature doit correspondre à l'archive et à l'identité signataire attendues ;
- la preuve de provenance doit correspondre au même digest, au dépôt source, au commit et au workflow de build ;
- les rapports doivent être issus des vérificateurs contraints de L04-02 et L04-03 ;
- les simulations VM marquées synthetic ne doivent jamais être présentées comme des attestations cryptographiquement vérifiées.

Renseignez dans le manifeste l'identité du signataire, l'issuer, l'identité du builder et la révision source à partir des preuves réelles.

### Tâche 5 — Contrôles de promotion et runtime : promotion, déploiement, admission et DAST

- **Fichiers cibles :** practice/evidence/promotion.txt, deployment.txt, admission.txt et dast-zap.json.

Consignez la demande fenced L04-04 (UID, idempotency key, token monotone), la matrice d'admission allow/deny et un scan ZAP baseline réel contre l'image en exécution.

Exemple du parcours DAST local fourni dans le guide anglais :

~~~bash
docker run -d --name capstone-target --read-only --cap-drop ALL \
  -p 8080:8080 securebank-api:hardened-ci

docker run --rm --network host \
  -v "$PWD/labs/L05-02-securebank-capstone/practice/evidence:/zap/wrk:rw" \
  ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://localhost:8080/health -J dast-zap.json 2>&1 | tail -4
~~~

**Explication :**
- le premier docker run démarre la cible temporaire en arrière-plan ;
- --name capstone-target donne un nom de nettoyage explicite ;
- --read-only et --cap-drop ALL limitent le conteneur cible ;
- -p 8080:8080 publie le service sur le port local ;
- le second docker run démarre ZAP depuis l'image fournie ;
- --network host permet au scanner d'atteindre localhost:8080 sur le runner Linux ;
- -v monte le répertoire de preuves dans /zap/wrk ;
- zap-baseline.py exécute le baseline scan sur /health ;
- -J écrit le rapport JSON dast-zap.json ;
- tail -4 limite la sortie affichée.

> ⚠️ Le DAST est limité à cette cible éphémère locale. Ne scannez jamais un endpoint public, un service client ou une cible de production. L'option --network host est spécifique à l'environnement Linux du parcours documenté ; vérifiez le support réseau avant de transposer la commande à Docker Desktop.

Le champ DAST du manifeste doit identifier la cible, le digest exact testé et le résultat. Un rapport ZAP d'une autre image ou d'un autre service ne valide pas le contrôle.

### Tâche 6 — Nettoyage, manifeste et décision de release

- **Fichiers cibles :** practice/evidence/cleanup.txt et practice/capstone-manifest.json.

Supprimez toutes les ressources du capstone, consignez le nettoyage, puis complétez le manifeste. Chaque evidence_sha256 doit être le SHA-256 du fichier de preuve correspondant. Chaque contrôle lié à l'artefact doit utiliser artifact.digest. Les champs source.repository/revision, signer_identity, builder_identity et issuer doivent être cohérents entre eux.

~~~bash
kind delete cluster --name l04-04 2>/dev/null
docker rm -f capstone-target
cd "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/evidence"
sha256sum *
cd -
~~~

**Explication :**
- kind delete cluster supprime le cluster de laboratoire s'il existe ;
- docker rm -f supprime le conteneur de test ;
- cd place le shell dans le répertoire de preuves ;
- sha256sum * calcule les hashes des fichiers présents ;
- cd - revient au répertoire précédent.

Enregistrez la preuve de nettoyage après vérification de l'absence des ressources. Ne déclarez pas le nettoyage réussi si une commande a échoué ou si un conteneur, volume, cluster ou credential de laboratoire subsiste.

### Construire le manifeste capstone

Le modèle starter comporte schema_version, source, artifact et controls. Remplacez les valeurs placeholders. Les contrôles obligatoires sont :

- unit, sast, sca, container, iac, sbom ;
- signature, provenance, promotion, deployment, admission, dast, cleanup.

Chaque contrôle doit contenir :
- status : PASS ou une exception explicitement approuvée et encore valide ;
- evidence_file : chemin relatif dans le répertoire evidence ;
- evidence_sha256 : 64 caractères hexadécimaux minuscules correspondant au fichier réel.

Les contrôles artifact-bound doivent contenir artifact_digest égal à artifact.digest. Le validateur vérifie aussi des champs spécifiques :

- signature : verified=true, signer_identity et issuer ;
- provenance : source_revision égale source.revision, verified=true, builder_identity et source_repository identique au dépôt source ;
- promotion : promotion_request_uid, idempotency_key et fencing_token entier strictement positif ;
- deployment : namespace, deployment_name et image_digest égal au digest de l'artefact ;
- DAST : target, tested_artifact_digest égal au digest et result=PASS.

Les exceptions exigent id, owner, approver, rationale et expires_at au format ISO-8601 avec fuseau horaire. Une exception expirée ou sans fuseau horaire est rejetée.

### Limites du gate et statut VEX

Le validateur capstone contrôle les 13 contrôles et les relations définies dans son implémentation. Il vérifie les hashes des fichiers, les chemins confinés au evidence-root, les statuts, les digests, les champs signature/provenance/promotion/deployment/DAST et les exceptions.

La version actuelle du gate ne possède pas un contrôle VEX indépendant parmi ces 13 entrées et ne consulte pas un registre externe d'approbation, de révocation ou d'anti-rejeu. La référence VEX reste DESIGN / IMPLEMENTATION BACKLOG. Consignez les décisions VEX disponibles dans les preuves de risque, mais marquez explicitement l'authentification/révocation VEX comme non implémentée tant que le vérificateur et le registre de confiance dédiés ne sont pas déployés. N'affirmez pas que le gate valide ces propriétés.

## 9. VALIDATE — Auto-évaluation et dossier de preuves

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi la modification d'un seul octet d'un fichier de preuve fait-elle échouer le gate, même si le contrôle a réellement réussi ?
2. Quels champs du manifeste doivent être cohérents entre provenance et déploiement pour que la chaîne soit liée au même artefact et à la même source ?

Lancez le correcteur local :

~~~bash
python3 "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L05-02-securebank-capstone/practice/validation-evidence.txt"
~~~

<badge color="success">Sortie attendue</badge>

~~~text
[PASS] Task 1 — capstone_evidence_gate.py passes on practice/capstone-manifest.json
LAB SCORE: 1/1 PASS
~~~

Le gate exige des preuves pour 13 contrôles : unit, SAST, SCA, container, IaC, SBOM, signature, provenance, promotion, deployment, admission, DAST et cleanup.

Le validateur doit rejeter :
- les contrôles manquants ou échoués ;
- les preuves absentes, altérées ou hors du evidence-root ;
- les incohérences de dépôt source ou de révision ;
- les digests différents entre SBOM, signature, provenance et déploiement ;
- une signature sans identité signataire vérifiée et issuer ;
- une provenance qui ne lie pas le builder, le dépôt et la révision attendus ;
- une promotion sans identité de requête, idempotency key et fencing token positif ;
- une exception sans propriétaire, approbateur, rationale et expiration avec fuseau horaire ;
- une exception expirée ;
- des preuves de nettoyage incomplètes selon le statut et les preuves remises.

Un résultat PASS du validateur n'est pas une autorisation de release à lui seul. L'autorité de release désignée doit examiner les preuves, les limites et les risques résiduels.

## 10. BREAK — Pannes contrôlées

Injectez chaque défaut indépendamment dans une branche ou fixture jetable :

| Défaut injecté | Résultat attendu |
|---|---|
| Fixture source vulnérable | SAST bloque |
| Fixture de dépendance vulnérable | SCA bloque |
| Tag conteneur mutable | Politique image bloque |
| Composant SBOM CRITICAL/UNKNOWN | Risk gate bloque, sauf exception valide et prise en charge |
| Signature issue d'une mauvaise identité | Vérification signature bloque |
| Dépôt/workflow/révision de provenance incohérent | Vérification provenance bloque |
| Approbation VEX expirée/révoquée/rejouée | Doit être bloquée par le futur gate VEX authentifié ; non couverte par le gate capstone actuel |
| PURL ou digest VEX incohérent | Doit être bloqué par le contrôle de périmètre VEX ; non couvert par le gate capstone actuel |
| Fencing token périmé | Promotion/receiver rejette |
| Mutation Deployment directe | Admission rejette |
| Digest image différent de l'artefact attesté | Admission rejette |
| Régression DAST | Contrôle DAST bloque la release |
| Fichier de preuve absent ou altéré | Gate capstone rejette |

Capturez le motif exact du rejet. Ne modifiez jamais un artefact signé ou un vrai dossier d'approbation pour le présenter comme authentique.

## 11. FIX — Diagnostic et remédiation

Pour chaque défaut injecté :

1. identifiez le contrôle en échec et l'objet de preuve exact ;
2. distinguez le symptôme immédiat de la cause racine située à la frontière de confiance ;
3. corrigez la source, la dépendance, l'artefact, la politique ou la configuration d'identité ;
4. reconstruisez et ré-attestez si les octets de l'artefact ont changé ;
5. régénérez toutes les preuves aval liées au nouveau digest ;
6. relancez la vérification et la promotion depuis le début ;
7. prouvez que le cas négatif échoue toujours et que le cas positif corrigé réussit.

Un nouveau digest d'artefact invalide les preuves aval liées à l'ancien digest. Ne réutilisez pas de SBOM, signature, provenance, VEX ou preuve de déploiement périmés.

## 12. EXPLAIN — Raisonnement d'ingénierie

Défendez les choix suivants :

- Pourquoi séparer les identités build, signature, promotion et runtime ?
- Pourquoi SBOM, signature, provenance, VEX et déploiement doivent-ils être liés au même digest immuable ?
- Pourquoi une décision VEX n'est-elle pas équivalente à la suppression d'un finding scanner ?
- Comment fencing PostgreSQL et admission Kubernetes fournissent-ils des contrôles indépendants ?
- Quels contrôles sont préventifs, détectifs ou probatoires ?
- Quels risques résiduels subsistent si le workflow de build lui-même est compromis ?
- Quelle stratégie de rollback appliquer si une release est promue mais que la validation runtime échoue ?

## 13. CHALLENGE — Ingénierie autonome

Concevez un second canal de release pour un autre service SecureBank. Il doit :

- utiliser une identité de workflow protégée distincte ;
- imposer une politique de promotion d'artefact différente mais explicite ;
- rejeter la réutilisation de preuves SBOM/VEX entre services ;
- prendre en charge une exception limitée dans le temps avec propriétaire et approbateur nommés ;
- préserver l'anti-rejeu et le fencing monotone ;
- produire des preuves positives, négatives et de récupération ;
- documenter les risques résiduels et le rollback.

Remettez le manifeste, la politique, les tests, les hashes de preuves et un court Architecture Decision Record. Ne copiez pas la solution de référence avant d'avoir terminé le challenge.

## 14. SOLUTION — Implémentation de référence

La référence formateur est répartie entre :

- scripts/module-05/capstone_evidence_gate.py ;
- scripts/module-05/workflow_policy.py ;
- politique de release Module 04, registre d'approbation VEX, vérification de signature et gateway de promotion ;
- migration PostgreSQL et assets du receiver d'effets ;
- politique d'admission Kubernetes et applier de Deployment ;
- workflows d'intégration Academy.

Le workflow GitHub-hosted exerce les tests positifs/négatifs du validateur et un cas CLI fail-closed. Il ne prouve pas à lui seul que l'apprenant a exécuté le capstone multi-services complet sur un poste propre.

## 15. CLEANUP — Nettoyage

Arrêtez les services locaux, supprimez les conteneurs et volumes, supprimez les credentials temporaires, révoquez les identités de test, retirez les tags d'images temporaires et vérifiez que le cluster Kind et le service PostgreSQL ont disparu.

Ne conservez que les preuves assainies et hachées. Un nettoyage incomplet bloque la fin de l'atelier.

Ne téléversez jamais .env, tokens, clés privées, valeurs Vault SecretID brutes, credentials de production ou données confidentielles.

## 16. Liste de contrôle des preuves

- [ ] Dépôt source protégé, ref et SHA complet du commit consignés.
- [ ] Preuves positives/négatives unit, SAST et SCA conservées.
- [ ] Résultats des scans conteneur et IaC conservés.
- [ ] Digest exact de l'image consigné.
- [ ] SBOM CycloneDX et SPDX générés et hachés.
- [ ] Politique de vulnérabilité/licence et périmètre/décision VEX documentés.
- [ ] Identité signataire Cosign et issuer OIDC vérifiés.
- [ ] Digest du sujet de provenance, révision source et identité workflow vérifiés.
- [ ] Reçu de promotion PostgreSQL et preuve de fencing conservés.
- [ ] Preuves admission Kubernetes allow/reject et digest Deployment conservées.
- [ ] Périmètre cible DAST, findings, correction et retest conservés.
- [ ] Tests positifs/négatifs du gate capstone réussis.
- [ ] Nettoyage et révocation vérifiés.
- [ ] Fichiers de preuves assainis et manifeste SHA-256 vérifié.
- [ ] Décision de release et risques résiduels examinés par un responsable autorisé.

## 17. Dépannage

| Symptôme | Preuve | Cause racine probable | Remédiation |
|---|---|---|---|
| Gate rejette un fichier | Chemin du manifeste et sortie SHA-256 | Preuve absente, modifiée ou hors du répertoire | Restaurer la preuve exacte ou la régénérer depuis l'exécution vérifiée |
| Digest incohérent | Digests artefact/SBOM/signature/provenance | Artefact modifié après génération des preuves | Reconstruire et régénérer toutes les preuves aval |
| Identité signature rejetée | Identité certificat et issuer | Mauvais dépôt/workflow/ref ou issuer | Corriger la politique de confiance ; ne pas utiliser de wildcard large |
| Provenance rejetée | Champs subject/source/workflow | Builder ou révision source incohérents | Reconstruire depuis la révision protégée attendue |
| Approbation VEX rejetée | ID, périmètre, expiration et révocation | Approbation périmée, rejouée, révoquée ou incohérente | Obtenir une nouvelle approbation authentifiée au périmètre exact |
| Promotion rejetée | ID requête et fencing token | Requête dupliquée, périmée ou token non monotone | Utiliser une nouvelle demande autorisée et un fence monotone |
| Admission Kubernetes rejette le Deployment | Réponse admission et digest objet | Writer non autorisé, tag mutable ou digest différent | Passer par le receiver autorisé avec le digest exact |
| DAST ne joint pas la cible | Santé applicative et logs scanner | Réseau ou cible éphémère incohérents | Vérifier le réseau isolé et la cible locale ; ne jamais scanner une cible publique |
| Nettoyage en échec | Inventaire conteneurs/volumes/cluster | Étape de cycle de vie omise | Supprimer les ressources créées par le lab et revérifier le nettoyage |

## 18. Validation sur VM réelle — GitHub-hosted et postes propres

### G2 — Runtime GitHub-hosted

Les workflows Academy exécutent des intégrations de composants sur des VMs Actions éphémères. Le workflow du gate L05-02 valide le binding artefact/source, le rejet des preuves altérées et des chemins traversants, l'expiration des exceptions et le comportement CLI fail-closed.

Le workflow d'intégration Module 04 valide le fencing PostgreSQL et l'admission/RBAC Kubernetes sur des services éphémères.

Consignez les URLs exactes des workflows et le SHA du commit. Ces résultats sont des preuves G2 de composants/intégration, pas une validation complète du poste de travail apprenant.

### G3 — Matrice de postes propres : NON EXÉCUTÉE

Exécutez le parcours apprenant complet depuis :
- un snapshot Ubuntu 24.04 propre ;
- un snapshot Windows 11 + WSL2 + Docker Desktop propre.

Consignez les IDs de snapshots, OS/build, architecture, versions Docker/Kubernetes/PostgreSQL/Python/outils, commit exact, digests source et image, tous les gates positifs/négatifs, la récupération, les hashes de preuves et le nettoyage.

Lorsqu'un composant n'est pas pris en charge sur une plateforme, consignez précisément la limitation et demandez une exception explicite et limitée ; ne revendiquez pas une validation multiplateforme complète.

Utilisez les helpers de preuve L00-01 pour l'inventaire hôte. Rejouez tous les services et contrôles du capstone depuis le début sur chaque snapshot ; ne réutilisez pas d'artefacts ou d'état entre profils sauf s'il s'agit d'entrées explicitement hachées. Tant que les deux profils propres n'ont pas réussi et que le dossier complet de preuves n'est pas conservé, gardez le capstone BUILDING.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH devsecops, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 1/1 PASS sur le commit 9320386.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans ~/evidence/L05-02/run-log.txt sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste BUILDING jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

Tous les contrôles obligatoires possèdent des résultats PASS traçables ou une exception explicitement approuvée et limitée dans le temps ; l'artefact déployé est exactement le digest qui a été scanné, signé et attesté ; les décisions VEX et de promotion sont authentifiées et résistantes au rejeu ; les cas négatifs sont rejetés ; les preuves sont assainies et hachées ; le nettoyage réussit ; les deux profils VM de postes propres passent ; et l'apprenant défend l'architecture et les risques résiduels.
