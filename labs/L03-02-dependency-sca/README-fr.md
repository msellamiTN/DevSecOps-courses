# L03-02 — Inventaire des dépendances et analyse de composition logicielle (SCA)

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · Praticien · 90 minutes

## 1. Scénario métier

SecureBank doit comprendre quels paquets tiers sont livrés avec son API de transactions, quels avis de sécurité s'appliquent et si une mise à jour sûre est disponible avant la release.

> 🚀 **Projet de release — Phase 3/5 — Tests de sécurité applicative.** Les dépendances constituent la deuxième surface d'attaque : auditez la version volontairement vulnérable `urllib3 1.25.8` (21 avis), mettez-la à niveau vers une version corrigée et documentez le triage. **Entrée :** fixture de dépendances vulnérables. **Livrables :** `requirements.txt` corrigé et `triage-record.md`. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Produire une évaluation reproductible des dépendances, examiner les avis dans leur contexte, corriger une dépendance vulnérable et conserver les preuves du nouveau scan.

> 📦 **Livrables attendus :**
> - `practice/requirements.txt` — versions exactes et corrigées ;
> - `practice/triage-record.md` — analyse des avis ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

> 🔗 **Dépendance :** L02-01 (Trivy). **Suite :** la politique SBOM/risque abordée ici est exercée de bout en bout dans L04-01.

## 3. Objectifs pédagogiques

- Distinguer les dépendances directes et transitives, ainsi que les composants installés et effectivement livrés.
- Exécuter pip-audit sur des fixtures vulnérables et corrigées.
- Évaluer les versions affectées, l'accessibilité du code concerné, l'exploitabilité et les versions corrigées.
- Générer un SBOM et expliquer les limites de l'inventaire.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Manifest[Manifeste de dépendances] --> Resolver[Résolveur isolé / environnement virtuel]
  Resolver --> Inventory[Inventaire des dépendances résolues]
  Inventory --> Audit[pip-audit + source d'avis]
  Inventory --> SBOM[Générateur CycloneDX / SPDX]
  Audit --> Triage[Triage ingénierie]
  SBOM --> Triage
  Triage --> Gate[Politique de release]
  Gate -->|blocage| Update[Mise à jour / revue d'exception]
  Update --> Resolver
```

Les manifestes de dépendances et les paquets sont des entrées externes. Les services d'avis sont des sources de renseignement externes dont les données peuvent évoluer dans le temps.

## 5. Prérequis

- Python 3.12 ou supérieur avec `python3-venv`.
- Git et pip.
- pip-audit **2.10.1** (version de référence CI).
- Trivy **0.76.0** pour la génération de SBOM au niveau image (voir L02-01 pour l'installation épinglée).
- Accès réseau aux sources de paquets et d'avis de sécurité.
- Un environnement Python isolé.

Ne faites pas les essais de cet atelier dans l'environnement Python global de la machine.

Vérifiez les outils disponibles :

```bash
python3 --version
python3 -m pip --version
trivy --version
```

## 6. Environnement de départ

- `fixtures/requirements.insecure.txt` : fixture vulnérable contenant `urllib3 1.25.8`.
- `fixtures/requirements.baseline.txt` : fixture corrigée contenant `urllib3 2.8.0`.
- La CI Academy génère des inventaires CycloneDX et SPDX à partir de l'image SecureBank durcie. Il s'agit d'un périmètre différent de l'inventaire d'un environnement Python.

**Distinction importante :** pip-audit analyse les dépendances Python résolues à partir du manifeste et de l'environnement ciblés. Un SBOM d'image conteneur inventorie les composants détectables dans l'image complète. Ces deux inventaires ne sont pas interchangeables.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant M as Manifeste/lockfile
    participant S as Scanner SCA
    participant DB as Base vulns (OSV/GHSA)
    Dev->>S: scan des dépendances
    S->>M: résout directes + transitives
    M-->>S: liste paquet@version
    S->>DB: corrèle CVE/GHSA
    DB-->>S: plages affectées
    S-->>Dev: deps vulnérables → épingler/maj → re-scan
```

La SCA identifie les avis de sécurité connus associés aux paquets. La présence d'un paquet vulnérable ne prouve pas à elle seule que le code vulnérable est atteignable ou exploitable ; l'absence d'avis ne prouve pas que le composant est sûr.

Consignez la source des avis et l'heure de mise à jour des données, car le renseignement sur les vulnérabilités évolue.

- **Dépendance directe :** déclarée explicitement par le projet.
- **Dépendance transitive :** installée parce qu'une autre dépendance en a besoin.
- **Version affectée :** version comprise dans la plage concernée par un avis.
- **Version corrigée :** version dans laquelle le problème identifié est corrigé.
- **Atteignabilité :** possibilité que le chemin de code concerné soit effectivement utilisé dans le contexte de l'application.

> 📝 **Variante du support de cours (lab 03.2) :** le support formateur réalise cet audit avec `trivy fs` au lieu de pip-audit — par exemple `trivy fs --scanners vuln --format json -o evidence/sca.json .` analyse les manifestes et peut également produire un SBOM CycloneDX avec le même outil. pip-audit est la référence native Python utilisée ici ; `trivy fs` généralise l'analyse aux dépôts polyglottes. Les deux approches peuvent satisfaire le contrôle SCA : consignez toujours l'outil qui a produit vos preuves.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Initialiser `practice/requirements.txt` et auditer la baseline vulnérable

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L03-02-dependency-sca/practice/requirements.txt` (à créer).

1. **Créer une branche de travail et le répertoire `practice/`.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L03-02 2>/dev/null || git switch practice/L03-02   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice"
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
   - `mkdir -p` crée le répertoire des fichiers de travail et de preuves.

2. **Copier le manifeste vulnérable dans le répertoire de travail.**

   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/fixtures/requirements.insecure.txt" "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt"
   ```

   **Explication :** vous travaillez sur une copie du manifeste afin de conserver la fixture originale comme référence. Le fichier copié contient volontairement la version vulnérable d'`urllib3`.

3. **Créer un environnement Python isolé.**

   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   python3 -m pip install --upgrade pip
   python3 -m pip install "pip-audit==2.10.1"
   ```

   **Explication commande par commande :**
   - `python3 -m venv .venv` crée un environnement virtuel local dans le répertoire `.venv`.
   - `. .venv/bin/activate` active cet environnement dans le shell courant.
   - `python3 -m pip install --upgrade pip` met à niveau pip dans l'environnement isolé.
   - `python3 -m pip install "pip-audit==2.10.1"` installe exactement la version de référence de pip-audit. L'opérateur `==` fixe la version.

   Sous PowerShell, activez l'environnement avec :

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   Ne jamais installer les paquets vulnérables dans l'environnement global de la machine.

4. **Auditer le manifeste vulnérable et enregistrer le rapport JSON.**

   ```bash
   pip-audit -r "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt" --format=json --output "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/sca-before.json" || true
   ```

   **Explication :**
   - `pip-audit` analyse les dépendances déclarées dans le fichier indiqué par `-r`.
   - `--format=json` demande un rapport structuré en JSON.
   - `--output` enregistre le rapport dans `sca-before.json`.
   - `|| true` permet au shell de poursuivre l'atelier même si pip-audit retourne un code non nul parce qu'il a trouvé des vulnérabilités.

   Le rapport `sca-before.json` constitue la preuve de baseline vulnérable. Ne le confondez pas avec un rapport de validation réussie.

### Tâche 2 — Corriger `practice/requirements.txt` et documenter le triage

- **Fichiers cibles :**
  - `labs/L03-02-dependency-sca/practice/requirements.txt` (à modifier) ;
  - `labs/L03-02-dependency-sca/practice/triage-record.md` (à créer).

1. **Mettre à jour le pin vers une version corrigée.**

   Modifiez `practice/requirements.txt` pour utiliser une version corrigée et épinglée, par exemple :

   ```text
   urllib3==2.8.0
   ```

   Vérifiez que la version correspond à la fixture de référence `requirements.baseline.txt`. Un pin exact rend le résultat plus reproductible qu'une plage de versions ouverte.

2. **Relancer pip-audit et enregistrer le rapport après correction.**

   ```bash
   pip-audit -r "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt" --format=json --output "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/sca-after.json"
   ```

   **Résultat attendu :** la commande se termine avec le code de sortie 0 et aucun avis connu ne concerne les versions résolues de ce manifeste.

3. **Créer `practice/triage-record.md`.**

   Documentez au minimum :
   - le nom du paquet et la version initialement vulnérable ;
   - l'identifiant de chaque avis pertinent ;
   - la plage de versions affectées ;
   - l'analyse d'atteignabilité dans le contexte applicatif ;
   - la version corrigée retenue et sa justification ;
   - les éventuelles conséquences de compatibilité ;
   - la source et l'heure des données d'avis ;
   - les hashes des rapports avant et après correction.

   <details>
   <summary>⚡ **Raccourci** — générer le gabarit sans éditeur</summary>

   ```bash
   cat > "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/triage-record.md" <<'EOF'
   # Registre de triage — L03-02 SCA dépendances

   - **Paquet :** urllib3
   - **Avis :** <identifiant GHSA/CVE depuis sca-before.json>
   - **Atteignabilité :** <le chemin de code vulnérable est-il réellement appelé ?>
   - **Version corrigée :** urllib3==2.8.0
   - **Hashes des rapports :** sca-before.json sha256=<…> · sca-after.json sha256=<…>
   - **Décision :** <pourquoi la mise à niveau est sûre / risque accepté sinon>
   EOF
   ```

   </details>

<details>
<summary>💡 Astuce — tester le gate commun de findings</summary>

Vous pouvez également soumettre `sca-before.json` et `sca-after.json` au gate commun avec `python3 scripts/module-03/finding_gate.py`. Ce script permet de tester le comportement de la politique sur les rapports générés.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi un pin exact `==` est-il nécessaire pour un gate SCA reproductible, et que permet l'opérateur `>=` à la place ?
2. Une CVE est corrigée dans une version plus récente : que devez-vous encore confirmer avant de mettre à jour le pin ?

Lancez le correcteur local depuis la racine du dépôt :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/validation-evidence.txt"
```

**Explication :**
- Le script `verify.py` contrôle les fichiers attendus dans le répertoire `practice`.
- `--target practice` sélectionne les livrables de l'apprenant.
- `tee` affiche et enregistre la sortie dans le fichier de preuves.

<badge color="success">Sortie attendue</badge>

```text
[PASS] Task 1 — practice/requirements.txt uses exact == pins and replaces insecure pin
[PASS] Task 2 — practice/triage-record.md documents SCA triage
LAB SCORE: 2/2 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Réintroduisez la version vulnérable dans une copie temporaire** (ne régressez jamais `practice/requirements.txt` — travaillez dans `/tmp`) :

```bash
cp "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/practice/requirements.txt" /tmp/req-broken.txt
sed -i 's/^urllib3==.*/urllib3==1.25.8/' /tmp/req-broken.txt
python3 -m pip install -q -r /tmp/req-broken.txt --target /tmp/sca-broken-lib 2>/dev/null
```

**Étape 2 — Relancez l'audit sur le pin dégradé :**

```bash
python3 -m pip_audit -r /tmp/req-broken.txt 2>&1 | tail -6; echo "exit=$?"
```

**Explication :**
- `cp` crée une copie temporaire du manifeste corrigé.
- `sed -i` remplace le pin d'`urllib3` dans cette copie par `1.25.8`.
- `python3 -m pip install` tente d'installer les dépendances dans `/tmp/sca-broken-lib`, sans modifier l'environnement global.
- `-q` réduit la sortie ; `-r` lit le manifeste temporaire ; `--target` définit le répertoire d'installation.
- `2>/dev/null` masque les messages d'erreur de l'installation.
- `python3 -m pip_audit` lance l'audit via le module Python ; `tail -6` affiche les six dernières lignes.
- `echo "exit=$?"` affiche le code de retour de la commande précédente dans le pipeline.

**Résultat attendu :** environ 20 avis réapparaissent pour `urllib3 1.25.8` et l'audit retourne un code non nul. Le nombre précis peut varier avec les données d'avis disponibles ; il ne doit pas être traité comme une constante universelle.

Gardez cet exercice dans les fichiers temporaires `/tmp`. Ne réintroduisez jamais la version vulnérable dans `practice/requirements.txt`.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Identifiez la plage affectée et la version corrigée supportée, puis restaurez le pin corrigé :**

```bash
sed -i 's/^urllib3==.*/urllib3==2.8.0/' /tmp/req-broken.txt
```

**Étape 2 — Relancez l'audit et confirmez le résultat propre :**

```bash
python3 -m pip_audit -r /tmp/req-broken.txt   # attendu : aucune vulnérabilité connue
```

**Étape 3 — Confirmez que `practice/` passe toujours :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-02-dependency-sca/validation/verify.py" --target practice
```

Expliquez les impacts sur la compatibilité et le déploiement. Ne supprimez pas un finding uniquement parce que l'atteignabilité est incertaine : documentez cette incertitude et la décision de risque.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi les notions suivantes répondent à des questions différentes :

- présence d'une dépendance ;
- atteignabilité du code vulnérable ;
- exploitabilité dans le contexte réel ;
- risque métier.

Expliquez également pourquoi les flux d'avis de sécurité et les nombres de CVE attendus ne constituent pas des oracles de test déterministes. Les bases peuvent évoluer, les avis peuvent être ajoutés ou corrigés et les résultats dépendent de la version des outils et des sources consultées.

## 13. CHALLENGE — Ingénierie autonome

Choisissez un finding concernant une dépendance transitive. Remettez :

- le chemin de dépendance qui introduit le paquet ;
- les preuves de l'avis ;
- la plage de versions affectées ;
- l'analyse d'atteignabilité ;
- la décision de mise à jour ou d'exception ;
- l'inventaire régénéré ;
- le rapport de retest.

Une exception doit comporter une justification, un propriétaire et une date de réexamen ; elle ne doit pas masquer silencieusement le finding.

## 14. SOLUTION — Implémentation de référence

La fixture de baseline corrigée et les assertions de la CI Academy fournissent le comportement de référence. Un résultat propre signifie que la fixture sélectionnée est corrigée ; il ne signifie pas que l'application entière est exempte de vulnérabilités.

## 15. CLEANUP — Nettoyage

Désactivez et supprimez l'environnement virtuel, puis supprimez les rapports temporaires après avoir calculé les hashes des preuves assainies. Supprimez les tags d'images temporaires s'ils ont été créés. Ne versionnez pas les dumps bruts d'environnement.

```bash
deactivate
rm -rf .venv /tmp/sca-broken-lib /tmp/req-broken.txt
git status --short
```

**Explication :**
- `deactivate` quitte l'environnement virtuel actif.
- `rm -rf` supprime l'environnement et les fichiers temporaires de l'exercice.
- `git status --short` permet de vérifier les fichiers encore modifiés ou non suivis. Conservez les preuves assainies requises pour la remise.

## 16. Liste de contrôle des preuves

- [ ] Commit exact, OS/build et versions des outils consignés.
- [ ] Manifestes vulnérable et corrigé audités.
- [ ] Source des avis et horodatage enregistrés.
- [ ] Analyse des dépendances directes/transitives et de l'atteignabilité documentée.
- [ ] Format SBOM, générateur, digest image et hashes consignés lorsque cela s'applique.
- [ ] Remédiation retestée et nettoyage vérifié.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| pip-audit ne parvient pas à résoudre les paquets | Journal du résolveur et réseau | Index de paquets ou proxy indisponible | Vérifier l'index et le proxy configurés ; consigner BLOCKED si la source est inaccessible |
| Nombre d'avis inattendu | Horodatage de la source et rapport JSON | Mise à jour du flux d'avis ou dérive des dépendances | Examiner chaque avis ; éviter les assertions sur un nombre fixe |
| La fixture corrigée est encore signalée | Chemin et version du paquet | Une dépendance transitive vulnérable subsiste | Inspecter l'arbre résolu et mettre à jour la dépendance réellement introduite |
| Inventaire SBOM vide | Sortie du générateur et identifiant de l'image | Mauvaise image/tag ou cible de scan non prise en charge | Vérifier l'existence de l'image et scanner son digest exact |

> ⚠️ **Important :** une panne réseau ou une indisponibilité de la source d'avis signifie que l'audit est bloqué. Elle ne signifie ni zéro vulnérabilité ni validation réussie.

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop.**

Exécutez les scans avec résolution réelle des dépendances sur les deux snapshots et consignez :
- OS/build ;
- versions Python, pip et pip-audit ;
- source des avis et horodatage ;
- résultats positifs et négatifs ;
- génération SBOM lorsqu'elle est prise en charge ;
- nettoyage ;
- preuves hachées.

Les indisponibilités réseau ou des sources d'avis doivent être marquées **BLOCKED**, et non PASS. Les résultats GitHub Actions restent des preuves distinctes.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 2/2 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L03-02/run-log.txt` sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant fournit des résultats SCA positifs et négatifs reproductibles, une décision de triage défendable, les preuves de correction des dépendances, un SBOM lorsque requis et une preuve de nettoyage.
