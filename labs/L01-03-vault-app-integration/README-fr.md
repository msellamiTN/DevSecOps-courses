# L01 03 VAULT APP INTEGRATION — Intégrer une application conteneurisée avec Vault

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 105 min |
| Difficulté | ★★☆ |
| Prérequis | L01-01/L01-02 ; Vault actif ; AppRole ; Docker BuildKit/Compose |
| Outils et versions | Python 3.12 ; Docker ; Vault API ; KV v2 |
| Point de reprise | L01-02 |
| Services à démarrer | Vault et conteneur applicatif |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

L'API SecureBank récupère le secret DB à l'exécution ; aucun secret dans code, image, fichier versionné ou logs.

## Contexte

Phase 1 — Secrets à l'exécution. Authentifier AppRole, lire KV v2, masquer la valeur, monter credentials read-only et révoquer le token.

## Étapes

1. Copier `starter/app.py.template` vers `practice/app.py`.
2. Lire RoleID/SecretID depuis les fichiers locaux montés read-only.
3. Appeler `/v1/auth/approle/login`, puis `/v1/secret/data/securebank/db`.
4. Afficher uniquement `[REDACTED]` et appeler `/v1/auth/token/revoke-self`.
5. Construire et exécuter le conteneur non-root, rootfs read-only, `cap_drop: ALL`, `no-new-privileges`, tmpfs limité.
6. Consigner `practice/app-output.txt` et lancer le grader.

## Critères de réussite

- [ ] Login/lecture autorisés 
- [ ] secret masqué 
- [ ] credentials absents de l'image 
- [ ] non-root 
- [ ] token révoqué.

## Erreurs fréquentes : pistes

- 401 : vérifier SecretID/TTL.
- 403 : revoir ACL.
- Mount refusé : contrôler UID/GID.
- Secret visible : arrêter, expurger et renouveler..

## Challenge

Étendre avec Vault Agent sidecar, auto-auth, rendu de template et renouvellement.

## Questions

1. Pourquoi pas de secret au build ?
2. Pourquoi revoke-self ?
3. Risques d'un SecretID fichier ?

## Aller plus loin (optionnel)

Comparer client Vault direct et Vault Agent.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L01-03-vault-app-integration/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Arrêter conteneurs, révoquer identifiants, supprimer credentials.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
