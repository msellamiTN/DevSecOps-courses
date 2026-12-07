# L05 01 SECURE PIPELINE — Établir une baseline de sécurité CI/CD

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90–120 min |
| Difficulté | ★★☆ |
| Prérequis | Git ; GitHub Actions ; Python 3.12 ; PyYAML |
| Outils et versions | GitHub Actions ; workflow_policy.py |
| Point de reprise | Modules précédents |
| Services à démarrer | Aucun |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Le workflow initial a trop de permissions, actions mutables et gestion risquée des secrets. Le pipeline est une surface d'attaque.

## Contexte

Phase 5 — Pipeline sécurisé. Réduire GITHUB_TOKEN ; SHA-pinner actions ; séparer PR non fiable et release ; protéger secrets/OIDC ; rapports policy.

## Étapes

1. Copier `starter/insecure-pipeline.yml` vers `practice/secure-pipeline.yml`.
2. Lancer `python3 scripts/module-05/workflow_policy.py --workflow labs/L05-01-secure-pipeline/practice/secure-pipeline.yml --policy labs/L05-01-secure-pipeline/policy/workflow-security-policy.json`.
3. Corriger permissions job, événements privilégiés, actions non épinglées, secrets dans `run:`.
4. Séparer validation PR read-only et release protégée ; contraindre OIDC.
5. Tester les variantes affaiblies ; lancer grader.

## Critères de réussite

- [ ] Permissions minimales 
- [ ] actions SHA 
- [ ] PR sans secrets 
- [ ] release protégée 
- [ ] OIDC contraint 
- [ ] variantes rejetées.

## Erreurs fréquentes : pistes

- YAML invalide : indentation.
- Validator rejette : lire règle.
- OIDC absent local : noter limite et tester CI.
- Secret dans run : corriger transmission..

## Challenge

Créer workflow réutilisable séparant build/sign/deploy et tests négatifs.

## Questions

1. Pourquoi pull_request_target risqué ?
2. Pourquoi SHA-pinner ?
3. Pourquoi séparer identités ?

## Aller plus loin (optionnel)

Étudier environnements protégés, OIDC, reusable workflows.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L05-01-secure-pipeline/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer secrets de test ; conserver rapports assainis.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
