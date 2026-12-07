# L02 01 CONTAINER SCANNING — Scanner et trier les risques d'une image conteneur

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 120 min |
| Difficulté | ★★☆ |
| Prérequis | L00-01 ; Docker ; Git ; Python 3 ; accès DB Trivy |
| Outils et versions | Trivy 0.76.0 ; Docker ; Python |
| Point de reprise | L00-01 |
| Services à démarrer | Docker Engine |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Un rapport scanner n'est pas une décision de release. Les findings doivent être contextualisés.

## Contexte

Phase 2 — Construction et durcissement. Scanner image, filesystem et secrets synthétiques ; exporter JSON ; consigner DB/digest ; trier sévérité, fix et exposition.

## Étapes

1. Vérifier `trivy --version` (0.76.0) et l'état de la base.
2. Construire l'image de formation depuis L02-02 et relever son digest.
3. `trivy image --format json --output labs/L02-01-container-scanning/practice/image-vulnerabilities.json IMAGE`.
4. `trivy fs --format json --output labs/L02-01-container-scanning/practice/filesystem.json .`.
5. Scanner les seules fixtures : `trivy fs --scanners secret --format json --output labs/L02-01-container-scanning/practice/secret-fixture.json labs/L02-01-container-scanning/fixtures`.
6. Rédiger `practice/triage-summary.md` et lancer le grader.

## Critères de réussite

- [ ] Version/DB 
- [ ] digest 
- [ ] trois scans 
- [ ] JSON valides 
- [ ] triage argumenté 
- [ ] aucun secret réel.

## Erreurs fréquentes : pistes

- DB indisponible : BLOCKED.
- Image absente : vérifier docker images.
- JSON absent : chemin/droits.
- CVE variables : noter DB/date..

## Challenge

Créer un gate bloquant un finding critique applicable avec exception étroite et expirante.

## Questions

1. Pourquoi CRITICAL n'implique-t-il pas exploitabilité ?
2. Pourquoi digest ?
3. Limites du scan filesystem ?

## Aller plus loin (optionnel)

Comparer Trivy et pip-audit.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L02-01-container-scanning/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer images de test ; garder rapports assainis.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
