# L05 02 SECUREBANK CAPSTONE — Projet intégrateur SecureBank — décision de release par les preuves

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 5 h |
| Difficulté | ★★★ |
| Prérequis | L01-01 à L04-04 et L05-01 ; Docker, Vault, K8s, PostgreSQL, AppSec, SBOM, Cosign, SLSA |
| Outils et versions | Python 3.12 ; Docker ; Vault ; Trivy ; Semgrep ; pip-audit ; ZAP ; Cosign ; GitHub attestations ; kind ; PostgreSQL |
| Point de reprise | Tous les ateliers précédents |
| Services à démarrer | Vault, Docker, PostgreSQL, kind éphémères |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

L'artefact déployé doit être celui qui a passé les contrôles. Toute preuve absente, expirée, révoquée ou liée à un autre digest doit être rejetée.

## Contexte

Phase 5 — Pipeline sécurisé. Assembler 13 contrôles ; lier commit/image/SBOM/signature/provenance/VEX/déploiement au même digest ; démontrer fail-closed et go/no-go.

## Étapes

1. Copier `starter/capstone-manifest.template.json` vers `practice/capstone-manifest.json` ; enregistrer `git rev-parse HEAD`.
2. Rassembler unit, SAST, SCA, container, IaC, SBOM, signature, provenance, promotion, deployment, admission, DAST et cleanup.
3. Vérifier que toutes les preuves artifact-bound utilisent le même digest.
4. Vérifier identité signataire, issuer, builder, workflow et source revision.
5. Consigner request ID, idempotency key, fencing token, matrice admission et DAST de la cible locale.
6. Calculer SHA-256 de chaque preuve et remplir le manifeste.
7. Tester preuve absente/altérée, digest divergent, mauvaise identité, VEX expirée/révoquée et fence périmé.
8. Lancer le grader.

## Critères de réussite

- [ ] 13 contrôles avec preuves réelles 
- [ ] digest unique 
- [ ] identité/provenance vérifiées 
- [ ] VEX scoped 
- [ ] fencing/admission 
- [ ] rejets négatifs 
- [ ] cleanup 
- [ ] revue responsable.

## Erreurs fréquentes : pistes

- Hash incorrect : recalculer.
- Digest divergent : reconstruire et régénérer toutes preuves downstream.
- Signature/provenance : vérifier identité/source.
- Promotion : idempotency/fence.
- DAST : cible locale uniquement..

## Challenge

Créer un second canal pour un autre service, avec identité distincte, non-réutilisation SBOM/VEX, exception expirante et rollback.

## Questions

1. Pourquoi séparer build/sign/promotion/runtime ?
2. Pourquoi même digest ?
3. Pourquoi VEX n'efface pas finding ?
4. Comment fencing/admission se complètent ?

## Aller plus loin (optionnel)

Étudier SLSA, VEX, séparation contrôle/exécution et gouvernance release.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L05-02-securebank-capstone/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Détruire kind/PostgreSQL/conteneurs/volumes ; révoquer identités ; conserver preuves assainies.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
