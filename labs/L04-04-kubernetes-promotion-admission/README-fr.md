# L04-04 — Promotion Kubernetes, admission et application du moindre privilège

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (Kind admission/RBAC réussi ; intégration des effets PostgreSQL→Kubernetes en validation ; VM propre non exécutée) · Avancé · 90–120 minutes, à mesurer

## 1. Scénario métier

SecureBank promeut un artefact conteneur signé dans Kubernetes. Un contrôleur ne doit pas modifier directement les workloads. Une demande de promotion obsolète ne doit pas écraser un état plus récent. Enfin, un utilisateur ne doit pas pouvoir contourner le receiver de promotion pour modifier un Deployment protégé.

> 🚀 **Projet de release — Phase 4/5 — Confiance de la chaîne d'approvisionnement.** Les preuves cryptographiques ne servent à rien si n'importe quelle identité peut déployer n'importe quel artefact. Sur kind v1.30, démontrez que seule l'identité dédiée au receiver de release peut écrire un Deployment lié à un digest immuable et protégé par un fencing token monotone. Les tags mutables, tokens périmés et opérations de scale doivent être refusés. **Entrée :** toutes les preuves de la Phase 4. **Livrables :** deployment-probe.yaml et matrice allow/deny réelle. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Déployer le CRD PromotionRequest Data2AI, les permissions RBAC du contrôleur/receiver et les ValidatingAdmissionPolicies dans un cluster Kind jetable. Prouver que seul le receiver dédié peut appliquer un Deployment correctement lié et épinglé par digest, et que les écritures invalides ou non autorisées sont rejetées.

> 📦 **Livrables attendus :**
> - practice/deployment-probe.yaml — Deployment épinglé par digest et protégé par fencing ;
> - practice/validation-evidence.txt — sortie du correcteur local ;
> - preuves live allow/deny — receiver, writer direct et scale ;
> - preuves d'intégration PostgreSQL/Kubernetes lorsqu'elles sont exécutées.

> 🔗 **Dépendances :** L04-01 à L04-03 (digest d'artefact, signature et provenance). **Suite :** le modèle admission + fencing constitue la partie enforcement du parcours de promotion du capstone L05-02.

## 3. Objectifs pédagogiques

- Expliquer la frontière entre orchestration de promotion et exécution des effets.
- Appliquer le moindre privilège aux identités du contrôleur et du receiver.
- Valider le comportement du CRD et des politiques CEL sur un véritable serveur API Kubernetes.
- Imposer une identité d'artefact immuable et des fencing tokens strictement monotones.
- Démontrer pourquoi le sous-resource scale nécessite une autorisation explicite.
- Capturer les preuves d'admission allow/deny et vérifier le nettoyage.

## 4. Architecture et frontières de confiance

~~~mermaid
flowchart LR
  PR[PromotionRequest] --> CTRL[Contrôleur de promotion]
  CTRL --> DB[(Registre de fencing PostgreSQL)]
  CTRL --> RECV[Effect receiver]
  RECV --> API[Serveur API Kubernetes]
  API --> VAP[ValidatingAdmissionPolicy]
  VAP --> DEP[Deployment]
  USER[Writer direct] --> API
  VAP -. refus .-> USER
~~~

Le contrôleur dispose uniquement de permissions de lecture sur les Deployments. Le receiver peut lire, créer et patcher des Deployments, mais ne peut ni les mettre à jour via update, ni les supprimer, ni patcher le sous-resource scale, ni lire les Secrets, ni créer des Pods.

PostgreSQL reste la source de vérité du fencing. La politique d'admission impose l'identité de la requête et la monotonie des annotations à la frontière Kubernetes. CEL ne peut pas interroger directement le high-water mark PostgreSQL : les deux contrôles sont complémentaires.

## 5. Prérequis

- Notions des SBOM L04-01 et de l'identité/signature/provenance L04-02/L04-03.
- Bases de l'API Kubernetes, RBAC, CRD et CEL.
- Notions Docker et kubectl.
- Pour CI : runner GitHub Actions ; l'Academy provisionne Kind et PostgreSQL jetables.
- Pour un parcours local/VM : Docker fonctionnel, kind et kubectl.

### Installer kind 0.27.0 et kubectl sur Linux

~~~bash
# kind v0.27.0
curl -fsSLo /tmp/kind https://kind.sigs.k8s.io/dl/v0.27.0/kind-linux-amd64
sudo install -o root -g root -m 0755 /tmp/kind /usr/local/bin/kind

# kubectl récent ; >= 1.30 recommandé pour correspondre au cluster
curl -fsSLo /tmp/kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 /tmp/kubectl /usr/local/bin/kubectl

# Kubernetes 1.30 requis : ValidatingAdmissionPolicy y est stable
kind create cluster --name l04-04 --image kindest/node:v1.30.0
kubectl cluster-info --context kind-l04-04
~~~

**Explication :**
- `curl -fsSLo` télécharge le binaire ; `-f` échoue sur une réponse HTTP en erreur, `-sS` limite la sortie tout en conservant les erreurs, `-L` suit les redirections et `-o` choisit le fichier local.
- `install` copie le binaire dans le PATH avec propriétaire root et permissions 0755.
- `stable.txt` fournit la version stable de kubectl ; pour une reproduction stricte, consignez la version réellement installée.
- `kind create cluster` crée un cluster local jetable avec le nœud Kubernetes 1.30.0.
- `kubectl cluster-info` confirme que le client atteint le serveur API du contexte Kind.

> ⚠️ ValidatingAdmissionPolicy est stable à partir de Kubernetes 1.30. Une version antérieure ne valide pas ce laboratoire. Le statut CEL utilisé ici est status.typeChecking ; ne remplacez pas ce contrôle par un champ de condition apparu dans une version Kubernetes ultérieure.

## 6. Environnement de départ

Examinez les fichiers de référence avant de modifier quoi que ce soit :

- k8s/module-04/namespace.yaml — namespace, labels de sélection admission et Pod Security Standards ;
- k8s/module-04/promotionrequest-crd.yaml — CRD PromotionRequest, validations immuables et schéma ;
- k8s/module-04/promotion-controller-rbac.yaml — ServiceAccounts, Roles et RoleBindings ;
- k8s/module-04/deployment-fencing-admission.yaml — politiques CEL et bindings d'admission ;
- scripts/module-04/kubernetes_deployment_applier.py — application idempotente des Deployments ;
- scripts/module-04/postgres_effect_receiver.py — receiver d'effets avec verrouillage PostgreSQL ;
- .github/workflows/module04-kind-integration.yml — test réel d'admission/RBAC sur Kind ;
- .github/workflows/module04-postgres-kind-effect.yml — intégration PostgreSQL 16 et API Kubernetes 1.30.

## 7. LEARN — Invariants de sécurité

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Op as Opérateur
    participant PR as Demande de promotion
    participant K as Admission K8s
    participant Sig as Contrôle signature
    participant D as Déploiement
    Op->>PR: promeut l'artefact (uid + fencing token)
    PR->>K: admet le pod spec
    K->>Sig: digest épinglé ? provenance vérifiée ?
    alt vérifié
        Sig-->>K: autorise
        K->>D: rollout
    else non vérifié
        Sig-->>K: refuse
        K-->>Op: admission rejetée
    end
```

Référence : [documentation Kubernetes Validating Admission Policy](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/). VAP est stable dans Kubernetes 1.30. Le workflow attend le statut de vérification de types CEL de la version 1.30 et n'utilise pas des champs de condition introduits dans des versions ultérieures.

Les invariants à démontrer :

1. Seul le receiver dédié aux effets de promotion peut modifier les Deployments protégés.
2. Chaque image des conteneurs applicatifs et init containers est épinglée par digest SHA-256.
3. Au moins une image de conteneur applicatif correspond au digest de l'artefact promu.
4. L'identité de requête, la clé d'idempotence, le hash de requête et le fencing token sont présents.
5. Les fencing tokens ne diminuent jamais.
6. Le scale est refusé via le sous-resource protégé.
7. Le high-water mark PostgreSQL reste autoritaire ; l'admission CEL ne remplace pas le fencing en base.

### RBAC et admission : deux contrôles différents

- **RBAC** décide si une identité peut appeler une opération Kubernetes sur une ressource.
- **VAP** valide le contenu et l'identité de la requête lorsqu'elle atteint le serveur API.
- Pour démontrer le refus VAP, le test direct-writer reçoit volontairement les permissions RBAC suffisantes pour atteindre l'admission. Si RBAC bloque avant VAP, le test ne prouve pas le fonctionnement de la politique d'admission.
- Le contrôleur ne doit pas avoir de permission d'écriture sur Deployment.
- Le receiver dispose de create/patch/get sur Deployment, mais pas de update/delete, scale, Secrets ou Pods.

> 📝 **Variante du support :** le challenge du support utilise Kyverno pour l'admission. Cet atelier implémente les mêmes contrôles de base avec la politique CEL native ValidatingAdmissionPolicy (GA en Kubernetes 1.30), sans moteur de politiques supplémentaire. Kyverno reste une alternative lorsque l'on a besoin, par exemple, de vérification de signatures d'images, de mutations ou de scans en arrière-plan dépassant l'expressivité de CEL.

### Comprendre les six annotations de promotion

Le préfixe commun est `supplychain.data2ai.io/` :

| Annotation | Rôle |
|---|---|
| promotion-request-uid | Identifiant de la demande de promotion |
| resource | Ressource logique concernée |
| idempotency-key | Clé empêchant la répétition d'un effet distinct |
| request-sha256 | Hash SHA-256 de la requête normalisée |
| fencing-token | Numéro de séquence monotone associé à la ressource |
| artifact-digest | Digest SHA-256 de l'artefact promu |

Le digest de l'image applicative doit finir par `@sha256:` suivi exactement de la valeur de artifact-digest. Un tag tel que latest ne constitue pas une identité immuable.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Initialiser practice/ et appliquer CRD, RBAC et politiques CEL

Depuis la racine du dépôt :

~~~bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
git checkout main && git pull   # synchronise le contenu du cours à jour
git switch -c practice/L04-04 2>/dev/null || git switch practice/L04-04   # crée ou reprend votre branche
git merge main --no-edit   # y reporte les derniers correctifs
mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice"

kubectl apply -f k8s/module-04/namespace.yaml
kubectl apply -f k8s/module-04/promotionrequest-crd.yaml
kubectl apply -f k8s/module-04/promotion-controller-rbac.yaml
kubectl apply -f k8s/module-04/deployment-fencing-admission.yaml
~~~

**Explication :**
- La branche isole les changements de l'apprenant.
- Le namespace porte le label qui sélectionne les ressources soumises au fencing et les labels Pod Security restricted.
- Le CRD définit PromotionRequest, ses champs obligatoires, son statut et les règles CEL d'immutabilité.
- Le manifeste RBAC crée les identités controller et effect receiver et leurs permissions distinctes.
- Le manifeste d'admission installe les deux ValidatingAdmissionPolicies et leurs bindings : protection des Deployments et refus du scale.

Attendez l'établissement du CRD et la compilation CEL avant d'envoyer des requêtes. Sur Kubernetes 1.30, la vérification de types se trouve dans status.typeChecking.

~~~bash
kubectl wait --for=condition=Established --timeout=90s \
  crd/promotionrequests.supplychain.data2ai.io

for policy in data2ai-promotion-deployment-fence data2ai-deny-deployment-scale; do
  kubectl get validatingadmissionpolicy "$policy" -o yaml
done
~~~

Vérifiez que status.typeChecking est présent et que expressionWarnings est vide. Le workflow CI implémente une attente avec retries et échoue si la vérification CEL retourne des warnings ou ne se termine pas.

### Tâche 2 — Créer un Deployment fenced et épinglé par digest

- **Fichier cible à créer :** `labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml`
- **Namespace :** supply-chain-system.
- **Objectif :** créer un Deployment avec les six annotations supplychain.data2ai.io/* et une image épinglée par @sha256:.

Voici un manifeste de laboratoire cohérent avec les invariants CEL. Les valeurs sont synthétiques et réservées au cluster jetable :

~~~yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: promotion-admission-probe
  namespace: supply-chain-system
  annotations:
    supplychain.data2ai.io/promotion-request-uid: "11111111-1111-4111-8111-111111111111"
    supplychain.data2ai.io/resource: "securebank-api"
    supplychain.data2ai.io/idempotency-key: "kind-probe-create-001"
    supplychain.data2ai.io/request-sha256: "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    supplychain.data2ai.io/fencing-token: "7"
    supplychain.data2ai.io/artifact-digest: "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
spec:
  replicas: 0
  selector:
    matchLabels:
      app: promotion-admission-probe
  template:
    metadata:
      labels:
        app: promotion-admission-probe
    spec:
      containers:
        - name: app
          image: registry.example.invalid/securebank-api@sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
~~~

**Explication du manifeste :**
- apiVersion/kind identifient un Deployment apps/v1.
- metadata.name et metadata.namespace définissent son identité Kubernetes.
- les six annotations lient l'objet à une demande, une ressource, une clé idempotente, un hash de requête, un fencing token et un digest d'artefact.
- replicas: 0 évite de lancer le conteneur dans ce probe ; l'admission valide néanmoins le template du Pod.
- selector et template.labels doivent correspondre.
- l'image utilise un digest immuable qui doit être identique à l'annotation artifact-digest.
- le registre example.invalid est une valeur illustrative : ce manifeste de test ne doit pas être utilisé pour une application réelle.

Dans un environnement réel, remplacez les valeurs synthétiques par les valeurs issues de la demande de promotion et du digest validé en L04-01 à L04-03. Ne réutilisez pas les valeurs de démonstration en production.

<details>
<summary>⚡ **Raccourci** — écrire un probe valide sans éditeur (valeurs calculées pour vous)</summary>

```bash
DIGEST="$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
REQ_SHA="$(printf 'L04-04 promotion request %s' "$(date +%s)" | sha256sum | cut -d' ' -f1)"
cat > "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: securebank-api-probe
  namespace: supply-chain-system
  annotations:
    supplychain.data2ai.io/promotion-request-uid: "pr-$(date +%s)"
    supplychain.data2ai.io/resource: "securebank-api"
    supplychain.data2ai.io/idempotency-key: "idem-$(date +%s)"
    supplychain.data2ai.io/request-sha256: "sha256:$REQ_SHA"
    supplychain.data2ai.io/fencing-token: "1"
    supplychain.data2ai.io/artifact-digest: "sha256:$DIGEST"
spec:
  replicas: 0
  selector:
    matchLabels:
      app: promotion-admission-probe
  template:
    metadata:
      labels:
        app: promotion-admission-probe
    spec:
      containers:
        - name: api
          image: "securebank-api@sha256:$DIGEST"
          ports:
            - containerPort: 8080
EOF
```

</details>

```bash
code "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml"   # VS Code : relisez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml")
```

### Tâche 3 — Vérifier le manifeste localement avant l'application au cluster

Depuis la racine du dépôt :

~~~bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/validation-evidence.txt"
~~~

**Explication :**
- verify.py contrôle le manifeste fourni dans le répertoire practice.
- --target practice indique au correcteur d'examiner les livrables de l'apprenant.
- tee affiche la sortie et l'enregistre dans validation-evidence.txt.

<badge color="success">Sortie attendue</badge>

~~~text
[PASS] Task 1 — deployment-probe.yaml targets namespace supply-chain-system
[PASS] Task 2 — deployment-probe.yaml includes all 6 promotion fencing annotations
[PASS] Task 2 — deployment-probe.yaml pins container image by @sha256 digest
LAB SCORE: 3/3 PASS
~~~

Ce correcteur vérifie le fichier et ses propriétés statiques. Il ne remplace pas les tests live du serveur API Kubernetes.

### Tâche 4 — Exercer les décisions allow/deny sur le cluster réel

Attendez d'abord la fin de la vérification CEL, puis créez une identité direct-writer temporaire. Cette identité doit être autorisée par RBAC afin que la politique d'admission — et non RBAC — décide du sort de sa requête.

~~~bash
ns=supply-chain-system
rcv=system:serviceaccount:supply-chain-system:promotion-effect-receiver

kubectl get validatingadmissionpolicy data2ai-promotion-deployment-fence -o json | python3 -c '
import json,sys
tc=json.load(sys.stdin).get("status",{}).get("typeChecking")
assert tc is not None and not tc.get("expressionWarnings"), "type check pending or warnings"
print("PASS: CEL type checking complete, no warnings")
'

kubectl apply -f - <<'YAML'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: promotion-test-direct-writer
  namespace: supply-chain-system
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "create", "patch"]
  - apiGroups: ["apps"]
    resources: ["deployments/scale"]
    verbs: ["patch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: promotion-test-direct-writer
  namespace: supply-chain-system
subjects:
  - kind: User
    name: direct-writer
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: promotion-test-direct-writer
YAML

kubectl auth can-i create deployments --as=direct-writer -n "$ns"
kubectl apply -f "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" --as="$rcv"
~~~

**Résultats attendus :**
- le test can-i pour direct-writer répond yes : RBAC autorise le test à atteindre l'admission ;
- l'application par l'identité promotion-effect-receiver est autorisée si toutes les annotations, images et règles de fencing sont valides.

> 💡 **Astuce — apply peut répondre unchanged sans envoyer de requête d'admission**
>
> Si un second apply d'un objet identique affiche unchanged, aucun UPDATE n'a atteint le serveur API. Ce résultat ne prouve rien sur le traitement d'une mise à jour. Modifiez une valeur, par exemple le fencing-token, pour forcer une véritable requête avant d'interpréter le résultat.

Démontrez ensuite les refus et acceptations suivants. Utilisez une copie de travail et adaptez le token de départ si votre manifeste diffère :

~~~bash
# UPDATE par direct-writer : refusé par contrôle d'identité
sed 's/fencing-token: "7"/fencing-token: "8"/' \
  "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as=direct-writer

# UPDATE receiver avec token 7 vers 8 : accepté
sed 's/fencing-token: "7"/fencing-token: "8"/' \
  "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as="$rcv"

# Token 8 vers 3 : refusé, le fencing ne peut pas diminuer
sed 's/fencing-token: "7"/fencing-token: "3"/' \
  "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" \
  | kubectl apply -f - --as="$rcv"

# Scale : le writer direct a le droit RBAC, mais VAP doit refuser
kubectl scale deployment promotion-admission-probe --replicas=1 \
  -n "$ns" --as=direct-writer
~~~

**Interprétation :**
- l'identité direct-writer est rejetée par la politique de déploiement ;
- le receiver peut appliquer un token égal ou supérieur au token live ;
- un token inférieur est rejeté ;
- le scale est bloqué par la politique dédiée au sous-resource deployments/scale.

### Tâche 5 — Vérifier explicitement le moindre privilège RBAC

Les identités sont des ServiceAccounts distincts. Contrôlez les autorisations effectives :

~~~bash
ns=supply-chain-system
controller=system:serviceaccount:supply-chain-system:promotion-controller
receiver=system:serviceaccount:supply-chain-system:promotion-effect-receiver

# Contrôleur : lecture seulement sur Deployments
kubectl auth can-i get deployments --as="$controller" -n "$ns"
kubectl auth can-i list deployments --as="$controller" -n "$ns"
kubectl auth can-i create deployments --as="$controller" -n "$ns"
kubectl auth can-i patch deployments --as="$controller" -n "$ns"
kubectl auth can-i delete deployments --as="$controller" -n "$ns"

# Receiver : get/create/patch, sans update/delete/scale/Secrets/Pods
kubectl auth can-i get deployments --as="$receiver" -n "$ns"
kubectl auth can-i create deployments --as="$receiver" -n "$ns"
kubectl auth can-i patch deployments --as="$receiver" -n "$ns"
kubectl auth can-i update deployments --as="$receiver" -n "$ns"
kubectl auth can-i delete deployments --as="$receiver" -n "$ns"
kubectl auth can-i patch deployments --subresource=scale --as="$receiver" -n "$ns"
kubectl auth can-i get secrets --as="$receiver" -n "$ns"
kubectl auth can-i create pods --as="$receiver" -n "$ns"
~~~

Le profil attendu est le suivant :

| Identité | Action | Résultat |
|---|---|---|
| Controller | get/list Deployments | yes |
| Controller | create/patch/update/delete Deployments | no |
| Receiver | get/create/patch Deployments | yes |
| Receiver | update/delete Deployments | no |
| Receiver | patch deployments/scale | no |
| Receiver | get Secrets / create Pods | no |

Le workflow d'intégration teste également ces permissions et échoue si le résultat can-i ne correspond pas à la matrice.

### Nettoyage du parcours Kind local

~~~bash
kubectl delete deployment promotion-admission-probe -n supply-chain-system --ignore-not-found
kubectl delete rolebinding promotion-test-direct-writer -n supply-chain-system --ignore-not-found
kubectl delete role promotion-test-direct-writer -n supply-chain-system --ignore-not-found
kind delete cluster --name l04-04
~~~

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi le receiver reçoit-il create/patch sur deployments mais pas patch sur deployments/scale ? Quelle couche (RBAC ou VAP) bloque chaque opération ?
2. Qu'est-ce qui rend le fencing token monotone, et pourquoi ne doit-il jamais diminuer ?

## 9. VALIDATE — Preuves d'admission sur VM GitHub-hosted

Le workflow Kind dédié provisionne un cluster Kubernetes 1.30 jetable et exécute de véritables requêtes sur le serveur API.

Exécution réussie de référence documentée dans le guide anglais : [Run #47828759683](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47828759683).

Comportements d'acceptation observés dans cette exécution :
- la vérification CEL se termine sans avertissement d'expression pour les deux politiques ;
- l'identité direct-writer est bien celle utilisée pour l'impersonation et sa requête est refusée par l'admission ;
- les métadonnées d'identité manquantes sont refusées ;
- les tags d'image mutables sont refusés ;
- un digest d'artefact incohérent est refusé ;
- un fencing token inférieur est refusé ;
- un Deployment valide du receiver est accepté ;
- le scale du Deployment est refusé ;
- les contrôles RBAC positifs/négatifs du controller et du receiver réussissent ;
- le cluster Kind et les ressources temporaires sont nettoyés.

Ces preuves concernent le runner GitHub-hosted et l'exécution référencée ; elles ne constituent pas une validation de poste de travail propre.

## 10. Intégration des effets PostgreSQL vers Kubernetes

Un workflow GitHub-hosted distinct relie le fencing transactionnel PostgreSQL à la véritable API Kubernetes via le receiver d'effets :

- Workflow : [.github/workflows/module04-postgres-kind-effect.yml](../../.github/workflows/module04-postgres-kind-effect.yml)
- Validateur : scripts/module-04/validate_postgres_kubernetes_effect.py
- PostgreSQL 16 et serveur API Kubernetes 1.30 dans un cluster Kind jetable.

Rôles des composants :

1. **PostgresPromotionGateway** accepte la promotion et valide dans PostgreSQL le high-water mark de fencing, le reçu d'opération et l'événement outbox.
2. **PostgresEffectReceiver** verrouille la même ligne de fencing de ressource, vérifie la liaison de l'opération et enregistre un reçu d'effet.
3. **KubernetesDeploymentEffectApplier** applique le Deployment via un token ServiceAccount receiver de courte durée.

Le workflow teste notamment :
- une vraie base PostgreSQL 16 et une vraie API Kubernetes 1.30 ;
- la perte simulée de la réponse API après que la création du Deployment a été validée ;
- la récupération de l'issue ambiguë en relisant le Deployment live ;
- le rejeu exact d'un effet ;
- le rejet d'un token périmé avant le callback API ;
- un patch avec token plus récent en utilisant resourceVersion ;
- le nettoyage de la ressource Kubernetes.

Cette intégration comble un manque important : des tests unitaires/intégration PostgreSQL et des tests d'admission Kubernetes séparés ne prouvent pas, à eux seuls, le chemin effect receiver vers l'API. Le workflow doit réussir avant de déclarer complète la validation opérationnelle intégrée du Module 04.

> ⚠️ Le verrou PostgreSQL et l'appel Kubernetes forment une section critique bornée, pas une transaction distribuée. La base et le serveur API ne partagent pas de commit atomique. Le mécanisme doit gérer les réponses ambiguës, les relectures et les conflits sans réappliquer un effet différent sous le même token.

## 11. BREAK — Panne contrôlée

Dans une **copie jetable** du manifeste probe, cassez un invariant à la fois et envoyez la requête avec l'identité receiver. Chaque requête doit être refusée par VAP même si l'identité est correcte.

**Étape 1 — Copiez le manifeste probe dans un fichier jetable :**

~~~bash
ns=supply-chain-system
rcv=system:serviceaccount:supply-chain-system:promotion-effect-receiver
cp "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" /tmp/probe.yaml
~~~

**Étape 2 — Exécutez chaque panne contre le webhook d'admission :**

~~~bash
# Panne A — tag mutable au lieu d'un digest :
sed 's#@sha256:[a-f0-9]*#:latest#' /tmp/probe.yaml | kubectl apply -f - --as="$rcv"

# Panne B — annotations de fencing manquantes :
grep -v "supplychain.data2ai.io" /tmp/probe.yaml | kubectl apply -f - --as="$rcv"

# Panne C — digest d'artefact incohérent :
sed 's/928e3b6b[0-9a-f]*/ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff/' /tmp/probe.yaml \
  | kubectl apply -f - --as="$rcv"

# Panne D — identité direct-writer :
kubectl apply -f /tmp/probe.yaml --as=direct-writer
~~~

**Explication :**
- Panne A remplace l'image épinglée par un tag mutable latest.
- Panne B retire les annotations de promotion nécessaires.
- Panne C injecte une valeur de digest différente dans le manifeste de test ; adaptez le motif à la valeur synthétique réellement présente dans votre copie.
- Panne D utilise une identité autre que le receiver dédié.

**Résultat attendu :** refus d'admission pour chaque requête. Relevez le message exact retourné par VAP. Ne diminuez pas la sévérité de la politique pour faire passer une requête.

## 12. FIX — Diagnostic et remédiation

Utilisez systématiquement la séquence :

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Appliquez le probe intact avec l'identité receiver — il doit être accepté :**

```bash
rcv=system:serviceaccount:supply-chain-system:promotion-effect-receiver
kubectl apply -f "$(git rev-parse --show-toplevel)/labs/L04-04-kubernetes-promotion-admission/practice/deployment-probe.yaml" --as=$rcv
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


**Attendu :** le Deployment est créé — identité correcte et tous les invariants satisfaits.

**Étape 2 — Contrastez les types de refus** (la compétence de diagnostic) : un refus RBAC signifie que la requête n'atteint jamais l'admission ; un refus VAP renvoie un `message:` de politique. Comparez le texte d'erreur de l'apply direct-writer (Panne D) avec un apply receiver sur un invariant cassé (Pannes A–C) — ils échouent à des couches différentes.

Le workflow doit distinguer un refus RBAC d'un refus par politique d'admission. Un test qui échoue avant d'atteindre VAP ne prouve pas que l'admission a fonctionné.

| Symptôme | Preuve | Cause probable | Correction |
|---|---|---|---|
| VAP inconnue | Version serveur et ressource API | Kubernetes antérieur à 1.30 | Créer le cluster avec kindest/node:v1.30.0 |
| CEL type checking absent | status.typeChecking | Compilation non terminée ou mauvaise version API | Attendre avec retry ; inspecter le statut de la politique |
| Receiver refusé | Identité, annotations et message VAP | Mauvais ServiceAccount ou champ manquant | Utiliser l'identité exacte et fournir les six annotations |
| Direct writer refusé par RBAC | kubectl auth can-i | Le test n'atteint pas l'admission | Accorder uniquement les droits temporaires nécessaires au test, sans lui donner l'identité receiver |
| Apply répond unchanged | Sortie kubectl | Aucun UPDATE transmis | Modifier un champ pour forcer une requête réelle |
| Token périmé accepté par la base | High-water mark et reçu PostgreSQL | Vérification de fencing absente ou mauvaise ligne verrouillée | Corriger le verrouillage et le contrôle transactionnel ; ne pas compter sur CEL |
| Rejeu ambigu | Journal receiver et état live du Deployment | Réponse API perdue après commit | Relire l'état live et n'accepter qu'une correspondance exacte de l'effet |

## 13. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi :

- le contrôleur ne doit pas recevoir de permissions d'écriture sur Deployment ;
- une permission patch sur une ressource parente ne suffit pas à exprimer une politique complète des sous-resources ;
- CEL VAP ne peut pas consulter le high-water mark de fencing PostgreSQL ;
- le receiver doit sérialiser l'accès au fence en base et récupérer les résultats API ambigus ;
- l'admission Kubernetes ne fournit pas une transaction distribuée avec PostgreSQL.

Distinguez l'autorisation Kubernetes, l'admission de la requête, la cohérence transactionnelle PostgreSQL et l'application effective du Deployment. Ces contrôles ne sont pas interchangeables.

## 14. CHALLENGE — Ingénierie autonome

Ajoutez une validation pour un contexte de sécurité du workload ou une annotation de provenance obligatoire.

Votre challenge doit :
- ajouter un contrôle CEL explicite ;
- fournir au moins un test API positif et un test négatif ;
- prouver que seule l'identité attendue peut passer ;
- documenter l'impact de compatibilité ;
- conserver les preuves de la politique et des requêtes ;
- vérifier que le nouveau contrôle ne contourne pas le fencing existant.

Comparez les limites de CEL ValidatingAdmissionPolicy avec Kyverno, notamment pour la vérification de signature, les mutations et les scans en arrière-plan.

## 15. SOLUTION — Implémentation de référence

Les manifests de référence se trouvent dans k8s/module-04/ et les adaptateurs dans scripts/module-04/. Le workflow Kind et le workflow PostgreSQL/Kind montrent les tests d'intégration.

L'implémentation complète est du matériel de référence formateur. Réalisez le challenge avant de consulter le corrigé. Ne remplacez pas les contrôles de moindre privilège par une identité administrateur pour simplifier les tests.

## 16. CLEANUP — Nettoyage

Le workflow supprime le Deployment probe, le Role/RoleBinding temporaire et le cluster Kind. Vérifiez qu'aucun cluster ou objet de test ne subsiste.

~~~bash
kubectl delete deployment promotion-admission-probe -n supply-chain-system --ignore-not-found
kubectl delete rolebinding promotion-test-direct-writer -n supply-chain-system --ignore-not-found
kubectl delete role promotion-test-direct-writer -n supply-chain-system --ignore-not-found
kind delete cluster --name l04-04
kind get clusters
git status --short
~~~

Pour le parcours PostgreSQL/Kind, vérifiez également la suppression du Deployment d'intégration, la suppression du cluster et l'absence de volumes ou processus temporaires. Ne conservez pas de token receiver ou de kubeconfig éphémère dans les preuves.

## 17. Liste de contrôle des preuves

- [ ] Version du serveur API Kubernetes consignée.
- [ ] CRD établi et vérification de types CEL réussie.
- [ ] Writer direct rejeté par admission, après autorisation RBAC de test.
- [ ] Deployment receiver valide accepté.
- [ ] Métadonnées manquantes, image mutable et digest incohérent rejetés.
- [ ] Fencing token inférieur rejeté.
- [ ] Requête scale rejetée.
- [ ] Contrôles de moindre privilège controller/receiver réussis.
- [ ] Intégration PostgreSQL/Kind exécutée et résultats consignés lorsqu'elle est dans le périmètre.
- [ ] Cluster et ressources temporaires supprimés.
- [ ] Preuves assainies et hachées.

## 18. Validation sur VM réelle — CI GitHub-hosted et postes propres

### G2 — Runtime GitHub-hosted

Utilisez le workflow Academy Quality ou le workflow d'intégration du module référencé dans docs/lab-catalogue.md. Consignez le run exact, le SHA du commit, l'image runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage.

Traitez ce résultat comme une preuve d'exécution GitHub-hosted uniquement.

### G3 — Matrice de postes propres : NON EXÉCUTÉE

Exécutez le parcours complet depuis :
- un snapshot Ubuntu 24.04 propre ;
- un snapshot Windows 11 + WSL2 + Docker Desktop propre.

Restaurez le snapshot initial entre les profils. Exécutez les services et commandes réels du laboratoire, la panne contrôlée et sa récupération. Vérifiez le réseau hôte/conteneur, les permissions et la suppression de tous les conteneurs, volumes, processus, credentials et ressources cloud créés par l'atelier.

Capturez OS/build, architecture, ID de snapshot, commit exact, versions outils, résultats des commandes et preuves SHA-256, en réutilisant les helpers L00-01 lorsque c'est pertinent.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez les comportements spécifiques non pris en charge comme limitations explicites ; ne déclarez pas le gate multiplateforme PASS sans preuves ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, le statut reste BUILDING.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH devsecops, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit 9320386.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans ~/evidence/L04-04/run-log.txt sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste BUILDING jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'apprenant prouve la frontière d'admission du serveur API Kubernetes sur un cluster jetable réel, explique la garantie distincte du fencing en base, démontre tous les cas négatifs requis et remet des preuves de workflow assainies.
