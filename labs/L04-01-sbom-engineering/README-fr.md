# L04-01 — Génération, validation et évaluation des risques d'un SBOM

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI de la révision actuelle et validation VM à compléter) · Praticien · 120 minutes

## 1. Scénario métier

SecureBank doit disposer d'un inventaire des composants exacts de l'image conteneur livrée et d'une méthode reproductible pour évaluer les risques de vulnérabilité et de licence, sans confondre inventaire et assurance de sécurité.

> 🚀 **Projet de release — Phase 4/5 — Confiance de la chaîne d'approvisionnement.** La question essentielle de cette phase est de prouver *ce que contient* l'artefact, en liant les preuves à ses octets exacts. **Entrée du scénario :** `reports/securebank-image.tar` (produit par L02-02). L'apprenant exporte l'image vers `practice/securebank-image.tar`, calcule son SHA-256 et utilise cette archive comme entrée de toutes les exécutions Trivy. Le tag Docker reste un alias mutable, pas une identité d'artefact. Un résultat REJECT peut être le résultat fail-closed correct. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Générer des SBOM CycloneDX et SPDX pour une même image immuable, valider leur structure et leurs hashes, exécuter le gate de risque vulnérabilité/licence et examiner l'exemple de gouvernance VEX à périmètre strict.

> 📦 **Livrables attendus :**
> - `practice/securebank-image.tar` ;
> - `practice/securebank.cdx.json` ;
> - `practice/securebank.spdx.json` ;
> - `practice/sbom.sha256` ;
> - `practice/trivy-vulns.json` ;
> - `practice/sbom-risk-decision.json` ;
> - `practice/validation-evidence.txt`.

> 🔗 **Dépendance :** L02-02 (image `securebank-api:hardened-ci`). **Suite :** ces SBOM constituent les preuves d'artefact signées par L04-02, attestées par L04-03 et référencées dans le manifeste du capstone L05-02.

## 3. Objectifs pédagogiques

- Expliquer le rôle, le périmètre et les limites d'un SBOM.
- Générer CycloneDX et SPDX à partir du même artefact.
- Lier les inventaires à une identité d'image immuable et vérifier les hashes associés.
- Appliquer une politique de vulnérabilités/licences et comprendre le périmètre exact d'un VEX.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Image[Archive SecureBank exacte : SHA-256] --> Trivy[Générateur SBOM Trivy]
  Trivy --> C[CycloneDX]
  Trivy --> S[SPDX]
  C --> Hash[Sidecar SHA-256 + validateur]
  S --> Hash
  Image --> Vuln[Scan vulnérabilités Trivy]
  Vuln --> Gate[Gate de risque vulnérabilité / licence]
  Hash --> Gate
  VEX[VEX à périmètre strict + approbation séparée] --> Gate
  Gate -->|accepter / bloquer| Decision[Décision de release]
```

L'image, la base de données du scanner, les fichiers SBOM et l'approbation VEX sont des entrées de confiance distinctes. Un sidecar de hash calculé localement ne constitue pas une signature authentifiée.

## 5. Prérequis

- Docker Engine ou Docker Desktop.
- Trivy **0.76.0** (version épinglée — voir L02-01).
- Python 3.12 ou supérieur.
- Scripts, politiques et schémas du Module 04.
- Image SecureBank durcie : `securebank-api:hardened-ci`.

Si l'image n'existe pas localement, construisez d'abord la référence depuis L02-02 avec la même recette que celle utilisée par la CI :

```bash
docker build -t securebank-api:hardened-ci \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/solution/Dockerfile" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
```

**Explication :**
- `docker build` construit une image à partir d'un contexte et d'un Dockerfile.
- `-t securebank-api:hardened-ci` attribue le tag local utilisé par les tâches suivantes.
- `-f` désigne le Dockerfile de référence.
- Le dernier argument est le contexte de build : les fichiers accessibles au moteur Docker pendant la construction.

Après le build (ou si l'image existe déjà), exportez-la depuis la racine du dépôt :

```bash
mkdir -p labs/L04-01-sbom-engineering/practice
docker save --output labs/L04-01-sbom-engineering/practice/securebank-image.tar securebank-api:hardened-ci
sha256sum labs/L04-01-sbom-engineering/practice/securebank-image.tar
```

Trivy consommera cette archive via `trivy image --input ...`. Le hash identifie les octets de l'entrée ; il ne constitue ni une signature, ni une provenance attestée, ni une preuve d'exhaustivité du SBOM.

Utilisez uniquement des images et métadonnées synthétiques pour cet atelier.

## 6. Environnement de départ

Fichiers de référence :

- `scripts/module-04/sbom_validate.py` — contrôles structurels simples et vérification des hashes ;
- `scripts/module-04/sbom_risk_gate.py` — évaluation de politique vulnérabilité/licence ;
- `policy/sbom-risk-policy.example.json` — politique de risque d'exemple ;
- `policy/openvex-governance.example.json` — exemple de gouvernance OpenVEX ;
- `schemas/openvex-governance.schema.json` — schéma de l'enveloppe de gouvernance prise en charge.

Le validateur SBOM est un contrôle de cohérence léger : champs minimaux, entrées du sidecar et présence de l'archive ainsi que des deux SBOM. Il ne remplace pas les validateurs officiels CycloneDX/SPDX, ne prouve pas que Trivy a consommé l'archive, ne prouve pas l'exhaustivité et n'authentifie pas les fichiers. Cette liaison est procédurale, pas une provenance cryptographique.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant Img as Image/artefact
    participant Sy as Trivy
    participant B as CycloneDX/SPDX SBOM
    participant R as Décision de risque
    Img->>Sy: inventaire des paquets
    Sy-->>B: composants + versions + licences
    B->>R: acceptation/marquage par composant
    R-->>Dev: preuve de visibilité supply-chain
```

Un SBOM est un inventaire, pas un verdict de vulnérabilité, une signature ou une garantie d'exhaustivité. CycloneDX et SPDX peuvent représenter les relations entre composants et les métadonnées de manière différente. Les résultats du scanner dépendent de sa version, de la fraîcheur de la base de vulnérabilités et de la visibilité de l'image.

**Les contrôles répondent à des questions différentes :**

- **Inventaire :** quels composants le générateur a-t-il identifiés ?
- **Intégrité :** les fichiers analysés sont-ils identiques aux fichiers dont les hashes ont été calculés ?
- **Authenticité :** qui a produit ou approuvé ces fichiers, et quelle preuve cryptographique lie cette identité au contenu ?
- **Risque :** quels résultats dépassent les seuils de la politique ?
- **Exploitabilité :** le code concerné est-il présent et atteignable dans le contexte de l'application ?

Un hash SHA-256 prouve une cohérence avec une valeur de référence, mais ne prouve pas à lui seul qui a produit cette valeur. La signature et la provenance sont traitées dans les ateliers suivants.

> 📝 **Variante du support (labs 04.1–04.2) :** le support utilise **Syft** pour générer un SBOM (`syft $IMG -o cyclonedx-json > sbom.cdx.json`) et **Grype** pour analyser le SBOM (`grype sbom:sbom.cdx.json`). L'intérêt est de pouvoir rescanner un SBOM lorsqu'une nouvelle CVE est publiée, sans reconstruire l'image. Cet atelier utilise Trivy pour les deux opérations ; le couple Syft + Grype est une chaîne d'outils équivalente. Quel que soit l'outil choisi, la liaison de l'artefact (`sbom.sha256`) reste le contrôle central.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Initialiser `practice/` et générer les SBOM CycloneDX et SPDX

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles à créer :**
  - `labs/L04-01-sbom-engineering/practice/securebank-image.tar` ;
  - `labs/L04-01-sbom-engineering/practice/securebank.cdx.json` ;
  - `labs/L04-01-sbom-engineering/practice/securebank.spdx.json` ;
  - `labs/L04-01-sbom-engineering/practice/sbom.sha256`.

1. **Créer une branche et le répertoire de preuves.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L04-01 2>/dev/null || git switch practice/L04-01   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice"
   ```

   <details>
<summary>Portainer — avertissement de sécurité (optionnel)</summary>

Portainer administre le moteur Docker. Le montage `/var/run/docker.sock:ro` ne rend **pas** l'API Docker read-only : un client ayant accès au socket peut toujours demander au démon d'effectuer des opérations privilégiées. Utilisez Portainer uniquement sur une VM de laboratoire isolée et jetable ; ne publiez pas ses ports sur un réseau non fiable et ne réutilisez pas ce conteneur sur un hôte de production. Docker CLI suffit pour ce lab.

</details>


   **Explication :** la branche isole vos changements ; `mkdir -p` crée le répertoire de pratique sans échouer s'il existe déjà.

2. **Inspecter l'identité de l'image.**

   ```bash
   docker image inspect securebank-api:hardened-ci --format '{{.Id}}'
   ```

   **Explication :**
   - `docker image inspect` interroge les métadonnées de l'image locale.
   - Le tag est un nom pratique et peut être déplacé ; `{{.Id}}` affiche l'identifiant immuable de l'image locale.
   - Enregistrez cet identifiant avec les preuves. Pour une chaîne de release distribuée, conservez également le digest de registre lorsqu'il est disponible.

3. **Générer le SBOM CycloneDX.**

   ```bash
   trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
   ```

   **Explication :**
   - `trivy image --input` analyse l'archive Docker exportée.
   - `--format cyclonedx` sélectionne le format CycloneDX.
   - `--output` écrit le document dans le fichier cible.
   - `--input` désigne l'archive exacte analysée.

4. **Générer le SBOM SPDX.**

   ```bash
   trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format spdx-json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json"
   ```

   **Explication :** la même image est analysée, mais le format de sortie est `spdx-json`. Les deux documents doivent décrire le même artefact, même si leur structure et leur vocabulaire diffèrent.

5. **Créer le sidecar SHA-256.**

   ```bash
   (cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank-image.tar securebank.cdx.json securebank.spdx.json > sbom.sha256)
   ```

   **Explication :**
   - Les parenthèses ouvrent un sous-shell : le changement de répertoire ne modifie pas votre répertoire courant après la commande.
   - `cd` place le sous-shell dans le répertoire contenant les deux SBOM.
   - `sha256sum` calcule un hash SHA-256 pour l'archive et les deux SBOM.
   - `>` écrit trois entrées (archive + deux SBOM) dans `sbom.sha256`.

   Le sidecar lie l'archive d'entrée et les deux documents à leurs octets au moment du calcul. Le validateur exige que ces trois fichiers soient présents dans le manifeste et vérifie leurs hashes. Cela ne prouve pas cryptographiquement que Trivy a consommé l'archive ni qui a généré les SBOM.

### Tâche 2 — Valider la structure des SBOM et évaluer les risques vulnérabilité/licence

- **Fichier cible :** `labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json` (à créer).

1. **Valider les deux inventaires et leurs hashes.**

   ```bash
   python3 scripts/module-04/sbom_validate.py \
     --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
     --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
     --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
     --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"
   ```

   **Explication :**
   - `--cyclonedx` désigne le document CycloneDX à vérifier.
   - `--spdx` désigne le document SPDX.
   - `--hashes` désigne le manifeste SHA-256.
   - Le validateur contrôle les champs structurels attendus, la présence de composants/paquets et la concordance des hashes. Il vérifie également que les chemins du manifeste restent dans le répertoire des rapports.

   Sortie de réussite : une ligne `PASS` donnant les nombres de composants/paquets et d'entrées SHA-256 vérifiées, suivie d'une note rappelant les limites du contrôle.

2. **Générer le rapport de vulnérabilités Trivy.**

   ```bash
   trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --scanners vuln --format json --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json"
   ```

   **Explication :**
   - `--scanners vuln` limite cette exécution au scanner de vulnérabilités.
   - `--format json` demande un rapport JSON exploitable par le gate.
   - `--output` écrit le résultat dans `trivy-vulns.json`.
   - L'image cible est la même image durcie que celle inventoriée par les deux SBOM.

3. **Évaluer la politique de risque.**

   ```bash
   if python3 scripts/module-04/sbom_risk_gate.py \
     --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
     --vulnerabilities "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/trivy-vulns.json" \
     --policy policy/sbom-risk-policy.example.json \
     --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom-risk-decision.json"; then
     gate_rc=0
   else
     gate_rc=$?
   fi
   if [ "$gate_rc" -gt 1 ]; then
     echo "Risk gate execution/configuration error (exit $gate_rc)" >&2
     exit "$gate_rc"
   fi
   echo "Evaluation complete: exit 0 = PASS, exit 1 = REJECT."
   ```

   **Explication :**
   - `--cyclonedx` fournit l'inventaire de composants dont les métadonnées de licence sont examinées.
   - `--vulnerabilities` fournit le rapport produit par Trivy.
   - `--policy` charge les seuils et licences refusées définis par l'organisation.
   - `--output` enregistre la décision structurée.
   - `|| true` permet de poursuivre l'atelier lorsque le gate retourne un code non nul à la suite d'une décision REJECT. Cela ne transforme pas REJECT en PASS : la décision dans le JSON reste la preuve faisant autorité.

   La politique d'exemple bloque les sévérités HIGH et CRITICAL, refuse certaines licences configurées et traite les licences inconnues selon `unknown_license_action`. Le gate exige au moins une entrée Trivy `Results` ; une liste vide est rejetée car elle ne prouve pas qu'un scan exploitable a eu lieu. Il rejette également UNKNOWN ; une sévérité absente ou non reconnue provoque une erreur fail-closed. Les licences sont comparées par chaîne exacte, sans analyseur complet d'expressions SPDX. Codes de sortie : `0` PASS, `1` REJECT (évaluation terminée), `2` erreur d'entrée/exécution. Ne masquez jamais le code `2`.

<details>
<summary>💡 Astuce — le gate peut retourner REJECT sur une image fraîchement construite</summary>

Une image Debian de base peut légitimement contenir des CVE HIGH ainsi que des composants portant des licences GPL-3.0. Le résultat **REJECT** peut donc être le comportement fail-closed correct, et non un défaut du SBOM. Le correcteur valide la structure de la décision puis relance le gate avec le SBOM, le rapport Trivy et la politique du dépôt. Il compare décision, findings et nombre de composants ; il n'exige pas artificiellement PASS.

</details>

### Gouvernance VEX — comprendre le périmètre de l'exemple

Le dépôt fournit `policy/openvex-governance.example.json` et `schemas/openvex-governance.schema.json`. Ils illustrent une enveloppe de gouvernance associant :
- un digest d'artefact ;
- un document OpenVEX avec contexte, identifiant, auteur, horodatage, version et déclarations ;
- un identifiant de vulnérabilité ;
- un PURL de produit ;
- un statut `not_affected` et une justification autorisée ;
- un propriétaire et un réviseur indépendant ;
- un ticket, une rationale, un contrôle compensatoire et une date d'expiration.

Le périmètre doit être exact : identifiant de vulnérabilité + PURL + digest d'artefact. Les wildcards sont interdits et le propriétaire ne peut pas être son propre réviseur.

**Limite importante :** l'exemple d'enveloppe non signée est pédagogique et n'est pas accepté par le CLI de production du gate. Le chemin de décision VEX authentifié exige ensemble le document VEX, le payload d'approbation, le bundle de signature Cosign, la politique de confiance et le digest de l'artefact. Le vérificateur doit valider la preuve cryptographique ; une propriété JSON auto-déclarée `verified=true` ne suffit pas. Même ce chemin ne remplace pas le registre externe chargé de l'état du ticket, de la révocation des rôles et de la protection contre le rejeu.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi les documents CycloneDX et SPDX doivent-ils être générés à partir de la *même archive d'entrée hashée*, plutôt que de relancer Trivy sur un tag Docker mutable ?
2. Le gate de risque retourne `REJECT` sur une image fraîchement construite : quels paramètres de politique, en dehors des CVE, peuvent provoquer ce résultat ?

Lancez le correcteur local depuis la racine du dépôt :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/validation-evidence.txt"
```

**Explication :**
- `verify.py` vérifie les deux SBOM, l'archive et le sidecar, puis exécute le validateur.
- Il relance le gate à partir du rapport Trivy, du SBOM et de la politique et compare la décision, les findings et le nombre de composants.
- `--target practice` sélectionne les livrables de l'apprenant.
- `tee` affiche et enregistre la sortie.

<badge color="success">Sortie attendue</badge>

```text
[PASS] Task 1 — CycloneDX, SPDX, input archive and SHA-256 sidecar validate
[PASS] Task 2 — stored risk decision matches a fresh policy evaluation
LAB SCORE: 2/2 PASS
```

Consignez l'identifiant/digest de l'image, la version Trivy et l'horodatage de sa base, l'identité des documents SBOM, les nombres de composants/paquets, les hashes et le résultat du validateur.

Les sévérités HIGH/CRITICAL et UNKNOWN/missing entraînent un rejet ou un échec fermé ; les licences configurées comme interdites entraînent un rejet ; les métadonnées de licence inconnues suivent l'action explicite de la politique d'exemple.

## 10. BREAK — Panne contrôlée

### Panne A — Sidecar de hash obsolète

**Étape 1 — Altérez une copie du rapport CycloneDX** (sans régénérer `sbom.sha256`) :

```bash
CDX="$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
cp "$CDX" "$CDX.backup"
trap 'mv "$CDX.backup" "$CDX"' EXIT
python3 - "$CDX" <<'PYEOF'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
doc = json.loads(path.read_text(encoding="utf-8"))
doc["components"][0]["name"] = "tampered-name"
path.write_text(json.dumps(doc), encoding="utf-8")
PYEOF
```

**Étape 2 — Relancez le validateur — la liaison hash doit casser :**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py" --cyclonedx "$CDX" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"; rc=$?; mv "$CDX.backup" "$CDX"; trap - EXIT; echo "exit=$rc"
```

**Explication :**
- `cp` crée une copie temporaire du SBOM CycloneDX.
- Le bloc Python charge le JSON, modifie le nom du premier composant et réécrit le document temporaire.
- Le validateur compare ensuite le contenu modifié avec le hash original conservé dans le sidecar.
- `echo "exit=$?"` affiche le code de sortie du validateur.

**Résultat attendu :** `FAIL` — le hash mismatch prouve que le sidecar est lié aux octets exacts du fichier. Le fichier de référence dans `practice/` ne doit pas être modifié par cet exercice.

### Panne B — Rejet de politique

Injectez un finding synthétique HIGH ou une licence refusée dans une copie de `trivy-vulns.json`, puis relancez `sbom_risk_gate.py`. Le gate doit toujours retourner **REJECT**.

Ne modifiez jamais le rapport réel du scanner pour ensuite présenter ce rapport modifié comme une sortie authentique de Trivy. Identifiez explicitement les données synthétiques et conservez l'original.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Régénérez le SBOM à partir de l'image exacte :**

```bash
trivy image --input "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" --format cyclonedx --output "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json"
```

**Étape 2 — Recalculez le sidecar de hash sur les deux SBOM :**

```bash
(cd "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice" && sha256sum securebank-image.tar securebank.cdx.json securebank.spdx.json > sbom.sha256)
```

**Étape 3 — Relancez le validateur :**

```bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/sbom_validate.py" --cyclonedx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.cdx.json" \
  --spdx "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank.spdx.json" \
  --artifact "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/securebank-image.tar" \
  --hashes "$(git rev-parse --show-toplevel)/labs/L04-01-sbom-engineering/practice/sbom.sha256"
```

**Résultat attendu :** `PASS` avec les nombres de composants/paquets et les deux entrées SHA-256 vérifiées.

Pour les findings de vulnérabilité, mettez à jour puis reconstruisez l'artefact, ou documentez une exception approuvée par la politique. Ne modifiez jamais la sortie du scanner pour faire croire qu'une vulnérabilité a été corrigée.

Une exception VEX ne supprime pas la vulnérabilité du rapport du scanner et ne constitue pas un correctif logiciel. Elle représente une décision de disposition à périmètre précis, justifiée, approuvée et limitée dans le temps.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez les différences entre :

- cohérence de hash et authenticité ;
- inventaire et exhaustivité ;
- détection d'une vulnérabilité et exploitabilité ;
- avertissement de politique et rejet de politique.

Expliquez également pourquoi la liste de licences de la politique d'exemple ne constitue pas un avis juridique. Les identifiants et expressions de licence doivent être interprétés dans le contexte des obligations applicables et examinés par les fonctions juridiques/conformité compétentes.

## 13. CHALLENGE — Ingénierie autonome

Comparez les inventaires CycloneDX et SPDX. Produisez une fiche d'artefact comprenant :
- le digest immuable ;
- les versions des outils et de la base de vulnérabilités ;
- les formats générés ;
- les nombres de composants/paquets ;
- les hashes ;
- la décision de risque ;
- les omissions et limites connues.

Étendez les tests positifs/négatifs de la politique sans affaiblir le comportement fail-closed. Ajoutez au moins un cas de licence refusée, un cas de sévérité bloquante et un cas qui ne doit pas être rejeté par ces règles.

## 14. SOLUTION — Implémentation de référence

Le validateur et le gate de risque dans `scripts/module-04/` constituent la référence. La politique d'exemple et l'enveloppe VEX sont des artefacts pédagogiques synthétiques.

Le code VEX prend en charge un sous-ensemble contraint de la structure OpenVEX ; il ne constitue ni un validateur complet du schéma officiel, ni une vérification cryptographique de l'approbation. Le chemin authentifié du CLI utilise une vérification de signature séparée et des éléments de confiance explicitement fournis.

## 15. CLEANUP — Nettoyage

Supprimez les tags d'images temporaires et les rapports temporaires après avoir conservé les preuves assainies. Ne versionnez jamais des métadonnées SBOM sensibles ou des identifiants/secrets.

Exemples de contrôle :

```bash
docker image ls
git status --short
git diff --check
```

Vérifiez que les seuls artefacts conservés sont ceux requis pour la remise et qu'aucune donnée sensible n'a été ajoutée au dépôt.

## 16. Liste de contrôle des preuves

- [ ] Commit exact, digest d'image, OS/build et versions des outils/de la base consignés.
- [ ] CycloneDX et SPDX générés à partir du même artefact.
- [ ] Contrôles de structure/inventaire et de SHA-256 réussis.
- [ ] Cas positifs/négatifs de politique vulnérabilité/licence capturés.
- [ ] Périmètre VEX exact (vulnérabilité/PURL/digest) et expiration de l'approbation testés.
- [ ] Preuves assainies, hachées et nettoyage vérifié.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| Image introuvable | Sortie de `docker image inspect` | Tag incorrect ou image non chargée | Construire/charger l'image attendue et enregistrer son ID immuable |
| SBOM vide | Journal Trivy et nombre de composants | Cible non prise en charge ou mauvaise image | Vérifier l'image et le support du scanner |
| Validation du hash en échec | Manifeste SHA-256 et hash du fichier | Fichier modifié après génération du manifeste | Régénérer depuis l'artefact et recalculer les hashes |
| VEX ne supprime pas le finding | Détails de la décision du gate | PURL/digest/ID incohérent ou approbation expirée | Corriger le périmètre exact ; ne jamais élargir avec des wildcards |
| Gate rejette UNKNOWN | Rapport JSON de vulnérabilités | Sévérité inconnue ou manquante traitée fail-closed | Examiner les métadonnées ; ne pas abaisser automatiquement la sévérité |

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur des snapshots propres Ubuntu 24.04 et Windows 11 + WSL2 + Docker Desktop pour la révision actuelle du validateur/correcteur.**

Exécutez sur les deux snapshots :
- build/chargement de l'image ;
- génération des deux SBOM ;
- contrôles structurels et de hashes ;
- tests positifs et négatifs vulnérabilité/licence ;
- cas VEX de périmètre et d'expiration ;
- nettoyage.

Capturez OS/build, versions Docker/Trivy/base de vulnérabilités, digest d'image et preuves SHA-256. Les preuves CI sont distinctes des preuves de VM.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : exécution historique PASS — correcteur 2/2 sur le commit `9320386`.** Cette preuve précède les renforcements du validateur et du correcteur de cette révision ; elle ne valide pas l'implémentation actuelle. Une nouvelle exécution complète est requise. La VM était persistante, pas un snapshot propre restauré.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

Les deux inventaires décrivent la même image immuable, les contrôles d'intégrité et de politique se comportent correctement, le périmètre VEX est exact, l'apprenant explique les limites et le nettoyage est vérifié.
