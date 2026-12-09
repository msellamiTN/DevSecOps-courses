# L03-03 — Tests dynamiques de sécurité applicative avec OWASP ZAP (DAST)

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · Praticien · 120 minutes

## 1. Scénario métier

SecureBank a besoin de retours de sécurité à l'exécution sur son API de transactions avant la release. Les tests doivent être isolés, autorisés et reproductibles.

> 🚀 **Projet de release — Phase 3/5 — Tests de sécurité applicative.** Les contrôles statiques ne voient pas tous les comportements à l'exécution : lancez un véritable scan passif ZAP baseline contre le serveur vulnérable en fonctionnement, ajoutez les en-têtes de sécurité et l'échappement, puis retestez. **Entrée :** `fixtures/server.py`. **Livrables :** `practice/server.py` durci et les scans ZAP avant/après — les preuves DAST requises par le capstone. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Démarrer l'API locale volontairement vulnérable, lancer une baseline ZAP passive et un scan ZAP actif contrôlé, interpréter les alertes, appliquer les corrections, répéter les deux scans, puis prouver le retest et le nettoyage.

> 📦 **Livrables attendus :**
> - `practice/server.py` — serveur corrigé ;
> - `practice/zap-before.json` et `practice/zap-after.json` — preuves de la baseline passive ;
> - `practice/zap-active-before.json` et `practice/zap-active-after.json` — preuves du scan actif ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

> 🔗 **Dépendance :** L02-01 (discipline d'épinglage des images). **Suite :** cette boucle de scan passif est le même modèle que celui exécuté par le capstone L05-02 sur sa cible éphémère.

## 3. Objectifs pédagogiques

- Expliquer la couverture du DAST et les limites d'un scan passif.
- Isoler une cible vulnérable sur l'interface loopback.
- Exécuter une baseline ZAP passive et un scan actif contrôlé épinglés ; distinguer leur couverture et interpréter les alertes.
- Corriger un problème d'en-têtes de réponse et vérifier le changement en sécurité.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  App[API SecureBank vulnérable :8088] -->|loopback uniquement| ZAP[Scan passif baseline OWASP ZAP]
  ZAP --> Report[Rapport JSON / HTML]
  Report --> Gate[Politique de findings]
  Gate -->|bloquer / examiner| Dev[Remédiation]
  Dev --> App
```

La seule cible autorisée est l'application SecureBank locale et jetable. ZAP et l'application doivent partager un chemin réseau contrôlé. Aucun endpoint public, client ou de production n'est autorisé.

## 5. Prérequis

- Python 3.12 ou supérieur.
- Docker Engine ou Docker Desktop.
- Digest de l'image stable ZAP épinglé et documenté ci-dessous.
- curl.
- Autorisation de publier le port localhost 8088.

Le scan actif est autorisé uniquement contre cette fixture locale jetable ; ne scannez jamais de système externe, client ou de production.

Vérifiez les outils et le port avant de démarrer :

```bash
python3 --version
docker --version
curl --version
```

## 6. Environnement de départ

- `app/vulnerable_server.py` : API volontairement vulnérable, liée à `127.0.0.1:8088`.
- Créez un répertoire local `reports/`.
- L'application est une fixture synthétique de formation, et ne doit jamais être utilisée comme modèle de production.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant Dev as Apprenant
    participant Z as OWASP ZAP
    participant App as App en cours :8088
    participant R as Rapport d'alertes
    Dev->>Z: zap-baseline.py (passif)
    Z->>App: spider + analyse passive
    App-->>Z: réponses HTTP (en-têtes, cookies, contenu)
    Dev->>Z: zap-full-scan.py (actif, fixture autorisée uniquement)
    Z->>App: payloads de test contrôlés
    App-->>Z: réponses aux tests
    Z-->>R: findings passifs / actifs séparés
    R-->>Dev: valider → corriger → retester
```

Le DAST observe une application en fonctionnement depuis l'extérieur. La baseline passive détecte certains problèmes de réponse et de configuration ; le scan actif envoie des payloads de test et peut identifier des comportements exploitables, comme un XSS réfléchi. Aucun des deux scans ne prouve l'absence de vulnérabilités et ils ne remplacent ni la revue de code, ni le SAST, ni la SCA, ni les validations manuelles.

**Modes de scan :**

- **Passif (utilisé dans cet atelier) :** observe les requêtes et réponses échangées et signale certaines configurations ou en-têtes manquants sans envoyer de payloads d'attaque.
- **Actif :** envoie des payloads de test susceptibles de déclencher des comportements d'attaque. Il exige une autorisation explicite et une cible jetable contrôlée.

> **Modes de scan de cet atelier :** la baseline passive requise (`zap-baseline.py`) examine les réponses découvertes sans envoyer de payloads d'attaque. Le scan actif (`zap-full-scan.py`) est un exercice distinct, explicitement autorisé contre cette fixture localhost jetable ; il envoie des payloads de test et peut modifier l'état de l'application. Conservez ses rapports séparément des rapports passifs et ne l'exécutez jamais contre une cible de production, client ou tierce.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Copier le serveur cible dans `practice/server.py` et lancer le scan ZAP baseline

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L03-03-dast-zap/practice/server.py` (à créer).

1. **Créer une branche, les répertoires de travail et copier le serveur vulnérable.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L03-03 2>/dev/null || git switch practice/L03-03   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice" reports
   cp "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/app/vulnerable_server.py" "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py"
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
   - `mkdir -p` crée le répertoire de pratique et le répertoire local des rapports.
   - `cp` copie le serveur vulnérable de référence vers le fichier que vous allez corriger. La fixture originale reste inchangée.

2. **Démarrer le serveur et vérifier l'endpoint de santé.**

   ```bash
   python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py" &
   curl -i http://127.0.0.1:8088/health
   ```

   **Explication :**
   - `python3 .../server.py` démarre l'application.
   - Le caractère `&` place le processus en arrière-plan dans le shell.
   - `curl -i` envoie une requête HTTP et affiche le statut ainsi que les en-têtes.
   - L'adresse `127.0.0.1` garantit que le test vise l'interface loopback locale.

3. **Lancer le scan ZAP passif baseline épinglé sur l'endpoint de profil.**

   Sous Linux, utilisez la commande suivante. Le chemin racine `/` retourne HTTP 404 ; scanner uniquement l'hôte sans chemin n'exerce donc que les pages d'erreur. La comparaison avant/après doit viser la réponse `200 OK` de `/profile`. Les rapports sont enregistrés dans `practice/` pour regrouper les livrables.

   ```bash
   docker pull ghcr.io/zaproxy/zaproxy:stable
   ZAP_IMG="$(docker inspect --format='{{index .RepoDigests 0}}' ghcr.io/zaproxy/zaproxy:stable)"   # tag mutable → digest immuable (discipline d'épinglage de L02-01)
   docker run --rm --network host -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
     "$ZAP_IMG" \
     zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-before.json -I
   ```

   **Explication commande par commande :**
   - `docker pull` télécharge l'image ZAP identifiée par un digest immuable, et non par un tag mutable.
   - `docker run --rm` lance le conteneur de scan et le supprime à la fin.
   - `--network host` permet au conteneur ZAP d'accéder au serveur local via le réseau hôte sous Linux.
   - `-v "$PWD/reports:/zap/wrk:rw"` monte le répertoire local `reports` dans le répertoire de travail ZAP, avec lecture/écriture.
   - `zap-baseline.py` lance le scan passif baseline.
   - `-t` définit l'URL cible précise.
   - `-J zap-before.json` demande un rapport JSON nommé `zap-before.json`.
   - `-I` permet de traiter les alertes informatives selon le comportement du script baseline.

   Résultats attendus : des alertes `WARN-NEW` peuvent signaler l'absence de CSP, de `X-Content-Type-Options` et de protection anti-clickjacking. La baseline passive ne prouve ni ne réfute le XSS réfléchi. Vérifiez manuellement la réflexion vulnérable avec curl, puis utilisez le scan actif distinct ci-dessous pour tester le XSS.

4. **Vérifier manuellement la réflexion XSS.**

   Un scan passif n'attaque pas l'application. La balise `<script>` non échappée doit donc être observée avec curl :

   ```bash
   curl -sG --data-urlencode 'name=<script>alert(1)</script>' \\
     http://127.0.0.1:8088/profile
   ```

   **Résultat attendu :** la sortie vulnérable contient l'élément `<script>` brut, non échappé. Cette vérification manuelle complète le rapport passif ; elle ne transforme pas le scan en scan actif.

   **Scan actif — état vulnérable (à exécuter avant la tâche 2) :**

   ```bash
   docker run --rm --network host \\
     -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \\
     "$ZAP_IMG" \\
     zap-full-scan.py \\
     -t "http://127.0.0.1:8088/profile?name=test" \\
     -J zap-active-before.json \\
     -r zap-active-before.html
   ```

   Examinez `zap-active-before.json` pour la règle XSS réfléchi (généralement plugin ID `40012`). La détection dépend de la politique de scan, de la découverte des paramètres et de la couverture des règles ; l'absence d'alerte ne prouve pas que le code est sûr. Conservez le rapport actif séparément du rapport de baseline passive.

   **Docker Desktop :** utilisez un réseau Docker isolé ou une passerelle hôte documentée tout en conservant la restriction de la cible liée à loopback. Ne publiez pas le serveur sur une interface réseau publique pour faciliter le scan.

### Tâche 2 — Corriger le XSS réfléchi et les en-têtes de sécurité manquants dans `practice/server.py`

- **Fichier cible :** `labs/L03-03-dast-zap/practice/server.py` (à modifier).

**Objectifs de correction :**

1. Conserver la liaison locale `HTTPServer(("127.0.0.1", 8088), Handler)`.
2. Échapper le paramètre `name` avec `html.escape(name, quote=True)`.
3. Ajouter les en-têtes `X-Content-Type-Options: nosniff` et `X-Frame-Options: DENY` (ou une politique `Content-Security-Policy`) avant l'appel à `self.end_headers()`.
4. Redémarrer `practice/server.py`, vérifier l'échappement et les en-têtes avec curl, puis relancer la baseline passive pour produire `zap-after.json` et le scan actif pour produire `zap-active-after.json`.

Exemple de contrôle des en-têtes :

```bash
curl -i "http://127.0.0.1:8088/profile?name=test"
```

**Explication :** `-i` affiche les en-têtes HTTP de la réponse et permet de vérifier la présence des contrôles de sécurité ajoutés.

<details>
<summary>💡 Astuce — vérifier les en-têtes sans ZAP</summary>

`curl -sI "http://127.0.0.1:8088/profile?name=alice"` affiche rapidement les en-têtes de réponse. Vérifiez que `X-Content-Type-Options` et `X-Frame-Options` sont présents. `-I` demande uniquement les en-têtes.

</details>

**Retest passif après remédiation :**

```bash
docker run --rm --network host \\
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \\
  "$ZAP_IMG" \\
  zap-baseline.py \\
  -t "http://127.0.0.1:8088/profile?name=test" \\
  -J zap-after.json -I
```

**Retest actif après remédiation (même cible locale autorisée et même mode de scan) :**

```bash
docker run --rm --network host \\
  -v "$PWD/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \\
  "$ZAP_IMG" \\
  zap-full-scan.py \\
  -t "http://127.0.0.1:8088/profile?name=test" \\
  -J zap-active-after.json \\
  -r zap-active-after.html
```

Comparez `zap-before.json` à `zap-after.json` pour les findings passifs, et `zap-active-before.json` à `zap-active-after.json` pour les findings actifs. Le résultat attendu est que l'alerte XSS réfléchi (si confirmée avant correction) ne soit plus présente après l'encodage contextuel, et que les alertes relatives aux deux en-têtes corrigés disparaissent. Analysez les alertes résiduelles ; un rapport propre ne constitue pas une preuve de sécurité.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Pourquoi la cible du scan doit-elle être `/profile?name=test` plutôt que simplement `/` ?
2. Un scan passif retourne zéro alerte : qu'est-ce que cela ne prouve **pas** au sujet de l'application ?

Lancez le correcteur local sur `practice/server.py` :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/validation-evidence.txt"
```

**Explication :**
- `verify.py` vérifie le code et les propriétés attendues du serveur.
- `--target practice` sélectionne votre implémentation.
- `tee` affiche et enregistre la sortie dans le fichier de preuves.

<badge color="success">Sortie attendue</badge>

```text
[PASS] Task 1 — practice/server.py compiles and stays bound to 127.0.0.1
[PASS] Task 2 — practice/server.py escapes reflected input with html.escape
[PASS] Task 2 — practice/server.py sends baseline security headers
LAB SCORE: 3/3 PASS
```

Capturez également :
- le digest et la version de l'image ZAP ;
- l'URL cible ;
- l'heure UTC du scan ;
- les rapports avant et après ;
- la décision de politique ;
- le hash SHA-256 des preuves.

Confirmez que seule la fixture locale a été contactée.

## 10. BREAK — Panne contrôlée

**Étape 1 — Lancez le serveur vulnérable de référence et confirmez le XSS réfléchi :**

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/app/vulnerable_server.py" &
sleep 1
curl -s "http://127.0.0.1:8088/profile?name=<script>alert(1)</script>" | grep -o "<script>alert"
```

**Étape 2 — Lancez la baseline ZAP contre lui, puis arrêtez le serveur :**

```bash
docker run --rm --network host -v "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-before.json 2>&1 | tail -4
kill %1 2>/dev/null
```

**Explication :**
- Le serveur vulnérable de référence est démarré en arrière-plan.
- `sleep 1` laisse le temps au serveur de démarrer.
- `curl -s` envoie la requête contenant une balise script de test ; `grep -o` n'affiche que le motif recherché.
- Le conteneur ZAP monte le répertoire de pratique dans `/zap/wrk`, lance la baseline et affiche les quatre dernières lignes.
- `kill %1` tente d'arrêter le processus placé en arrière-plan par le shell.

**Résultat attendu :** la balise `<script>` non échappée est réfléchie ; la baseline passive rapporte les alertes d'en-têtes applicables. Le scan actif, exécuté comme étape distincte et autorisée ci-dessus, peut signaler le XSS réfléchi (règle 40012). Ne modifiez pas la frontière de la cible : la fixture doit rester liée à loopback uniquement.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Corrigez `practice/server.py`** — inspectez la réponse exacte et les preuves d'alerte, identifiez les contrôles manquants (en-têtes + `html.escape`).

**Étape 2 — Redémarrez le serveur corrigé en arrière-plan détaché et vérifiez l'échappement + les en-têtes :**

```bash
nohup python3 "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice/server.py" >/tmp/zap-server.log 2>&1 &
sleep 1
curl -s "http://127.0.0.1:8088/profile?name=<script>alert(1)</script>" | grep -o "alert(1)"
curl -si http://127.0.0.1:8088/profile?name=test | grep -iE "x-content-type|content-security"
```

**Étape 3 — Relancez la baseline ZAP et comparez avant/après :**

```bash
docker run --rm --network host -v "$(git rev-parse --show-toplevel)/labs/L03-03-dast-zap/practice:/zap/wrk:rw" \
  "$ZAP_IMG" \
  zap-baseline.py -t "http://127.0.0.1:8088/profile?name=test" -J zap-after.json 2>&1 | tail -4
```

**Explication :**
- `nohup` permet au serveur de continuer à fonctionner après la fermeture du terminal ; la sortie est redirigée vers `/tmp/zap-server.log`.
- La première commande curl vérifie le traitement de l'entrée XSS de test. La valeur doit être échappée dans la réponse.
- La deuxième commande vérifie les en-têtes de sécurité ; `grep -iE` recherche plusieurs noms d'en-têtes sans tenir compte de la casse.
- La dernière commande relance le scan baseline et écrit le rapport après correction.

Comparez séparément les rapports passifs avant/après et les rapports actifs avant/après. Confirmez que l'alerte XSS (40012), si présente avant correction, est absente après correction ; vérifiez la disparition des alertes d'en-têtes corrigées et analysez les findings résiduels. Confirmez que le serveur reste lié uniquement à loopback.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez :
- pourquoi un scan passif n'est pas exhaustif ;
- pourquoi une alerte doit être validée dans le contexte de l'application ;
- pourquoi un rapport propre ne constitue pas une preuve de sécurité ;
- pourquoi l'isolation réseau diffère entre Docker Engine sous Linux et Docker Desktop.

Distinguez la visibilité du scanner, la couverture des endpoints, les comportements testés et les risques qui nécessitent une revue manuelle.

## 13. CHALLENGE — Ingénierie autonome

Produisez un rapport de retest contenant :
- le digest de l'image du scanner ;
- la cible exacte ;
- la date et l'heure du test ;
- les findings avant et après ;
- le commit de remédiation ;
- les hashes des rapports ;
- les findings résiduels et leur justification ;
- une preuve explicite qu'aucune cible externe n'a été scannée.

Ne lancez pas de test hors du périmètre autorisé.

## 14. SOLUTION — Implémentation de référence

L'application de référence vulnérable est `app/vulnerable_server.py`. La correction formateur ajoute des en-têtes de sécurité appropriés et un encodage de sortie adapté au contexte. Les apprenants doivent terminer le challenge indépendant avant de consulter la correction.

## 15. CLEANUP — Nettoyage

- Arrêtez l'API avec Ctrl+C ou arrêtez le processus correspondant.
- Supprimez le conteneur ZAP (les commandes `docker run --rm` le suppriment automatiquement à la fin).
- Supprimez les rapports temporaires après assainissement des preuves.
- Confirmez que le port 8088 n'est plus en écoute.

Exemples de vérification :

```bash
docker ps
curl --max-time 2 -i http://127.0.0.1:8088/health
```

Une connexion refusée après l'arrêt du serveur est attendue. Ne laissez pas le serveur vulnérable actif.

## 16. Liste de contrôle des preuves

- [ ] Commit exact, OS/build et versions Docker/ZAP consignés.
- [ ] Adresse de liaison de l'application vérifiée : 127.0.0.1.
- [ ] Digest de l'image ZAP et URL cible enregistrés.
- [ ] Rapport du scan passif et décision de politique capturés.
- [ ] Panne contrôlée, remédiation et retest documentés.
- [ ] Aucune cible externe scannée.
- [ ] Arrêt du port/serveur et nettoyage du conteneur vérifiés ; preuves hachées.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| ZAP ne peut pas joindre la cible | Journaux du conteneur et sortie curl | Incompatibilité réseau loopback entre hôte et Docker Desktop | Utiliser un réseau isolé ou une passerelle hôte documentée et tester l'accessibilité |
| Port 8088 occupé | Liste des processus en écoute | Ancien processus serveur encore actif | Arrêter l'ancien processus ; ne jamais publier le serveur sur une interface publique |
| Rapport vide | Journaux ZAP et état de santé de la cible | Mauvais chemin cible ou application pas encore prête | Vérifier `/health` avant le scan et cibler l'endpoint `/profile` |
| Finding de risque élevé inattendu | Preuve d'alerte et JSON de politique | Comportement réel de la fixture ou changement du scanner | Valider manuellement ; ne pas affaiblir la politique sans justification |
| `no space left on device` / `curl: (23)` pendant `docker pull` | `df -h /`, `docker system df` | Disque de la VM saturé par les images/couches accumulées (ZAP ≈ 2 Go) | `rm -rf ~/.cache/pip` + `docker system prune -f` + `sudo apt-get clean` ; encore court → `docker image prune -a -f` (les stacks actifs sont épargnés) ; encore court → `sudo lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv && sudo resize2fs …` si `sudo vgs` montre `VFree` ; ne jamais ajouter `--volumes` (préserve les données Vault/Postgres) |

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop.**

Exécutez le parcours apprenant complet sur les deux snapshots et prouvez :
- la liaison loopback uniquement ;
- l'accessibilité réseau depuis Docker Desktop ;
- le scan passif ;
- les résultats positifs/négatifs du finding gate ;
- la remédiation et le retest ;
- le nettoyage du port et des conteneurs ;
- les preuves hachées.

Ne revendiquez pas la couverture Windows/WSL2 sur la base d'un runner Windows qui n'a pas exécuté WSL2 et Docker Desktop.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L03-03/run-log.txt` sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

Les scans passif et actif sont correctement limités à la fixture locale autorisée, les findings sont interprétés et corrigés, les deux retests sont reproductibles, aucune cible externe n'a été touchée et le nettoyage est vérifié.
