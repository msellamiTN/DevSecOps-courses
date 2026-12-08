# L00-02 — Modélisation des menaces du cycle de livraison SecureBank

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM incomplète) · **Niveau :** Fondations · **Durée :** 60–90 minutes (à mesurer)

## 1. Scénario métier

SecureBank livre une API de transactions à travers le contrôle de code source, une chaîne CI, un registre d'artefacts et Kubernetes. Avant d'implémenter les contrôles de sécurité, l'équipe doit identifier ce qu'elle protège, les endroits où le niveau de confiance change et les chemins par lesquels un attaquant pourrait franchir ces frontières.

> 🚀 **Projet de release — Phase 0/5 — Fondations.** Avant de construire les défenses, l'équipe doit s'accorder sur ce qu'elle protège et contre qui. Il faut donc modéliser le pipeline de livraison SecureBank lui-même. **Entrée :** le scénario de release. **Livrable :** `threat-model.json`, contrôlé par un validateur, qui justifie les contrôles des phases 1 à 5. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Créer un modèle de menaces structuré selon STRIDE, relier chaque menace aux actifs et aux frontières de confiance, calculer les risques de manière cohérente, désigner les responsables des contrôles et expliquer le risque résiduel.

> 📦 **Livrables attendus :** `practice/threat-model.json` (modèle STRIDE validé), ainsi que les sorties enregistrées du contrôle et du correcteur montrant les chemins d'acceptation et de rejet.

## 3. Objectifs pédagogiques

- Identifier les actifs, leur classification, les flux de données et les frontières de confiance.
- Appliquer les six catégories STRIDE sans confondre menace et vulnérabilité.
- Évaluer l'impact et la vraisemblance sur une échelle déclarée de 1 à 5.
- Relier les mesures de réduction à des menaces précises et désigner des responsables redevables.
- Valider un modèle de menaces comme preuve d'ingénierie lisible par machine.

## 4. Système analysé

```mermaid
flowchart LR
  PR[Pull request du contributeur] --> CI[CI GitHub Actions]
  CI --> REG[Registre de conteneurs]
  REG --> SIGN[Signature et provenance]
  SIGN --> PROM[Passerelle de promotion]
  PROM --> K8S[API Kubernetes]
  K8S --> API[API SecureBank]
  API --> DB[(Données de transactions)]
```

Les frontières de confiance se situent notamment entre les contributions non fiables et les workflows protégés, entre l'identité de build et le registre, ainsi qu'entre le récepteur de promotion et l'API Kubernetes.

## 5. Prérequis

- Atelier L00-01 — préparation du poste de travail.
- Connaissances de base de GitHub Actions et du cycle de livraison logicielle.
- Python 3.12 pour le validateur.

## 6. Environnement de départ

Initialisez une branche de travail et inspectez les fichiers de départ :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L00-02 2>/dev/null || git switch practice/L00-02   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$R/labs/L00-02-threat-modeling/practice"
cd "$R/labs/L00-02-threat-modeling/practice"   # restez ici pour tout l'atelier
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


**Explication des commandes :**
- `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
- `mkdir -p` crée le répertoire `practice` s'il n'existe pas.
- `cp` copie le modèle de départ vers le fichier que vous allez compléter. Le modèle original reste intact.

Fichiers :

- `starter/threat-model.template.json` — modèle JSON à compléter par l'apprenant.
- `practice/threat-model.json` — votre modèle de menaces modifiable.
- `challenge/README.md` — consigne d'extension indépendante.
- `fixtures/securebank-threat-model.json` — modèle de référence (à consulter uniquement après réussite de `verify.py`).
- `fixtures/incomplete-threat-model.json` — modèle volontairement défectueux pour BREAK/FIX.
- `scripts/module-00/threat_model_gate.py` — contrôle de validation lisible par machine.
- `validation/verify.py` — correcteur automatique local.

## 7. LEARN — STRIDE et évaluation du risque

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Équipe Dev
    participant M as threat-model.json
    participant G as Portail (STRIDE)
    participant R as verify.py
    Dev->>M: actifs + frontières + flux + menaces
    M->>G: valide (réfs + risque = impact × vraisemblance)
    alt défaut
        G-->>Dev: FLOW-002 / THREAT-003 FAIL
        Dev->>M: corrige les réfs
        M->>G: revalide
    end
    G-->>R: PASS
    R-->>Dev: LAB SCORE 4/4
```

Les catégories STRIDE sont :

- **S — Spoofing (usurpation d'identité)**
- **T — Tampering (altération)**
- **R — Repudiation (répudiation)**
- **I — Information Disclosure (divulgation d'informations)**
- **D — Denial of Service (déni de service)**
- **E — Elevation of Privilege (élévation de privilèges)**

Un scénario de menace décrit l'objectif d'un attaquant et un chemin traversant une frontière de confiance. Une mesure d'atténuation est un contrôle ; le risque résiduel est le risque qui subsiste après la mise en place de ce contrôle.

Le score de risque est `impact × vraisemblance`, chaque facteur étant noté de 1 à 5. Les niveaux sont :

| Score | Niveau |
|---:|---|
| 1–4 | Faible |
| 5–9 | Moyen |
| 10–16 | Élevé |
| 17–25 | Critique |

Ce score sert à prioriser les actions. Il ne représente pas une probabilité et ne remplace pas le jugement d'experts.

> 📝 **Variante du support de cours (lab 00.4) :** le support demande également un **ADR-001** qui formalise la décision d'architecture motivée par le modèle de menaces (par exemple : « les secrets sont récupérés à l'exécution depuis Vault et ne sont jamais intégrés dans les artefacts »). Après validation du modèle, rédigez un court fichier `practice/ADR-001.md` avec le contexte, la décision et ses conséquences. Cette pratique de décision d'architecture sera réutilisée dans le reste du cours.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Définir le périmètre du système, les actifs et les frontières de confiance

- **Répertoire de travail :** `labs/L00-02-threat-modeling/practice`.
- **Fichier cible :** `labs/L00-02-threat-modeling/practice/threat-model.json` (à modifier).
- **Objectif :** remplacer les chaînes vides par `SecureBank Delivery Pipeline`, déclarer au moins deux `assets` classifiés (`A1`, `A2`, ...) et au moins deux `trust_boundaries` (`TB1`, `TB2`, ...).

Créez `threat-model.json` — collez ce gabarit, enregistrez, puis remplissez les champs pas à pas :

```json
{
  "system_name": "",
  "scope": "",
  "assets": [
    { "id": "A1", "name": "", "classification": "Public|Internal|Confidential|Restricted" }
  ],
  "trust_boundaries": [
    { "id": "TB1", "description": "", "crossing": "" }
  ],
  "data_flows": [
    { "source": "A1", "destination": "A2", "data": "", "protocol": "" }
  ],
  "threats": [
    {
      "id": "T1",
      "stride": "Spoofing|Tampering|Repudiation|Information Disclosure|Denial of Service|Elevation of Privilege",
      "scenario": "",
      "asset_refs": ["A1"],
      "boundary_refs": ["TB1"],
      "impact": 1,
      "likelihood": 1,
      "risk_score": 1,
      "risk_rating": "Low",
      "mitigations": [""],
      "owner": "",
      "residual_risk": ""
    }
  ]
}
```

```bash
code threat-model.json   # VS Code : collez → Ctrl+S (ou : nano threat-model.json)
```

<details>
<summary>⚡ **Raccourci** — copier le gabarit prêt à l'emploi au lieu de coller</summary>

`starter/threat-model.template.json` est le même fichier plus un en-tête `_instructions` que vous pouvez supprimer :

```bash
cp ../starter/threat-model.template.json threat-model.json
```

</details>

1. Modifiez `system_name`, `scope`, `assets` et `trust_boundaries` dans `threat-model.json` (`code threat-model.json` pour rouvrir). Décrivez le périmètre du pipeline analysé, identifiez les actifs importants et attribuez-leur des identifiants uniques. Définissez les frontières où des identités, privilèges ou niveaux de confiance différents se rencontrent.
2. **Vérifier la Tâche 1 :** confirmez que la syntaxe JSON est valide :

   ```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
   python3 -m json.tool "$R/labs/L00-02-threat-modeling/practice/threat-model.json" >/dev/null && echo "JSON: VALID"
   ```

   **Explication :** `python3 -m json.tool` analyse le fichier JSON. La redirection `>/dev/null` masque la sortie formatée ; `&&` n'affiche `JSON: VALID` que si l'analyse a réussi.

### Tâche 2 — Cartographier les flux de données et les menaces STRIDE

- **Fichier cible :** `labs/L00-02-threat-modeling/practice/threat-model.json` (à modifier).
- **Objectif :** ajouter des `data_flows` faisant référence aux identifiants des actifs et au moins deux `threats` couvrant au moins deux catégories STRIDE distinctes. Chaque menace doit contenir des `asset_refs` et `boundary_refs` valides, un `impact` (1–5), une `likelihood` (1–5), un `risk_score = impact * likelihood` cohérent, un `risk_rating`, des `mitigations` concrètes, un `owner` et un `residual_risk`.

<details>
<summary>💡 Astuce — seuils de classification du risque</summary>

`1–4` = `Low`, `5–9` = `Medium`, `10–16` = `High`, `17–25` = `Critical`. Les valeurs attendues par le validateur sont ces libellés exacts en anglais. Toute incohérence fait échouer `threat_model_gate.py`.

</details>

**Conseil de modélisation :** un flux de données doit relier des composants ou actifs identifiés. Une menace doit référencer des identifiants existants, pas des descriptions libres qui ne peuvent pas être contrôlées automatiquement. Décrivez une situation concrète : acteur, capacité, cible, frontière franchie, impact et contrôle.

> ⚠️ **`data_flows` : les deux extrémités doivent être des identifiants d'actifs déclarés** (`A1`, `A2`, `A3`, ...) — les identifiants de frontière (`TB1`, ...) sont rejetés avec l'erreur `FLOW-002`. Une frontière décrit *où* la confiance change ; un flux décrit *quels actifs* échangent des données — les champs `data`/`protocol` du flux peuvent mentionner la frontière franchie. Ajoutez un troisième actif si votre flux a besoin d'une destination.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Quelle différence existe entre une *menace* et une *vulnérabilité* dans ce modèle ?
2. Pourquoi chaque valeur de `asset_refs` et `boundary_refs` doit-elle correspondre à un identifiant déclaré plutôt qu'à du texte libre ?

Exécutez le contrôle du dépôt et le correcteur local sur `practice/threat-model.json` :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
python3 "$R/scripts/module-00/threat_model_gate.py" \
  --model "$R/labs/L00-02-threat-modeling/practice/threat-model.json"

python3 "$R/labs/L00-02-threat-modeling/validation/verify.py" --target practice \
  | tee "$R/labs/L00-02-threat-modeling/practice/validation-evidence.txt"
```

**Explication :**
- Le premier appel exécute la règle de validation partagée du dépôt.
- L'option `--model` désigne explicitement le fichier JSON à contrôler.
- Le second appel exécute le correcteur propre à l'atelier.
- `--target practice` indique où trouver les livrables.
- `tee` conserve la sortie du correcteur dans `validation-evidence.txt`.

Sortie attendue :

```text
[PASS] Task 1 — threat-model.json exists
[PASS] Task 2 — at least 2 assets and 2 trust boundaries defined
[PASS] Task 3 — at least 2 distinct STRIDE threat categories covered
[PASS] Task 4 — threat_model_gate.py passes
LAB SCORE: 4/4 PASS
```

Validez ensuite l'exemple incomplet pour vérifier la détection négative. Il doit retourner le code de sortie 1 :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
python3 "$R/scripts/module-00/threat_model_gate.py" \
  --model "$R/labs/L00-02-threat-modeling/fixtures/incomplete-threat-model.json"
```

Un rejet de ce modèle est le résultat attendu : le contrôle doit détecter les informations manquantes ou incohérentes.

## 10. BREAK — Panne contrôlée

Travaillez sur une **copie** afin de préserver votre modèle réel :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
cp "$R/labs/L00-02-threat-modeling/practice/threat-model.json" /tmp/broken-model.json
```

**Explication :** `cp` crée une copie temporaire dans `/tmp`. Les défauts de l'exercice seront injectés dans cette copie, et non dans votre livrable.

Introduisez ensuite exactement un défaut dans `/tmp/broken-model.json`, puis relancez le contrôle :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
# Option 1 — remplacer une référence asset_refs par "A999" (actif inconnu)
# Option 2 — remplacer stride_category par "Malware" (catégorie hors STRIDE)
# Option 3 — modifier risk_score pour qu'il ne soit plus égal à impact * likelihood

python3 "$R/scripts/module-00/threat_model_gate.py" --model /tmp/broken-model.json; echo "exit=$?"
```

**Résultat attendu :** le contrôle affiche la raison précise du rejet et `exit=1`. Testez chaque défaut séparément : une panne à la fois permet de comprendre précisément la règle violée.

## 11. FIX — Diagnostic et remédiation

Appliquez la chaîne de diagnostic :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

Corrigez le défaut dans `/tmp/broken-model.json` : restaurez l'identifiant réel de l'actif, choisissez une catégorie STRIDE valide ou rétablissez l'égalité `impact * likelihood = risk_score`.

Relancez les contrôles :

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
python3 "$R/scripts/module-00/threat_model_gate.py" --model /tmp/broken-model.json   # résultat attendu : PASS
python3 "$R/scripts/module-00/threat_model_gate.py" \
  --model "$R/labs/L00-02-threat-modeling/practice/threat-model.json"             # le modèle réel doit toujours passer
```

Le premier appel prouve que la copie corrigée est valide. Le second garantit que le modèle original n'a pas été endommagé pendant l'exercice.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez :

- pourquoi un contrôle peut réduire plusieurs menaces à la fois ;
- pourquoi une menace à risque élevé peut subsister après l'atténuation ;
- pourquoi une mesure sans propriétaire désigné ne constitue pas un contrôle opérationnel.

## 13. CHALLENGE — Ingénierie autonome

Ajoutez des menaces couvrant la répudiation, la divulgation d'informations, le déni de service et l'élévation de privilèges. Pour chaque scénario, expliquez :

- s'il est applicable au système étudié ;
- quelles preuves démontreraient l'efficacité du contrôle ;
- quels risques nécessitent une décision d'architecture plutôt qu'une simple correction de code.

## 14. SOLUTION — Modèle de référence

Le fichier SecureBank fourni dans `fixtures` est un modèle de référence illustratif. Il ne constitue pas une évaluation complète d'un véritable système bancaire. Les apprenants doivent adapter le périmètre, les actifs et les scénarios de menace à l'architecture réellement étudiée.

## 15. CLEANUP — Nettoyage

Aucune ressource cloud, aucun identifiant et aucune cible externe ne sont utilisés. Supprimez les variantes temporaires du modèle et les rapports provisoires qui ne doivent pas être conservés.

## 16. Liste de contrôle des preuves

- [ ] Inventaire des actifs et classifications.
- [ ] Frontières de confiance et flux de données.
- [ ] Menaces STRIDE avec identifiants uniques.
- [ ] Chaque menace référence des actifs et frontières connus.
- [ ] Mesures d'atténuation et responsables identifiés.
- [ ] Score et niveau de risque cohérents.
- [ ] Risque résiduel enregistré.
- [ ] Modèle incomplet rejeté et modèle corrigé accepté.

## 17. Dépannage

| Constat | Signification | Remédiation |
|---|---|---|
| Référence d'actif inconnue | La menace référence un actif non défini | Ajouter l'actif ou corriger son identifiant |
| Référence de frontière inconnue | La menace n'est pas reliée à un franchissement de confiance | Définir la frontière et la référencer |
| STRIDE invalide | La catégorie ne fait pas partie de la taxonomie STRIDE | Choisir la catégorie applicable |
| Score de risque incohérent | Le score ne correspond pas à impact × vraisemblance | Recalculer le score et le niveau |
| Mesure/responsable absent | Le risque ne possède pas de traitement opérationnel attribué | Ajouter un contrôle concret et un rôle responsable |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** [Run #47828759681](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759681) a exécuté les fixtures positives et négatives du modèle de menaces ainsi que les tests de régression sur Ubuntu 24.04, vérifié les empreintes des preuves et téléversé des preuves assainies.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Sur les deux snapshots WS-LINUX-2404 et WS-WIN11-WSL2, installez/utilisez l'environnement Python 3.12 déclaré, exécutez le validateur sur le modèle SecureBank valide et sur le modèle volontairement incomplet, vérifiez les résultats attendus d'acceptation/rejet, exécutez les tests de régression et calculez les empreintes des rapports assainis.

Collectez le système/build, l'architecture, la version Python, le commit exact, l'identifiant du snapshot, les commandes, les codes de sortie et les preuves de nettoyage. PowerShell sous Windows peut appeler Python directement ; ne déduisez aucun comportement WSL2 si l'atelier n'a pas été exécuté dans WSL2.

Le workflow GitHub-hosted constitue uniquement une preuve G2. Tant que les deux profils de postes propres n'ont pas réussi et que les preuves ne sont pas conservées, l'atelier doit rester **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 4/4 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L00-02/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant produit un modèle de menaces complet, démontre que le validateur rejette les menaces incohérentes ou non traçables, explique le positionnement des contrôles et le risque résiduel, puis remet le modèle validé.
