# L04 02 COSIGN SIGNING — Signer et vérifier un artefact avec Cosign

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90 min |
| Difficulté | ★★☆ |
| Prérequis | L04-01 ; Docker ; SHA-256 ; OIDC GitHub ou clé locale jetable |
| Outils et versions | Cosign 3.1.6 ; Sigstore ; Rekor |
| Point de reprise | L04-01 |
| Services à démarrer | Aucun service permanent |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

SecureBank doit prouver que l'artefact exact a été signé par une identité approuvée. Signature ne signifie pas absence de vulnérabilité.

## Contexte

Phase 4 — Confiance supply chain. Installer Cosign vérifié ; calculer digest ; signer ; contraindre identité/issuer ; rejeter altération.

## Étapes

1. Vérifier `reports/securebank-image.tar` ; sinon `docker save securebank-api:hardened-ci -o reports/securebank-image.tar`.
2. Installer Cosign 3.1.6 depuis release officielle et vérifier `cosign_checksums.txt`.
3. Calculer SHA-256 ; créer `practice/signing-policy.json` avec digest, identité et issuer attendus.
4. Suivre le parcours `cosign sign-blob` du lab (keyless CI ou paire locale jetable), produire bundle.
5. Vérifier ; attendu `Verified OK`.
6. Altérer une copie et vérifier rejet ; lancer grader.

## Critères de réussite

- [ ] Checksum vérifié 
- [ ] digest 
- [ ] identité/issuer contraints 
- [ ] signature valide 
- [ ] altération rejetée 
- [ ] clé privée non publiée.

## Erreurs fréquentes : pistes

- Checksum KO : ne pas installer.
- Identité refusée : dépôt/workflow/ref/issuer.
- Bundle absent : sortie.
- Policy large : resserrer..

## Challenge

Signer digest dans registre local `localhost:5000` avec paire de clés.

## Questions

1. Que prouve signature ?
2. Pourquoi identité/issuer ?
3. Que publie Rekor ?

## Aller plus loin (optionnel)

Comparer keyless et clé locale, rotation/révocation.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L04-02-cosign-signing/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer clé privée temporaire ; conserver bundle.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
