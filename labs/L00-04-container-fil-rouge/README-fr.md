# L00-04 — L'application fil-rouge dans un conteneur non-root

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

> **Statut :** VALIDÉ — VM GitHub Ubuntu 24.04 (G2) + WS-WIN11-HYPERV-VAGRANT (5/5) · **Niveau :** Fondations · **Durée :** 90 minutes

## 1. Scénario métier

Le candidat de release de SecureBank vivra ou mourra dans des conteneurs — votre premier artefact pratique est donc l'application fil-rouge du cours (`d2-app`) exécutée dans un conteneur *sans root*, le même minimum que l'image durcie `securebank-api` devra atteindre au module 02.

> 🚀 **Projet de release — Phase 0/5 — Fondations.** Poste de travail éprouvé, dépôt sécurisé — exécutez maintenant le premier conteneur de l'application correctement pour que les phases suivantes héritent des bons défauts. **Entrée :** `starter/app.py` + Dockerfile non sécurisé. **Livrables :** image non-root + `run-evidence.txt` — le motif que L02-02 durcit davantage. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Conteneuriser l'application fil-rouge, l'exécuter en utilisateur non-root, prouver que l'endpoint répond et nettoyer — en capturant chaque étape comme preuve.

> 📦 **Livrables attendus :** `practice/Dockerfile` (non-root, healthcheck), `practice/run-evidence.txt` (build → run → uid → health → rm).

> **Dépend de :** L00-01 (Docker). Alimente : L02-02 applique exactement ce motif à la vraie image SecureBank.

## 3. Objectifs pédagogiques

- Écrire un Dockerfile minimal pour une application de service (base épinglée, USER, EXPOSE, HEALTHCHECK).
- Exécuter un conteneur et vérifier son identité à l'exécution avec `docker exec id`.
- Prouver que le service répond sur `/health` et que le conteneur rapporte `healthy`.
- Nettoyer chaque exécution (`docker rm -f`) — l'hygiène d'état fait partie du contrôle.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  App[starter/app.py<br/>HTTP :8080 /health] --> DF[Dockerfile:<br/>base + USER + EXPOSE + HEALTHCHECK]
  DF --> Build[docker build -t d2-app]
  Build --> Run[docker run -d -p 8080]
  Run --> Id[docker exec id<br/>uid!=0]
  Run --> Curl[curl /health → ok]
  Run --> Rm[docker rm -f]
```

L'identité par défaut d'un conteneur est root — la frontière de confiance est de savoir si votre image la déclasse *explicitement* avant le démarrage du processus.

## 5. Prérequis

Docker Engine + CLI fonctionnels (L00-01). Récupérez `python:3.12-slim` une fois pour la base.

## 6. Environnement de départ

- `starter/app.py` : serveur HTTP ~25 lignes exposant `/` et `/health` sur :8080.
- `starter/Dockerfile` : fonctionne mais s'exécute en root sans healthcheck — à vous de le corriger.
- `solution/` : Dockerfile durci + exemple de run-evidence.

## 7. LEARN — Contexte

`USER` n'est pas un durcissement optionnel : un processus root dans un conteneur qui s'échappe obtient des capacités équivalentes à root sur l'interface noyau de l'hôte. `HEALTHCHECK` rend « est-il vivant » observable par le moteur, pas seulement par vous. Épingler la base par digest (L02-02 le fait complètement) garantit que la base auditée est celle exécutée.

> **Variante deck (atelier 00.3) :** « Application fil rouge en conteneur » (1,5 h) — `d2-app`/`d2-notes` est le pendant fil-rouge de SecureBank ; le contrôle non-root du deck est `docker rm -f d2-app` + `id`.

## 8. BUILD — Tâches pas à pas

**Passerelle d'accès Docker — à exécuter en premier.** Chaque tâche appelle le démon Docker ; un `permission denied` sur `docker ps` bloque tout le lab. En cas d'échec :

```bash
docker ps    # doit répondre SANS sudo — permission denied ? exécutez le bloc ci-dessous
sudo groupadd -f docker
sudo usermod -aG docker "$USER"
sudo service docker restart
newgrp docker    # recharge le groupe dans CE shell — ou déconnexion/reconnexion
```

### Tâche 1 — Préparer l'application et le Dockerfile

- **Répertoire de travail :** `labs/L00-04-container-fil-rouge/practice`
- **Fichiers cibles :** `practice/Dockerfile`, `practice/app.py`

```bash
R="$(git rev-parse --show-toplevel)"   # ancre : fonctionne depuis n'importe quel dossier du dépôt
git checkout -B practice/L00-04        # -B réinitialise si la branche existe déjà
cp "$R/labs/L00-04-container-fil-rouge/starter/app.py" \
   "$R/labs/L00-04-container-fil-rouge/starter/Dockerfile" \
   "$R/labs/L00-04-container-fil-rouge/practice/"
```

### Tâche 2 — Durcir le Dockerfile : non-root, EXPOSE, HEALTHCHECK

- **Fichier cible :** `practice/Dockerfile`

Ajoutez un utilisateur dédié (`useradd -u 10001`), `USER 10001`, `EXPOSE 8080` et un `HEALTHCHECK` interrogeant `/health`. Épinglez éventuellement la base par digest (voir L02-02 pour la procédure d'épinglage).

??? tip "Pourquoi un UID numérique ?"
    Kubernetes `runAsNonRoot` vérifie un UID *numérique*. `USER app` (un nom) ne satisfait pas les politiques d'admission ; `USER 10001` oui.

### Tâche 3 — Build, run, prouver identité + santé

- **Fichier cible :** `practice/run-evidence.txt`

```bash
cd "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice"
docker build -t d2-app:local .
docker run -d --name d2-app -p 8080:8080 d2-app:local
{ docker exec d2-app id; curl -s http://127.0.0.1:8080/health; echo;
  docker inspect -f '{{.State.Health.Status}}' d2-app; } | tee run-evidence.txt
```

Attendu : `uid=10001` — pas `uid=0` — et `{"status":"ok"}` / `healthy`.

### Tâche 4 — Nettoyer et le capturer

- **Fichier cible :** `practice/run-evidence.txt`

```bash
(set -x; docker rm -f d2-app) 2>&1 | tee -a "$(git rev-parse --show-toplevel)/labs/L00-04-container-fil-rouge/practice/run-evidence.txt"
```

??? tip "Pourquoi `set -x` ?"
    `docker rm` n'affiche que le nom du conteneur — la *commande* n'atteint jamais le fichier de preuve. `set -x` fait écho à chaque commande (`+ docker rm -f d2-app`), ce dont un relecteur a besoin pour rejouer l'exécution.

## 9. VALIDATE — Auto-contrôle automatisé

```bash
R="$(git rev-parse --show-toplevel)"
python3 "$R/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$R/labs/L00-04-container-fil-rouge/practice" \
  | tee "$R/labs/L00-04-container-fil-rouge/practice/validation-evidence.txt"
```

Attendu : `LAB SCORE: 5/5 PASS` **une fois les tâches 1–4 terminées**.

**Contrôle de connaissances** avant de lancer :
1. Pourquoi l'UID doit-il être numérique pour que K8s `runAsNonRoot` l'accepte ?
2. Que change HEALTHCHECK opérationnellement par rapport à un curl manuel ?

## 10. BREAK — Échec contrôlé

```bash
R="$(git rev-parse --show-toplevel)"
# Revenez au Dockerfile de départ (root, sans healthcheck) :
cp "$R/labs/L00-04-container-fil-rouge/starter/Dockerfile" "$R/labs/L00-04-container-fil-rouge/practice/Dockerfile"
python3 "$R/labs/L00-04-container-fil-rouge/validation/verify.py" --target "$R/labs/L00-04-container-fil-rouge/practice"   # attendu : FAIL tâche 2
# Et observez le symptôme à l'exécution :
docker build -t d2-app:bad "$R/labs/L00-04-container-fil-rouge/starter" && docker run --rm d2-app:bad id   # uid=0(root)
```

## 11. FIX — Diagnostic et remédiation

Restaurez votre Dockerfile durci, rebuild, relancez les commandes de preuve, confirmez 5/5. Le symptôme à reconnaître : `docker exec <c> id` qui renvoie `uid=0`.

## 12. EXPLAIN — Raisonnement ingénierie

Soyez prêt à défendre : pourquoi « ça marche » n'est-il pas une preuve de conteneur sécurisé ? Quelles lignes de votre Dockerfile correspondent à quelles garanties du runtime ?

## 13. CHALLENGE — Ingénierie autonome

Relancez l'image durcie avec des drapeaux de défense en profondeur : `--read-only --cap-drop ALL --security-opt no-new-privileges` — et notez lesquels l'atelier L02-02 rend obligatoires.

## 14. SOLUTION — Implémentation de référence

`solution/Dockerfile` utilise la même base épinglée par digest que la solution L02-02 ; `solution/run-evidence.txt` montre les lignes marqueurs auxquelles le correcteur correspond.

## 15. CLEANUP

```bash
docker rm -f d2-app 2>/dev/null; docker rmi d2-app:local d2-app:bad 2>/dev/null || true
```

## 16. Checklist de preuves

- [ ] `practice/Dockerfile` — USER non-root, EXPOSE, HEALTHCHECK
- [ ] `practice/run-evidence.txt` — uid≠0, endpoint sain, `docker rm`
- [ ] `practice/validation-evidence.txt` — `LAB SCORE: 5/5 PASS`

## 17. Dépannage

- *HEALTHCHECK reste `starting`* : laissez quelques secondes ou ajoutez `--start-period` ; vérifiez aussi que l'app écoute sur `0.0.0.0`, pas `127.0.0.1`.
- *`id` affiche root* : la ligne `USER` doit venir après tout `RUN` nécessitant root, et avant `CMD`.

## 18. Validation sur VM

**Preuve d'exécution hébergée GitHub :** [Run #2 — validation L00-04](https://github.com/msellamiTN/DevSecOps-courses/actions/runs/47934924578) — PASS sur `ubuntu-24.04`. Le run prouve : le starter s'exécute en root, la solution en UID 10001, `/health` renvoie `{"status":"ok"}`, Docker rapporte `healthy`, rootfs en lecture seule/drop de capabilities/no-new-privileges actifs, nettoyage réussi, et le correcteur accepte la pratique durcie 5/5 tout en rejetant le starter non sécurisé (1/5).

**Exécution enregistrée — 2026-12-07 (WS-WIN11-HYPERV-VAGRANT) : PASS — correcteur 5/5 PASS sur commit `47f652b`.** Hôte M2i formateur, invité `devsec` (Ubuntu 24.04, docker.io Engine 29.1.3). Parcours apprenant complet dans l'invité : build Dockerfile (`python:3.12-slim`, `USER 10001`, HEALTHCHECK), preuve runtime non-root, endpoint `/health`, capture nettoyage `(set -x; docker rm -f)`. Défauts de première exécution trouvés+corrigés : la preuve de la tâche 4 exigeait le texte littéral de `docker rm` (motif `set -x` ajouté) ; chemins ancrés au dépôt. Substitue le profil WSL2 selon `docs/real-environment-validation.md` G3.

## Definition of Done

Conteneur exécuté en non-root, endpoint de santé vérifié, nettoyage capturé, correcteur 5/5.
