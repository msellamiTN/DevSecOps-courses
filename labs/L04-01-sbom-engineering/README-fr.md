# L04 01 SBOM ENGINEERING — Générer, valider et évaluer le risque d'un SBOM

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 120 min |
| Difficulté | ★★☆ |
| Prérequis | L02-02 ; Docker ; Trivy 0.76.0 ; Python 3.12 ; image durcie |
| Outils et versions | Trivy ; CycloneDX ; SPDX ; SHA-256 ; VEX |
| Point de reprise | L02-02 |
| Services à démarrer | Docker Engine |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Un SBOM est un inventaire, pas un verdict de vulnérabilité ni une signature.

## Contexte

Phase 4 — Confiance supply chain. Générer CycloneDX/SPDX ; lier par hash ; exécuter gate vulnérabilités/licences et examiner VEX.

## Étapes

1. Vérifier image `securebank-api:hardened-ci` et digest ; reconstruire depuis L02-02 si absente.
2. `trivy image --format cyclonedx --output labs/L04-01-sbom-engineering/practice/securebank.cdx.json securebank-api:hardened-ci`.
3. Générer SPDX avec `--format spdx-json` vers `securebank.spdx.json`.
4. Dans practice, `sha256sum securebank.cdx.json securebank.spdx.json > sbom.sha256`.
5. Générer rapport vulnérabilités et exécuter `sbom_validate.py`/`sbom_risk_gate.py` avec policy du dépôt.
6. Vérifier VEX : PURL, CVE, digest, approbateur, expiration, révocation ; lancer grader.

## Critères de réussite

- [ ] Deux SBOM même image 
- [ ] sidecar valide 
- [ ] scan et décision conservés 
- [ ] VEX scoped si applicable.

## Erreurs fréquentes : pistes

- Image absente : reconstruire.
- JSON invalide : format.
- Hash incorrect : régénérer.
- REJECT : examiner findings, ne pas élargir policy..

## Challenge

Comparer Syft (`syft IMAGE -o cyclonedx-json`) et Grype (`grype sbom:sbom.cdx.json`).

## Questions

1. Pourquoi SBOM ≠ preuve sécurité ?
2. Hash vs signature ?
3. Pourquoi VEX n'efface pas un finding ?

## Aller plus loin (optionnel)

Étudier SPDX/CycloneDX et gouvernance exceptions.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L04-01-sbom-engineering/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Garder preuves assainies ; supprimer rapports sensibles.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
