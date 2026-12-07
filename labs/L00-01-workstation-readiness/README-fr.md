# L00 01 WORKSTATION READINESS — Préparer et vérifier le poste de travail

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 30–45 min |
| Difficulté | ★☆☆ |
| Prérequis | Linux/macOS ou Windows+WSL2 ; Bash ; Git ; Docker |
| Outils et versions | Git ; Docker Engine/Desktop ; Compose v2 ; Python 3.12 |
| Point de reprise | aucun |
| Services à démarrer | Docker Engine/Desktop |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Avant les outils de sécurité, SecureBank exige un poste reproductible. `docker --version` ne prouve pas que le daemon fonctionne.

## Contexte

Phase 0 — Fondations. Vérifier Git, client Docker, daemon, Compose et espace disque ; produire un rapport assaini ; diagnostiquer deux pannes non persistantes.

## Étapes

1. Vérifier `git --version`, `docker --version`, `docker compose version`, `python3 --version`.
2. Sur Ubuntu, installer Docker Engine depuis le dépôt officiel ; sous Windows, activer WSL2 et l'intégration Docker Desktop.
3. Lancer `bash labs/L00-01-workstation-readiness/validation/preflight.sh | tee labs/L00-01-workstation-readiness/practice/readiness-report.txt`.
4. Créer `practice/preflight-custom.sh` pour vérifier `curl` et `openssl` avec versions et codes de sortie.
5. Simuler PATH incomplet : `PATH=/usr/local/sbin bash labs/L00-01-workstation-readiness/validation/preflight.sh`.
6. Simuler daemon inaccessible : `DOCKER_HOST=unix:///nonexistent.sock docker info`.
7. Exécuter `python3 labs/L00-01-workstation-readiness/validation/verify.py --target practice`.

## Critères de réussite

- [ ] `PREFLIGHT: PASS` 
- [ ] CLI/daemon distincts 
- [ ] Compose disponible 
- [ ] pannes comprises 
- [ ] aucun secret dans les rapports.

## Erreurs fréquentes : pistes

- CLI absent : PATH/installation.
- Daemon inaccessible : service ou socket.
- Compose absent : plugin v2.
- Permission : renouveler la session, ne pas ouvrir globalement le socket..

## Challenge

Ajouter un contrôle OS non invasif avec message clair et code de sortie fiable.

## Questions

1. Pourquoi `docker --version` ne suffit-il pas ?
2. Quelles données faut-il exclure du rapport ?
3. Pourquoi limiter les pannes à une invocation ?

## Aller plus loin (optionnel)

Comparer Docker natif et Docker Desktop/WSL2.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L00-01-workstation-readiness/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Nettoyer les conteneurs de test et variables temporaires.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
