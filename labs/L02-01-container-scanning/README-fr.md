# L02-01 — Scanner et trier les risques d'une image conteneur

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Praticien · **Durée cible :** 120 minutes

## 1. Scénario métier

SecureBank doit examiner l'image de son API de transactions avant sa promotion. Un rapport de scanner ne constitue pas à lui seul une décision de release : l'équipe a besoin de preuves lisibles par machine et d'un triage raisonné qui sépare les signaux du scanner des décisions de risque.

> 🚀 **Projet de release — Phase 2/5 — Build et durcissement.** La première image candidate existe ; avant sa promotion, il faut inventorier ce qu'elle contient réellement. **Entrée :** une image conteneur. **Livrables :** rapports Trivy JSON et `triage-summary.md`, ainsi que l'installation Trivy réutilisée dans les ateliers suivants. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Utiliser Trivy sur une image locale et des fixtures de dépôt synthétiques, produire des preuves lisibles par machine et documenter la sévérité, la disponibilité d'un correctif, l'applicabilité et l'exposition à l'exécution.

> 📦 **Livrables attendus :**
> - `practice/image-vulnerabilities.json`, `practice/filesystem.json`, `practice/secret-fixture.json` — preuves de scan ;
> - `practice/triage-summary.md` — votre analyse ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

> 🔗 **Dépendance :** L00-01 (Docker). **Suite :** l'image scannée ici sera durcie dans L02-02 et fera l'objet d'un SBOM dans L04-01.

## 3. Objectifs pédagogiques

- Exécuter des scans d'image, de système de fichiers et de secrets.
- Enregistrer la version Trivy, les métadonnées de la base, l'heure du scan et le digest de l'image.
- Exporter et inspecter les rapports JSON.
- Évaluer la sévérité, la disponibilité d'un correctif, l'applicabilité et l'exposition à l'exécution.
- Configurer un gate sans masquer les résultats.

## 4. Architecture et frontières de confiance

```mermaid
flowchart TD
  Source[Code source et fixtures] --> FS[Scan du système de fichiers]
  Source --> Secret[Scan de secrets]
  Dockerfile[Dockerfile] --> Build[Build local]
  Build --> Image[Image locale]
  Image --> Scan[Scan de l'image]
  FS --> Evidence[Preuves JSON]
  Secret --> Evidence
  Scan --> Evidence
  Evidence --> Triage[Triage humain et gate]
```

Le scanner est un outil de reporting, pas un point d'application des politiques. Le triage et le gate constituent la frontière de décision où les résultats deviennent des décisions de sécurité.

## 5. Prérequis

- Docker Engine (voir L00-01, Tâche 0, s'il est absent), Git et Python 3.
- **Trivy v0.76.0**, version épinglée pour ce cours. Sous Linux/macOS, installez depuis le canal officiel :

  ```bash
  curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh \
    | sudo sh -s -- -b /usr/local/bin v0.76.0
  trivy --version   # sortie attendue : "Version: 0.76.0"
  ```

  **Explication :**
  - `curl -sfL` télécharge le script d'installation en mode silencieux, échoue sur une erreur HTTP et suit les redirections.
  - Le tube transmet le script à `sudo sh`.
  - `-b /usr/local/bin` définit le répertoire d'installation.
  - `v0.76.0` épingle la version attendue pour rendre l'environnement reproductible.
  - `trivy --version` vérifie la version effectivement installée.

- Le premier téléchargement de la base nécessite un accès réseau approuvé au registre ou un cache approuvé préchargé. Enregistrez les versions exactes ; ne déduisez jamais une version certifiée d'une installation via un gestionnaire de paquets non épinglé.

<details>
<summary>💡 Astuce — Windows/WSL2</summary>

Dans WSL2, le même script `install.sh` fonctionne si `sudo` est disponible. Préférez installer Trivy dans WSL2 plutôt que d'utiliser le binaire Windows afin que les chemins et le socket Docker local se comportent comme dans le laboratoire Linux.

</details>

## 6. Environnement de départ

- `labs/L02-01-container-scanning/fixtures/secret-fixture.conf` — fausse credential synthétique pour le scan de secrets (jamais un vrai secret).
- `labs/L02-01-container-scanning/fixtures/trivy-secret.yaml` — configuration du scanner pour la fixture.
- `labs/L02-02-container-hardening/starter/Dockerfile` — image à tester, construite localement à la Tâche 1.
- `practice/` — votre répertoire de travail.
- `validation/verify.py` — correcteur local.
- `scripts/` — assistants à l'épreuve du copier-coller : `scan-image.sh`, `scan-filesystem.sh`, `scan-secret-fixture.sh`, `write-triage-summary.sh`.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant Img as Image
    participant T as Trivy
    participant R as Rapport
    Dev->>Img: docker pull / build
    Img->>T: trivy image <name>
    T->>T: corrèle base CVE (OS + paquets app)
    T-->>R: findings par sévérité
    R-->>Dev: liste HIGH/CRIT → entrée du triage
```

Trivy peut inspecter les paquets d'une image, les dépendances d'un système de fichiers, les secrets et la configuration. Ces scanners n'ont pas la même couverture. Un scan réussi prouve uniquement que l'analyse s'est terminée. Les résultats de vulnérabilités dépendent de l'instantané de la base : ne promettez pas un nombre fixe de CVE.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Initialiser `practice/` et scanner l'image de formation et le système de fichiers

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles :** `labs/L02-01-container-scanning/practice/image-vulnerabilities.json` et `practice/filesystem.json` (à créer).

1. **Créer votre branche et les répertoires.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L02-01 2>/dev/null || git switch practice/L02-01   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice"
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


   La branche isole vos modifications ; `mkdir -p` prépare le répertoire de preuves.

2. **Construire l'image de départ et lancer les scans Trivy image et filesystem.**

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-image.sh"
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-filesystem.sh"
   ```

   <details>
   <summary>Les commandes brutes exécutées par les scripts</summary>

   ```bash
   trivy --version
   trivy image --download-db-only
   docker build -t securebank-api:training -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
   trivy image --scanners vuln --format json --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/image-vulnerabilities.json" securebank-api:training
   trivy fs --scanners vuln,secret,misconfig --format json --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/filesystem.json" .
   ```

   </details>

   **Explication commande par commande :**
   - `trivy --version` consigne la version réellement exécutée.
   - `trivy image --download-db-only` télécharge/actualise la base de vulnérabilités sans lancer encore de scan.
   - `docker build -t ... -f ... contexte` construit localement l'image SecureBank avec le Dockerfile indiqué ; `-t` lui attribue le tag `securebank-api:training`.
   - `trivy image --scanners vuln` analyse les vulnérabilités de l'image ; `--format json` choisit le format machine-readable et `--output` fixe le fichier de preuve.
   - `trivy fs --scanners vuln,secret,misconfig` analyse le répertoire courant pour les vulnérabilités, secrets et mauvaises configurations.

3. **Scanner également la fixture de secret synthétique.**

   ```bash
   bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh"
   ```

   <details>
   <summary>La commande brute exécutée par le script</summary>

   ```bash
   trivy fs --secret-config "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/trivy-secret.yaml" \
     --scanners secret --format json \
     --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/secret-fixture.json" \
     "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf"
   ```

   </details>

   **Explication :** `--secret-config` charge les règles dédiées ; `--scanners secret` limite ce passage à la détection de secrets ; `--output` enregistre le résultat JSON ; le dernier argument cible uniquement le fichier de fixture synthétique.

### Lire vos résultats — avant de rédiger le triage

Un chiffre de scan est un *signal*, pas un verdict. Relisez le vôtre avec cette grille :

| Ce que vous voyez | Ce que ça signifie vraiment | Quoi en faire |
|---|---|---|
| `251 vulnerabilities` | Correspondances entre les paquets installés et la **base CVE du jour** — pas 251 incidents | Ne citez jamais le total brut seul ; attachez toujours la date de la DB |
| `HIGH 54, MEDIUM 87, LOW 90` | Sévérité = score CVSS amont du *CVE du paquet*, pas votre exposition | Classez par sévérité × corrigibilité, pas par sévérité seule |
| `UNKNOWN 20` | CVEs répertoriés mais **pas encore notés** | Revérifiez après la prochaine maj de la DB ; ne les écartez pas silencieusement |
| Top paquets : `libc`, `openssl`, `sqlite` | ~70 % des résultats vivent dans l'**image de base** (`python:3.12-slim`/debian), pas dans votre code | La remédiation principale est *changer d'image de base*, pas patcher `app.py` |
| `Fixable : 64/251` | Seuls ~25 % ont un `FixedVersion` (un vrai chemin de mise à jour) | Gate sur les HIGH/CRITICAL *corrigibles* ; risque accepté documenté pour le reste |

**Deux pièges à nommer dans votre synthèse :**

- *Code de sortie 0 ≠ propre.* Un scan prouve que le scan a tourné — un résultat vide peut signifier un trou de couverture ou une cible en échec, pas l'absence de risque.
- *« Zéro vulnérabilité » n'est pas un gate réaliste* sur une image Debian. Un gate défendable sonne comme : **bloquer la promotion sur les résultats ayant un correctif ; documenter le risque accepté pour le reste.**

### Tâche 2 — Documenter le triage dans `practice/triage-summary.md`

- **Fichier cible :** `labs/L02-01-container-scanning/practice/triage-summary.md` (à créer).
- **Objectif :** enregistrer le digest de l'image, la version Trivy et les métadonnées de la base, les principaux résultats par sévérité/paquet, la disponibilité d'un correctif et confirmer qu'aucune valeur brute de secret n'est copiée.

Votre analyse doit distinguer un signal technique du scanner d'une décision de risque. Pour chaque résultat important, documentez l'applicabilité, l'exposition réelle, le correctif éventuel et la justification de la décision.

Générez une synthèse pré-remplie à partir des vrais chiffres de votre scan, puis relisez et modifiez la ligne **Décision** — c'est votre analyse :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/write-triage-summary.sh"
code "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/triage-summary.md"   # relisez + modifiez (ou : nano …)
```

<details>
<summary>💡 Astuce — inspecter rapidement les résultats JSON avec Python</summary>

Utilisez `python3 -c "import json, pathlib; d=json.loads(pathlib.Path('labs/L02-01-container-scanning/practice/image-vulnerabilities.json').read_text()); print(sorted(d))"` pour inspecter les clés du rapport avant de rédiger votre synthèse.

</details>

#### Du rapport à la remédiation — utilisez les résultats pour durcir l'image

Le rapport JSON n'est pas le produit final — il pilote les changements du Dockerfile dans L02-02. Extrayez la colonne actionnable (`FixedVersion`) en tableau de remédiation :

```bash
python3 - <<'EOF'
import json
d = json.load(open("practice/image-vulnerabilities.json"))
for r in d.get("Results", []):
    for v in r.get("Vulnerabilities") or []:
        print(f"{v['Severity']:8} {v['PkgName']:15} {v['InstalledVersion']:12} -> {v.get('FixedVersion','NO FIX')}  {v['VulnerabilityID']}")
EOF
```

Puis mappez chaque ligne sur une couche de correction dans `labs/L02-02-container-hardening/practice/Dockerfile` :

| Type de paquet | Champ du rapport | Remédiation |
|---|---|---|
| Paquet OS (ex. `zlib1g`) | `FixedVersion` = `1:1.3` | Tag/digest d'image de base plus récent, ou couche `apt-get install -y --only-upgrade <pkg>` |
| Paquet Python (ex. `urllib3`, `setuptools`) | `FixedVersion` = `3.0.14` / `2.3.2` | Épingle relevée dans `requirements.txt`, ou `pip install -U <pkg>==<FixedVersion>` avant la copie de l'app |
| `NO FIX` | — | Contrôle compensatoire : supprimer le paquet s'il est inutilisé, documenter l'exposition dans `triage-summary.md` (c'est une *décision de risque*, pas une sortie de scan) |

Bouclez — rebuild avec le Dockerfile durci, relancez le même scan sur le nouveau tag, vérifiez que les lignes `FixedVersion` ont disparu :

```bash
docker build -t securebank-api:hardened "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
trivy image --scanners vuln --format json \
  --output "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/image-vulnerabilities-hardened.json" \
  securebank-api:hardened
```

Mettez à jour `triage-summary.md` avec les comptes avant/après — ce delta *est* la preuve que le contrôle a fonctionné.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Pourquoi faut-il enregistrer les métadonnées/la date de la base Trivy et pas uniquement le résultat du scan ?
2. Un scan retourne le code 0 et zéro résultat : quelle autre explication est possible que « aucune vulnérabilité » ?

Depuis la racine du dépôt :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/practice/validation-evidence.txt"
```

Sortie attendue :

```text
[PASS] Task 1 — image-vulnerabilities.json is valid Trivy JSON
[PASS] Task 1 — filesystem.json is valid Trivy JSON
[PASS] Task 2 — triage-summary.md documents findings without raw secret values
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Scannez la fixture contenant un faux token synthétique** (ce n'est pas un identifiant valide, mais le scanner doit tout de même le détecter) :

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh" --table
```

<details>
<summary>La commande brute exécutée par le script</summary>

```bash
trivy fs --secret-config "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/trivy-secret.yaml" \
  --scanners secret --format table "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf"
```

</details>

**Résultat attendu :** un résultat de type `secret` qui nomme le fichier fixture. Capturez le résultat sans recopier sa valeur dans les preuves.

Deuxième panne contrôlée possible : indiquez à `--format json` un chemin de sortie inexistant et notez la différence entre une *erreur du scanner* et un *scan propre*. Une erreur d'exécution ne doit jamais être interprétée comme l'absence de vulnérabilité.

## 11. FIX — Diagnostic et remédiation

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Produisez une copie propre de la fixture** (retirez le secret synthétique sans toucher l'original) :

```bash
cp "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/fixtures/secret-fixture.conf" /tmp/clean.conf
sed -i 's/=.*/=<removed>/' /tmp/clean.conf
```

**Étape 2 — Rescannez la copie propre — le résultat doit disparaître :**

```bash
bash "$(git rev-parse --show-toplevel)/labs/L02-01-container-scanning/scripts/scan-secret-fixture.sh" /tmp/clean.conf --table
```

**Attendu :** aucun secret détecté.

**Explication :** `cp` crée une copie temporaire ; `sed -i` remplace la valeur de la ligne dans cette copie ; Trivy rescane le fichier nettoyé. Le fichier de fixture original reste intact.

Si un véritable identifiant est découvert, révoquez-le ou faites-le tourner en premier : supprimer une ligne ne suffit pas. Conservez les résultats sans rapport et évitez les exclusions trop larges.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi le code de sortie du scanner ne constitue pas une évaluation complète du risque, pourquoi les résultats CVE évoluent avec le temps, comment l'accessibilité et l'exposition influencent le triage et pourquoi les rapports doivent être publiés même lorsqu'un gate échoue.

## 13. CHALLENGE — Ingénierie autonome

Scannez une deuxième image locale choisie par le formateur. Remettez un tableau de triage contenant le digest de l'artefact, les métadonnées de la base, la sévérité, le paquet, le correctif, l'applicabilité, l'impact métier et la remédiation.

Si aucun résultat n'est retourné, expliquez la couverture et les preuves disponibles ; n'inventez pas un nombre minimal de vulnérabilités.

## 14. SOLUTION — Implémentation de référence

Le matériel de référence du formateur est séparé. Terminez d'abord le challenge.

## 15. CLEANUP — Nettoyage

```bash
docker image rm securebank-api:training
rm -rf reports /tmp/clean.conf
```

**Explication :** la première commande supprime l'image locale de formation ; la seconde retire les rapports temporaires et le fichier de test. Ne supprimez pas les preuves assainies qui doivent être remises.

## 16. Liste de contrôle des preuves

- [ ] Scans image et filesystem terminés.
- [ ] Rapports JSON analysables.
- [ ] Version outil, métadonnées DB, horodatage du scan et digest image enregistrés.
- [ ] Résultats regroupés par sévérité et paquet.
- [ ] Applicabilité et disponibilité des correctifs examinées.
- [ ] Une erreur du scanner n'est pas présentée comme un scan propre.

## 17. Dépannage

| Symptôme | Preuve | Cause probable | Réponse |
|---|---|---|---|
| Téléchargement DB échoué | Erreur réseau/registre | Egress ou proxy | Utiliser un cache préchargé approuvé et consigner sa provenance |
| Aucun résultat | Tableaux de résultats vides | Cible propre ou lacune de couverture | Inspecter l'inventaire des paquets et les journaux du scanner |
| Scan lent | Téléchargement DB/analyse des couches | Cache froid ou image volumineuse | Précharger une base approuvée et réduire la taille de l'image |
| Code non nul | Sortie du scanner | Échec de politique ou d'exécution | Inspecter le rapport et distinguer erreur du scanner et échec du gate |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L02-01/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant produit des preuves de scan reproductibles, un triage argumenté, réussit le scénario BREAK/FIX du secret synthétique et vérifie le nettoyage.
