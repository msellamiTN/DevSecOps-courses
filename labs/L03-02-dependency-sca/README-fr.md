# L03 02 DEPENDENCY SCA — Inventorier les dépendances et réaliser une analyse SCA

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90 min |
| Difficulté | ★★☆ |
| Prérequis | Python 3.12 ; venv ; pip-audit 2.10.1 ; Trivy 0.76.0 |
| Outils et versions | pip-audit ; Trivy ; CycloneDX/SPDX |
| Point de reprise | L03-01 |
| Services à démarrer | Environnement Python isolé |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

SecureBank doit identifier composants tiers, avis applicables et correctifs. Les bases d'avis évoluent.

## Contexte

Phase 3 — Tests applicatifs. Auditer urllib3 1.25.8, corriger selon baseline 2.8.0, documenter triage et retest.

## Étapes

1. Créer venv : `python3 -m venv .venv-sca && source .venv-sca/bin/activate` ; installer `pip-audit==2.10.1`.
2. Auditer `fixtures/requirements.insecure.txt`.
3. Copier vers `practice/requirements.txt`, corriger selon `fixtures/requirements.baseline.txt`.
4. Réauditer ; documenter avis, versions affectées, fix et applicabilité dans `practice/triage-record.md`.
5. Lancer le grader ; distinguer inventaire Python de l'SBOM image L04-01.

## Critères de réussite

- [ ] Venv isolé 
- [ ] fixture vulnérable auditée 
- [ ] correctif documenté 
- [ ] retest et triage conservés.

## Erreurs fréquentes : pistes

- pip-audit absent : activer venv.
- Résultats variables : date/source.
- Proxy : vérifier index.
- Transitive : examiner parent..

## Challenge

Ajouter contrôle licence avec exception propriétaire/justification/expiration.

## Questions

1. Direct vs transitif ?
2. Avis ≠ exploitabilité ?
3. Pourquoi absence d'alerte ≠ sécurité ?

## Aller plus loin (optionnel)

Comparer pip-audit et `trivy fs --scanners vuln`.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L03-02-dependency-sca/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer `.venv-sca` et ne pas conserver dépendance vulnérable partagée.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
