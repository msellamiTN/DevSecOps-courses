# L02-03 — Scanner Terraform et Kubernetes IaC

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Praticien · **Durée cible :** 150 minutes

## 1. Scénario métier

Le dépôt d'infrastructure SecureBank contient une exposition réseau trop large et un workload configuré avec des privilèges excessifs. Une règle d'entrée `0.0.0.0/0` et une spécification de pod `privileged: true` sont des erreurs typiques qui peuvent échapper à la revue de code et qu'un scanner doit détecter avant le déploiement.

> 🚀 **Projet de release — Phase 2/5 — Build et durcissement.** L'image ne représente que la moitié du rayon d'impact : le réseau Terraform (`0.0.0.0/0`) et le pod privilégié doivent respecter le même niveau d'exigence avant le déploiement. **Entrée :** fixtures Terraform et Kubernetes non sécurisées. **Livrables :** `main.tf` et `deployment.yaml` corrigés, que le cluster de la phase 4 appliquera. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Utiliser le scan de configuration Trivy sur des fixtures locales synthétiques, corriger les définitions Terraform et Kubernetes et prouver les propriétés de sécurité attendues.

> 📦 **Livrables attendus :** `practice/terraform/main.tf` et `practice/kubernetes/deployment.yaml` (IaC corrigée), `practice/validation-evidence.txt` (sortie du correcteur), ainsi que les rapports de scan avant/après.

> 🔗 **Dépendance :** L02-01 (Trivy v0.76.0). **Suite :** le modèle d'admission approché par ces contrôles sera appliqué en conditions réelles dans L04-04.

## 3. Objectifs pédagogiques

- Expliquer le scan IaC et ses limites.
- Scanner Terraform et Kubernetes avant le déploiement.
- Corriger l'exposition réseau publique et les workloads privilégiés.
- Appliquer les contrôles de sécurité du contexte de pod Kubernetes.
- Distinguer les résultats statiques de la posture runtime.

## 4. Architecture et frontières de confiance

```mermaid
flowchart TD
  Git[Dépôt Git] --> TF[Terraform]
  Git --> K8S[Manifests Kubernetes]
  TF --> Scan[Scan de configuration Trivy]
  K8S --> Scan
  Scan --> Report[Rapport JSON et tableau]
  Report --> Review[Revue sécurité]
  Review --> Fix[Remédiation]
  Fix --> ReScan[Rescan et assertions]
  ReScan --> Gate{Politique respectée ?}
```

## 5. Prérequis

- Trivy épinglé selon la chaîne d'outils du cours (voir prérequis L02-01 — v0.76.0).
- **Terraform CLI**, depuis le dépôt APT officiel HashiCorp :

  ```bash
  sudo apt-get install -y gnupg software-properties-common
  curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(. /etc/os-release && echo "$VERSION_CODENAME") main" \
    | sudo tee /etc/apt/sources.list.d/hashicorp.list
  sudo apt-get update && sudo apt-get install -y terraform
  terraform version   # vérification avec v1.17.x
  ```

  **Explication :**
  - Installe les outils nécessaires à la gestion des dépôts.
  - Télécharge la clé HashiCorp et la convertit au format keyring GPG.
  - Déclare le dépôt officiel pour le nom de version Ubuntu détecté.
  - Actualise l'index puis installe Terraform.
  - `terraform version` affiche la version réellement installée.

- **Client kubectl** (utilisé uniquement comme outil de vérification des manifests ; aucun cluster n'est nécessaire) :

  ```bash
  curl -fsSL "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" -o /tmp/kubectl
  sudo install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl
  kubectl version --client
  ```

  **Explication :** la première commande récupère la version stable puis télécharge le binaire correspondant ; `install` le place dans `/usr/local/bin` avec propriétaire root et permissions 0755 ; la dernière commande vérifie le client.

- Fixtures locales synthétiques uniquement. Aucun credential cloud ni cluster n'est requis.

## 6. Environnement de départ

- `starter/terraform/main.tf` — groupe de sécurité avec ingress `0.0.0.0/0`.
- `starter/kubernetes/deployment.yaml` — workload privilégié sans contrainte non-root.
- `practice/` — vos copies de travail.
- `solution/` — référence formateur (à inspecter uniquement après réussite du correcteur).
- `validation/verify.py` — correcteur local.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant TF as main.tf
    participant K8s as deployment.yaml
    participant T as trivy config
    Dev->>TF: SG non sécurisé (0.0.0.0/0)
    Dev->>K8s: conteneur privilégié
    TF->>T: scan
    K8s->>T: scan
    T-->>Dev: findings AVD (ingress ouvert, privilège)
    Dev->>TF: CIDR restreint
    Dev->>K8s: runAsNonRoot + caps retirées
    TF->>T: re-scan → propre
```

Les scanners statiques inspectent la configuration déclarée. Ils ne prouvent pas les permissions cloud effectives, l'accessibilité runtime, le comportement d'un contrôleur d'admission ni la dérive de configuration. Un scan ne remplace ni la revue de plan, ni les politiques cloud, ni la gestion de posture runtime.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Copier l'IaC de départ dans `practice/` et scanner la baseline

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles :** `labs/L02-03-iac-security/practice/terraform/main.tf` et `practice/kubernetes/deployment.yaml` (à créer depuis `starter/`).

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L02-03 2>/dev/null || git switch practice/L02-03   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes"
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


Créez `practice/terraform/main.tf` — copiez ce code (volontairement non sécurisé — vous l'analysez puis le corrigez) :

```hcl
terraform {
  required_version = ">= 1.5.0"
}

# Intentionally insecure training fixture. Never apply this configuration.
resource "aws_security_group" "training_api" {
  name        = "securebank-training-api"
  description = "Intentionally insecure local scanning fixture"
  vpc_id      = "vpc-00000000"

  ingress {
    description = "SSH exposed to the internet (training anti-pattern)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform/main.tf"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform/main.tf")
```

Créez `practice/kubernetes/deployment.yaml` — copiez ce code (conteneur privilégié — vous le corrigez en Tâche 3) :

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: securebank-training-api
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels:
      app: securebank-training-api
  template:
    metadata:
      labels:
        app: securebank-training-api
    spec:
      containers:
        - name: api
          image: securebank-api:training
          securityContext:
            privileged: true
            allowPrivilegeEscalation: true
            runAsUser: 0
          ports:
            - name: http
              containerPort: 8080
```

```bash
code "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes/deployment.yaml"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/kubernetes/deployment.yaml")
```

<details>
<summary>⚡ **Raccourci** — copier les fixtures prêtes à l'emploi au lieu de coller</summary>

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/starter/terraform" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"/
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/starter/kubernetes" "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"/
```

</details>

```bash
trivy config --format table "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"
```

**Explication :**
- Créez une branche de travail et le répertoire `practice`.
- Copiez les deux arbres starter pour préserver les fixtures originales.
- `trivy config` analyse les fichiers IaC du répertoire et affiche les résultats sous forme de tableau.

### Tâche 2 — Corriger `practice/terraform/main.tf`

- **Fichier cible :** `labs/L02-03-iac-security/practice/terraform/main.tf` (à modifier).
- **Objectif :** remplacer l'ingress `0.0.0.0/0` par un CIDR privé étroit (par exemple `10.20.0.0/16`) et s'assurer que `terraform fmt -check -recursive` et `terraform validate` réussissent.

La règle doit limiter les sources réseau au besoin métier réel. N'utilisez pas un CIDR large uniquement pour faire disparaître une erreur de connectivité.

### Tâche 3 — Corriger `practice/kubernetes/deployment.yaml`

- **Fichier cible :** `labs/L02-03-iac-security/practice/kubernetes/deployment.yaml` (à modifier).
- **Objectif :** définir `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, supprimer toutes les capacités (`drop: ["ALL"])), retirer `privileged: true` et définir `resources.requests` et `resources.limits`.

<details>
<summary>💡 Astuce — valider Terraform localement sans credentials cloud</summary>

Exécutez `terraform -chdir=`labs/L02-03-iac-security/practice/terraform` init -backend=false` avant `terraform validate`. Aucun compte cloud n'est nécessaire. N'exécutez pas `terraform apply` sur une infrastructure réelle pour cet atelier.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. `terraform validate` réussit : pourquoi cela ne prouve-t-il pas que la configuration est sécurisée ?
2. Quel champ `securityContext` du pod empêche un processus compromis de s'exécuter en root ?

Lancez le correcteur, la validation Terraform et le rescan Trivy sur `practice/` :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/validation/verify.py" --target practice   | tee "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/validation-evidence.txt"
terraform -chdir="$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/terraform" fmt -check -recursive
trivy config --format table "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice"
```

**Explication :**
- Le correcteur vérifie les propriétés attendues dans les fichiers.
- `fmt -check -recursive` vérifie le formatage sans modifier les fichiers.
- `trivy config` relance le scan après remédiation.

Sortie attendue du correcteur :

```text
[PASS] Task 1 — Terraform main.tf removes 0.0.0.0/0 public ingress
[PASS] Task 2 — Kubernetes Deployment enforces runAsNonRoot & no privilege escalation
[PASS] Task 2 — Kubernetes Deployment enforces readOnlyRootFilesystem & resource limits
LAB SCORE: 3/3 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Copiez vos fichiers corrigés pour les préserver :**

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice" /tmp/iac-broken
```

**Étape 2 — Réintroduisez une faiblesse à la fois dans la copie :**

```bash
# Break A — rétablir un CIDR ouvert au monde :
sed -i 's#10.20.0.0/16#0.0.0.0/0#' /tmp/iac-broken/terraform/main.tf

# Break B — redonner des privilèges élevés au pod :
sed -i 's/privileged: false/privileged: true/; s/runAsNonRoot: true/runAsNonRoot: false/' /tmp/iac-broken/kubernetes/deployment.yaml
```

**Étape 3 — Rescannez la copie cassée :**

```bash
trivy config --format table /tmp/iac-broken; echo "exit=$?"
```

**Résultat attendu :** des résultats HIGH/CRITICAL réapparaissent (ingress public AVD-*, conteneur privilégié KSV-*). La couverture des règles varie selon la version. Si aucune règle du scanner ne détecte une condition, documentez cette lacune et ajoutez une assertion statique. Ne prétendez jamais qu'une détection a eu lieu sans preuve dans le rapport.

## 11. FIX — Diagnostic et remédiation

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Restaurez chaque contrôle** — copiez votre `practice/` corrigé vers `/tmp/iac-broken/` (ou corrigez la copie sur place) :

```bash
cp -r "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/practice/"* /tmp/iac-broken/
```

**Étape 2 — Rescannez et comparez avant/après :**

```bash
trivy config --format table /tmp/iac-broken   # attendu : 0 HIGH/CRITICAL
python3 "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/validation/verify.py" --target practice
```

Conservez les rapports de la version défectueuse et de la version corrigée.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi Terraform validate n'est pas une validation de sécurité, pourquoi un scan statique ne peut pas prouver l'exposition runtime, comment les contrôles d'admission complètent le scan du dépôt et comment les exceptions peuvent éviter de supprimer des résultats sans rapport.

## 13. CHALLENGE — Ingénierie autonome

Concevez une règle réseau Terraform et un workload Kubernetes sécurisés pour un nouveau service. Déclarez la frontière de confiance, le besoin d'ingress, l'identité, le contexte runtime, les limites de ressources et les preuves exigées avant le déploiement. Ajoutez des tests positifs et négatifs.

## 14. SOLUTION — Implémentation de référence

Les fichiers Terraform et Kubernetes de référence formateur se trouvent sous `solution/`. Terminez le challenge indépendamment avant de les consulter.

## 15. CLEANUP — Nettoyage

Aucune ressource cloud n'est créée. Supprimez les fichiers générés et l'état local :

```bash
rm -rf reports "$(git rev-parse --show-toplevel)/labs/L02-03-iac-security/solution/terraform/.terraform"
```

Ne supprimez pas les preuves assainies à remettre.

## 16. Liste de contrôle des preuves

- [ ] Version Trivy et métadonnées de la base.
- [ ] Rapports de scan starter et corrigé.
- [ ] Formatage et validation Terraform.
- [ ] Revue du security context Kubernetes.
- [ ] Preuves BREAK/FIX et lacunes de couverture du scanner.
- [ ] Nettoyage vérifié.

## 17. Dépannage

| Symptôme | Cause probable | Réponse |
|---|---|---|
| Aucun résultat | Couverture de règle ou parseur différent | Inspecter les types de fichiers pris en charge ; utiliser des assertions statiques |
| Validation Terraform échoue | Providers non initialisés ou syntaxe invalide | Initialiser avec backend désactivé ; examiner les diagnostics |
| Avertissement de schéma Kubernetes | Version API/champ incompatible | Vérifier le schéma API |
| Scan échoue | Problème DB/réseau | Utiliser une base approuvée et consigner sa provenance |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L02-03/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant identifie l'IaC non sécurisée, corrige les contrôles, valide les résultats du scanner et les assertions indépendantes, puis explique les limites du scan statique.
