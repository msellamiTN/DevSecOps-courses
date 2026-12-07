# L01-01-vault-deployment

| Fiche | |
|---|---|
| Durée indicative | 75 min |
| Difficulté | ★☆☆ Fondations |
| Prérequis | L00-01 ; Docker/Compose ; Bash ; curl ; OpenSSL ; Python 3 |
| Outils et versions | Vault dev ; Docker Compose ; curl |
| Point de reprise | L00-01 |
| Services à démarrer | Vault sur loopback 127.0.0.1:8200 |
| Corrigé | Document formateur séparé — ne pas consulter avant la remise |

## Objectifs

SecureBank doit centraliser les secrets de la base de données sans les intégrer au code, aux images ou aux journaux.

## Contexte

Phase 1 — Secrets à l'exécution. Expliquer le mode dev ; démarrer Vault ; prouver la liaison loopback ; protéger le jeton local ; nettoyer l'environnement.

## Étapes

1. Examiner `labs/module-01-vault/compose.yaml`, `scripts/start.sh`, `scripts/cleanup.sh` et `.env.example`.
2. Créer le fichier local : `cp labs/module-01-vault/.env.example labs/module-01-vault/.env && chmod 600 labs/module-01-vault/.env`.
3. Démarrer : `bash labs/module-01-vault/scripts/start.sh`.
4. Vérifier `docker compose -f labs/module-01-vault/compose.yaml ps` et `curl --fail http://127.0.0.1:8200/v1/sys/health`.
5. Confirmer que le port hôte est lié à 127.0.0.1 et que les preuves ne contiennent pas le root token.
6. Lancer le grader `python3 labs/L01-01-vault-deployment/validation/verify.py --target practice`.

## Critères de réussite

- [ ] API de santé joignable sur loopback 
- [ ] aucune liaison 0.0.0.0 
- [ ] jeton absent des rapports 
- [ ] limites du mode dev expliquées 
- [ ] nettoyage réussi.

## Erreurs fréquentes : pistes

- Port occupé : identifier le processus.
- Vault unhealthy : consulter les logs sans afficher les variables.
- API inaccessible : vérifier mapping de port.
- `.env` suivi par Git : vérifier `.gitignore`..

## Challenge

Comparer le mode dev à une architecture production : stockage durable, TLS, auto-unseal, audit, HA, sauvegarde et récupération.

## Questions

1. Pourquoi le mode dev n'est-il pas production-ready ?
2. Pourquoi loopback ?
3. Que perd-on à l'arrêt du conteneur ?

## Aller plus loin (optionnel)

Étudier init/seal/unseal et les exigences de sauvegarde.

## Validation et preuves

Depuis la racine du dépôt, exécuter :

```bash
python3 labs/L01-0--vault-deployment/validation/verify.py --target practice
```

Consigner les commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation sur chaque poste cible.

- **VM Linux Ubuntu 26.04 persistante :** exécution du parcours des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- **Ubuntu 24.04 propre :** ne pas déclarer PASS sans preuve dédiée.
- **Windows 11 + WSL2 + Docker Desktop :** ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils exigés et archivage des preuves.

## Nettoyage

Supprimer conteneur, volumes éphémères et `.env` après assainissement des preuves.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies, ressources temporaires supprimées et résultats reproductibles.
