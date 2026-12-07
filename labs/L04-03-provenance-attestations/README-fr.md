# L04 03 PROVENANCE ATTESTATIONS — Vérifier la provenance de build et les attestations SLSA

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90 min |
| Difficulté | ★★☆ |
| Prérequis | L04-01/L04-02 ; GitHub CLI ; permissions attestation autorisées |
| Outils et versions | GitHub CLI ; SLSA ; Python 3.12 |
| Point de reprise | L04-02 |
| Services à démarrer | Service d'attestation GitHub en CI |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Il faut prouver comment l'artefact a été construit, depuis quelle révision et par quel builder.

## Contexte

Phase 4 — Confiance supply chain. Vérifier subject, builder, source, dépôt, workflow, ref et digest ; produire preuve normalisée.

## Étapes

1. Relever dépôt, SHA complet, ref et chemin du workflow.
2. Vérifier `gh attestation verify reports/securebank-image.tar --repo OWNER/REPOSITORY --signer-workflow OWNER/REPOSITORY/.github/workflows/academy-quality.yml --format json > labs/L04-03-provenance-attestations/practice/provenance-verification.json`.
3. Utiliser `scripts/module-04/attestation_evidence.py` pour générer `release-evidence.json`.
4. Définir `release-policy.json` avec repository/ref/workflow/digest attendus.
5. Tester en copie les mismatches dépôt, workflow, source et digest ; lancer grader.

## Critères de réussite

- [ ] Attestation vérifiée 
- [ ] subject digest, révision et builder conformes 
- [ ] mismatches rejetés.

## Erreurs fréquentes : pistes

- gh/version/droits : vérifier.
- Subject mismatch : vérifier archive.
- Workflow inattendu : inspecter builder/reusable workflow.
- Ref : SHA exact..

## Challenge

Restreindre policy à une branche protégée et un workflow réutilisable précis.

## Questions

1. Différence subject/builder ?
2. Pourquoi vérification indépendante ?
3. Effet d'une reconstruction ?

## Aller plus loin (optionnel)

Étudier SLSA provenance et reusable workflows.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L04-03-provenance-attestations/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Conserver attestations authentiques ; supprimer fixtures altérées.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
