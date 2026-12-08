# L02-02 — Durcir le conteneur SecureBank

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · **Niveau :** Praticien · **Durée cible :** 150 minutes

## 1. Scénario métier

L'image de l'API SecureBank utilise une image de base trop large, une identité privilégiée et des outils de build inutiles. Un conteneur exécuté en root avec un système de fichiers modifiable augmente le rayon d'impact de toute vulnérabilité applicative.

> 🚀 **Projet de release — Phase 2/5 — Build et durcissement.** Le scan a révélé une image volumineuse qui s'exécute en root. Reconstruisez-la selon le principe du moindre privilège : cet exercice produit l'artefact de release lui-même. **Entrée :** scan Trivy L02-01. **Livrable :** `securebank-api:hardened-ci` (UID 10001, lecture seule, image de base épinglée par digest), exportée vers `reports/securebank-image.tar` pour toute la phase 4. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Inspecter et durcir le Dockerfile de départ. Construire une image d'exécution non-root, réduire la surface d'attaque et valider le fonctionnement avec des paramètres d'exécution restreints.

> 📦 **Livrables attendus :** `practice/Dockerfile` (durci, base épinglée par digest), `practice/app.py`, `practice/validation-evidence.txt` (correcteur), ainsi que les preuves runtime : `uid=10001`, rootfs en lecture seule et endpoint `/health` opérationnel.

> 🔗 **Dépendance :** L02-01 (scan d'image). **Suite :** cette image devient `securebank-api:hardened-ci`, utilisée par L04-01 SBOM, L04-02 signature, L04-04 admission et L05-02 capstone.

## 3. Objectifs pédagogiques

- Identifier les risques du Dockerfile et des couches d'image.
- Appliquer les builds multi-stage lorsqu'ils sont utiles.
- Définir un UID/GID dédié non-root.
- Minimiser les paquets et les chemins modifiables.
- Valider le comportement à l'exécution, et pas uniquement la syntaxe du Dockerfile.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Source[Code source applicatif] --> Builder[Étape de build]
  Builder --> Artifact[Artefact applicatif]
  Runtime[Image de base runtime minimale] --> Final[Image finale]
  Artifact --> Final
  Final --> Scan[Scan Trivy]
  Final --> Run[Exécution restreinte]
  Run --> Test[Tests santé et identité]
```

Les options runtime (`--read-only`, `--cap-drop`, utilisateur non-root) constituent la frontière d'application des contrôles. Le Dockerfile exprime une intention de moindre privilège ; l'exécution réelle en apporte la preuve.

## 5. Prérequis

Docker Engine, Trivy épinglé selon la chaîne d'outils du cours (voir L02-01), Python 3.12 et L02-01 terminé.

## 6. Environnement de départ

- `starter/Dockerfile` — image volontairement trop large (root, base slim avec extras).
- `starter/app.py` — serveur HTTP minimal exposant `/health`.
- `broken/Dockerfile.root` — fixture de régression avec utilisateur root pour BREAK.
- `solution/Dockerfile` — référence formateur (ne pas inspecter avant réussite du correcteur).
- `practice/` — votre répertoire de travail.
- `validation/verify.py` — correcteur local.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant Reg as Registre
    participant DF as Dockerfile
    participant Img as Image
    participant T as Trivy
    Dev->>Reg: docker pull python:3.12-slim
    Reg-->>Dev: digest sha256:…
    Dev->>DF: épingle FROM @sha256 + USER non-root
    DF->>Img: docker build
    Img->>T: re-scan
    T-->>Dev: moins de findings + base reproductible
```

Utilisez des images de base minimales et maintenues, l'épinglage par digest, les builds multi-stage, les utilisateurs non-root, les chemins modifiables explicitement déclarés et les health checks. Gardez les secrets hors des arguments de build, variables d'environnement et couches d'image.

Le mode non-root ne suffit pas à lui seul : examinez aussi les capacités Linux, seccomp/AppArmor, l'exposition réseau, les montages modifiables et la surface d'attaque du noyau.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Copier les fichiers de départ dans `practice/` et épingler l'image de base par digest

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L02-02-container-hardening/practice/Dockerfile` (à créer et modifier).

1. **Créer votre branche et copier les fichiers de départ.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L02-02 2>/dev/null || git switch practice/L02-02   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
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


   Créez `practice/Dockerfile` — copiez ce code :

   ```dockerfile
   FROM python:3.12-slim
   WORKDIR /app
   COPY app.py /app/app.py
   EXPOSE 8080
   CMD ["python", "/app/app.py"]
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile")
   ```

   Créez `practice/app.py` — copiez ce code :

   ```python
   from http.server import BaseHTTPRequestHandler, HTTPServer

   class Handler(BaseHTTPRequestHandler):
       def do_GET(self):
           if self.path != "/health":
               self.send_error(404)
               return
           body = b'{"status":"ok"}'
           self.send_response(200)
           self.send_header("Content-Type", "application/json")
           self.send_header("Content-Length", str(len(body)))
           self.end_headers()
           self.wfile.write(body)

       def log_message(self, fmt, *args):
           # Keep the training service's access logs free of request content.
           return

   if __name__ == "__main__":
       HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py")
   ```

   <details>
   <summary>⚡ **Raccourci** — copier les fichiers prêts à l'emploi au lieu de coller</summary>

   ```bash
   cp "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"
   cp "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter/app.py" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/app.py"
   ```

   </details>

2. **Télécharger `python:3.12-slim`, inspecter son digest immuable et modifier la première ligne de `practice/Dockerfile`.**

   ```bash
   docker pull python:3.12-slim
   docker inspect --format='{{index .RepoDigests 0}}' python:3.12-slim
   ```

   Remplacez ensuite la première ligne par `FROM python:3.12-slim@sha256:<digest>`, avec la valeur réellement retournée.

   **Explication :**
   - `docker pull` récupère l'image de base.
   - `docker inspect` lit ses métadonnées locales.
   - `RepoDigests[0]` extrait la référence immuable du registre.
   - Un tag peut être déplacé vers un autre contenu ; le digest identifie le contenu exact.

   <details>
   <summary>⚡ **Raccourci** — générer le `practice/Dockerfile` durci complet (digest épinglé + non-root + healthcheck, couvre les Tâches 1 à 3)</summary>

   ```bash
   DIGEST="$(docker inspect --format='{{index .RepoDigests 0}}' python:3.12-slim | cut -d@ -f2)"
   sed "s|@sha256:[a-f0-9]*|@${DIGEST}|" \
     "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/solution/Dockerfile" \
     > "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"
   cat "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile"   # vérifiez que le digest épinglé correspond au pull ci-dessus
   ```

   Passez ensuite directement au bloc build/run de la Tâche 3.

   </details>

### Tâche 2 — Configurer l'UID/GID non-root (`10001:10001`) et la propriété explicite

- **Fichier cible :** `labs/L02-02-container-hardening/practice/Dockerfile` (à modifier).
- **Objectif :** ajouter `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1`, `COPY --chown=10001:10001 app.py /app/app.py` et `USER 10001:10001`.

**Rôle des instructions :**
- `PYTHONDONTWRITEBYTECODE=1` évite la création de fichiers bytecode Python.
- `PYTHONUNBUFFERED=1` transmet immédiatement la sortie standard/erreur, utile pour les journaux de conteneur.
- `COPY --chown=10001:10001` attribue explicitement le fichier à l'identité runtime.
- `USER 10001:10001` exécute le processus avec cet UID/GID au lieu de root.

### Tâche 3 — Ajouter `HEALTHCHECK`, `ENTRYPOINT`, construire et exécuter avec des restrictions runtime

- **Fichier cible :** `labs/L02-02-container-hardening/practice/Dockerfile` (à modifier).

1. Ajoutez un `HEALTHCHECK` qui teste `http://127.0.0.1:8080/health` et remplacez `CMD` par :

   ```dockerfile
   ENTRYPOINT ["python", "/app/app.py"]
   ```

   Le health check doit signaler l'état de l'application ; l'ENTRYPOINT définit le processus principal du conteneur.

2. **Construire et tester le Dockerfile `practice/` avec des options runtime restrictives.**

   ```bash
   docker build -t securebank-api:practice -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
   docker image inspect securebank-api:practice --format '{{.Config.User}}'
   docker run --rm -d --name sb-practice --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m --cap-drop ALL --security-opt no-new-privileges:true -p 127.0.0.1:8080:8080 securebank-api:practice
   for i in $(seq 1 15); do curl -sf http://127.0.0.1:8080/health && break; sleep 1; done   # docker-proxy réinitialise la connexion tant que python n'a pas bind — on retente
   docker inspect --format 'health={{.State.Health.Status}}' sb-practice
   docker stop sb-practice
   ```

   **Explication :**
   - `docker build` construit l'image locale à partir du Dockerfile et du contexte indiqués.
   - `docker image inspect` vérifie l'identité configurée dans l'image.
   - `docker run -d` démarre en arrière-plan ; `--rm` supprime le conteneur après son arrêt.
   - `--read-only` rend le système de fichiers racine non modifiable.
   - `--tmpfs /tmp:rw,noexec,nosuid,size=16m` fournit un espace temporaire limité, modifiable mais non exécutable et sans bit setuid.
   - `--cap-drop ALL` retire toutes les capacités Linux supplémentaires.
   - `no-new-privileges:true` empêche l'acquisition de privilèges supplémentaires.
   - `-p 127.0.0.1:8080:8080` publie le port uniquement sur loopback.
   - `curl --fail` vérifie que l'endpoint répond avec un code HTTP de succès.
   - `docker stop` arrête le conteneur de test.

<details>
<summary>💡 Astuce — tester la régression dans `broken/`</summary>

Pour tester la régression root dans BREAK, construisez `labs/L02-02-container-hardening/broken/Dockerfile.root`, puis vérifiez `docker image inspect ... --format '{{.Config.User}}'`.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant la correction :**

1. Pourquoi `USER 10001` ne suffit-il pas sans `--read-only` et `--cap-drop` à l'exécution ?
2. Qu'empêche l'épinglage `@sha256:` que le tag `3.12-slim` ne garantit pas ?

Lancez le correcteur sur votre `practice/Dockerfile`. N'inspectez pas `solution/Dockerfile` avant la réussite :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/validation-evidence.txt"
```

Sortie attendue :

```text
[PASS] Task 1 — Base image pinned by @sha256 digest
[PASS] Task 2 — Non-root USER configured
[PASS] Task 2 — COPY sets explicit non-root ownership (--chown)
[PASS] Task 3 — HEALTHCHECK instruction defined
[PASS] Task 3 — No embedded secret ENV/ARG values
LAB SCORE: 5/5 PASS
```

## 10. BREAK — Panne contrôlée

**Étape 1 — Construisez la variante volontairement affaiblie :**

```bash
docker build -t securebank-api:root-regression \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken/Dockerfile.root" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken" 2>/dev/null || \
  docker build -t securebank-api:root-regression \
  -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/broken/Dockerfile.root" \
  "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/starter"
docker image inspect securebank-api:root-regression --format 'User={{.Config.User}}'
```

**Résultat attendu :** `User=` vide (valeur par défaut : root).

**Étape 2 — Réintroduisez une faiblesse à la fois dans votre `practice/Dockerfile`** : supprimez `USER`, ajoutez une capacité large ou un paquet inutile, puis capturez le contrôle du correcteur qui détecte chaque régression.

## 11. FIX — Diagnostic et remédiation

**SYMPTÔME → PREUVE → DIAGNOSTIC → CAUSE RACINE → CORRECTION → VALIDATION → PRÉVENTION**

**Étape 1 — Restaurez les paramètres durcis** dans `practice/Dockerfile` (réajoutez `USER`/`chown`/pin de digest — contenu de la tâche 2), en expliquant la propriété restaurée par chaque changement.

**Étape 2 — Rebuildez et prouvez que le comportement fonctionnel reste correct :**

```bash
docker build -t securebank-api:practice -f "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice/Dockerfile" "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/practice"
docker image inspect securebank-api:practice --format 'User={{.Config.User}}'   # attendu : 10001:10001
docker run --rm --read-only --cap-drop ALL securebank-api:practice id 2>/dev/null || \
  docker run --rm --read-only --cap-drop ALL --entrypoint /bin/sh securebank-api:practice -c id
python3 "$(git rev-parse --show-toplevel)/labs/L02-02-container-hardening/validation/verify.py" --target practice
```

Le résultat `id` permet de contrôler l'identité du processus ; le correcteur vérifie les propriétés attendues du Dockerfile.

## 12. EXPLAIN — Raisonnement d'ingénierie

Discutez l'épinglage par digest par rapport aux tags, la cadence de mise à jour des images de base, les compromis des builds multi-stage, l'identité non-root, le système de fichiers en lecture seule par rapport aux données persistantes, et la nécessité de contrôles statiques et runtime.

## 13. CHALLENGE — Ingénierie autonome

Durcissez un deuxième service local : non-root, aucun secret intégré, système de fichiers racine en lecture seule, capacités supprimées sauf justification, health check, identité d'image reproductible et politique de mise à jour documentée.

Remettez le Dockerfile, le digest, le rapport de scan et les preuves runtime.

## 14. SOLUTION — Implémentation de référence

Le Dockerfile de référence et sa justification sont maintenus séparément par le formateur.

## 15. CLEANUP — Nettoyage

Arrêtez le conteneur (`docker stop sb-practice`), puis exécutez :

```bash
docker image rm securebank-api:practice securebank-api:root-regression securebank-api:starter 2>/dev/null || true
```

La commande supprime les images locales de l'exercice. `|| true` permet de poursuivre si l'une d'elles n'existe déjà plus.

## 16. Liste de contrôle des preuves

- [ ] Analyse des risques du starter et Dockerfile durci.
- [ ] Identité runtime non-root.
- [ ] Exécution en lecture seule et validation santé.
- [ ] Digest de l'image et rapport Trivy.
- [ ] Preuves BREAK/FIX et nettoyage.

## 17. Dépannage

| Symptôme | Cause probable | Réponse |
|---|---|---|
| Permission refusée | L'application écrit dans un chemin appartenant à root | Identifier le chemin exact et utiliser un montage modifiable dédié |
| Health check en échec | Mauvais port/chemin ou application pas encore prête | Inspecter le processus et les journaux sans exposer de secrets |
| Erreur read-only | L'application écrit hors tmpfs/volume | Déclarer explicitement et limiter les chemins d'écriture |
| Build non reproductible | Tag mutable ou dépendance non épinglée | Épingler les entrées et enregistrer la provenance |

## 18. Validation sur VM réelle — GitHub-hosted et profils de postes propres

**G2 — Environnement hébergé GitHub :** utilisez le workflow Academy Quality ou le workflow d'intégration du module pertinent, référencé depuis `docs/lab-catalogue.md`. Enregistrez l'exécution exacte, le SHA du commit, l'image du runner, les versions des outils, les exécutions positives/négatives, l'état opérationnel et les preuves de nettoyage. Ce résultat constitue uniquement une preuve d'exécution GitHub-hosted.

**G3 — Matrice de postes propres : NON EXÉCUTÉE.** Exécutez le parcours apprenant complet depuis un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop propre. Restaurez la base entre les profils. Lancez les services et commandes réels de l'atelier, exécutez la panne contrôlée et la récupération, vérifiez le réseau hôte/conteneur et les permissions, puis confirmez que tous les conteneurs, volumes, processus, identifiants et ressources cloud créés par l'atelier ont été supprimés.

Collectez le système/build, l'architecture, l'identifiant du snapshot, le commit exact, les versions des outils, les résultats des commandes et les preuves SHA-256 avec les utilitaires L00-01 lorsque cela s'applique.

Un runner GitHub-hosted ne remplace aucun des deux snapshots propres. Documentez toute limitation spécifique à une plateforme sans la généraliser ; ne déclarez pas la validation multiplateforme PASS sans preuve ou exception approuvée. Tant que les deux profils et le nettoyage opérationnel ne sont pas validés, conservez le statut **BUILDING**.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 5/5 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L02-02/run-log.txt` sur l'hôte de laboratoire. Attention : il s'agit d'une VM persistante, pas d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'image finale s'exécute en non-root avec des paramètres runtime restrictifs, réussit la validation fonctionnelle de santé et possède une justification de durcissement appuyée par des preuves.
