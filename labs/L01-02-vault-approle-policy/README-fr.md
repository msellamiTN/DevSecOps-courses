# L01 02 VAULT APPROLE POLICY — Configurer KV v2, AppRole et le moindre privilège

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 120 min |
| Difficulté | ★★☆ |
| Prérequis | L01-01 ; Vault actif ; Python 3 ; OpenSSL |
| Outils et versions | Vault ; KV v2 ; AppRole ; ACL HCL |
| Point de reprise | L01-01 |
| Services à démarrer | Vault |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

L'application SecureBank doit lire le secret DB uniquement, jamais les secrets paiement ni l'administration.

## Contexte

Phase 1 — Secrets à l'exécution. Écrire une ACL ciblée ; configurer AppRole ; limiter TTL/usages ; prouver autorisation et refus.

## Étapes

1. Créer `practice/app-read.hcl` : `read` uniquement sur `secret/data/securebank/db`.
2. Examiner `labs/module-01-vault/policies/app-read.hcl`.
3. Exécuter `bash labs/module-01-vault/scripts/configure-approle.sh`.
4. Exécuter `bash labs/module-01-vault/scripts/validate-approle.sh`.
5. Prouver lecture DB et refus sur `securebank/payments` et les chemins admin.
6. Vérifier TTL, usage unique et permissions de `.app-credentials` ; lancer le grader.

## Critères de réussite

- [ ] ACL ciblée 
- [ ] DB autorisée 
- [ ] paiement/admin refusés 
- [ ] SecretID limité 
- [ ] credentials non versionnés.

## Erreurs fréquentes : pistes

- 403 : vérifier chemin `/data/` et policy.
- SecretID déjà utilisé : en générer un nouveau.
- Fichier trop ouvert : corriger permissions sans accès global..

## Challenge

Créer un second rôle pour un service distinct et prouver l'absence d'accès croisé.

## Questions

1. Pourquoi `/data/` dans KV v2 ?
2. Différence RoleID/SecretID/token ?
3. Pourquoi tester le refus ?

## Aller plus loin (optionnel)

Étudier Response Wrapping, rotation, révocation et workload identity.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L01-02-vault-approle-policy/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Révoquer identifiants et supprimer `.app-credentials`.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
