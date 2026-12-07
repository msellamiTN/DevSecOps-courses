# L00-01-workstation-readiness

| Fiche | |
|---|---|
| Durée indicative | 30–45 min |
| Difficulté | ★☆☆ Fondations |
| Prérequis | Linux/macOS ou Windows + WSL2, Bash, Git, Docker installé ou droits d'installation |
| Outils et versions | Git ; Docker Engine/Desktop ; Compose v2 ; Python 3.12 |
| Point de reprise | aucun |
| Services à démarrer | Docker Engine/Desktop |
| Corrigé | Document formateur séparé — ne pas consulter avant la remise |

## Objectifs

Établir un environnement reproductible avant les contrôles SecureBank. La commande `docker --version` ne prouve pas que le daemon est joignable.

## Contexte

Phase 0 — Fondations. Distinguer client et daemon ; vérifier Git/Docker/Compose ; collecter des preuves assainies ; diagnostiquer deux pannes sans altération persistante.

## Étapes

1. Vérifier `bash --version`, `git --version`, `python3 --version`, `docker --version`, `docker compose version`.
2. Sur Ubuntu propre, installer Docker Engine depuis le dépôt officiel et ajouter l'utilisateur au groupe `docker` ; ouvrir une nouvelle session. Sous Windows, activer l'intégration WSL2 de Docker Desktop.
3. Exécuter `bash labs/L00-01-workstation-readiness/validation/preflight.sh | tee labs/L00-01-workstation-readiness/practice/readiness-report.txt`.
4. Créer `practice/preflight-custom.sh` : vérifier `curl` et `openssl`, afficher leurs versions et retourner un code non nul si l'un manque.
5. Simuler le PATH incomplet : `PATH=/usr/local/sbin bash labs/L00-01-workstation-readiness/validation/preflight.sh; echo $?`.
6. Simuler un daemon absent : `DOCKER_HOST=unix:///nonexistent.sock docker info`.
7. Exécuter `python3 labs/L00-01-workstation-readiness/validation/verify.py --target practice` et restaurer le shell normal.

## Critères de réussite

- [ ] `PREFLIGHT: PASS` 
- [ ] CLI et daemon prouvés séparément 
- [ ] Compose disponible 
- [ ] deux pannes comprises 
- [ ] aucun secret dans les rapports.

## Erreurs fréquentes : pistes

- Docker CLI absent : vérifier PATH.
- Daemon inaccessible : démarrer Docker/activer WSL.
- Compose absent : installer le plugin v2.
- Permission socket : renouveler la session, ne pas ouvrir les permissions globalement..

## Challenge

Ajoutez un contrôle OS non invasif (architecture, mémoire ou noyau) avec message clair et code de sortie fiable.

## Questions

1. Pourquoi `docker --version` ne suffit-il pas ?
2. Quelles données d'environnement faut-il exclure ?
3. Pourquoi limiter les pannes à une invocation ?

## Aller plus loin (optionnel)

Comparer Docker natif et Docker Desktop/WSL2 ; analyser les différences de socket et de cycle de vie.

## Validation et preuves

Depuis la racine du dépôt, exécuter :

```bash
python3 labs/L00-0--workstation-readiness/validation/verify.py --target practice
```

Consigner les commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation sur chaque poste cible.

- **VM Linux Ubuntu 26.04 persistante :** exécution du parcours des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- **Ubuntu 24.04 propre :** ne pas déclarer PASS sans preuve dédiée.
- **Windows 11 + WSL2 + Docker Desktop :** ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils exigés et archivage des preuves.

## Nettoyage

Supprimer les conteneurs de test et variables temporaires ; aucun cloud n'est créé.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies, ressources temporaires supprimées et résultats reproductibles.
