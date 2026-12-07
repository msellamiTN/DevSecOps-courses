# L02 02 CONTAINER HARDENING — Durcir l'image conteneur SecureBank

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 150 min |
| Difficulté | ★★☆ |
| Prérequis | Docker Engine ; Trivy 0.76.0 ; Python 3.12 ; L02-01 |
| Outils et versions | Docker BuildKit ; Docker ; Trivy |
| Point de reprise | L02-01 |
| Services à démarrer | Docker Engine et conteneur SecureBank |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

L'image initiale est trop large et privilégiée ; le durcissement réduit le rayon d'impact.

## Contexte

Phase 2 — Construction et durcissement. Réduire surface ; base digest-pinned ; UID 10001 ; rootfs read-only ; tests runtime.

## Étapes

1. Examiner `starter/Dockerfile` (base, paquets, utilisateur, couches, écritures).
2. Créer `practice/Dockerfile` : base épinglée par digest, paquets minimaux, `USER 10001`.
3. Construire `securebank-api:hardened-ci` depuis le contexte starter.
4. Exécuter avec `--read-only --cap-drop ALL --security-opt no-new-privileges` et tmpfs ciblé.
5. Vérifier `id` (UID 10001) et `/health`.
6. Lancer grader, rescanner Trivy et exporter `docker save securebank-api:hardened-ci -o reports/securebank-image.tar`.

## Critères de réussite

- [ ] Base épinglée 
- [ ] UID 10001 
- [ ] rootfs read-only 
- [ ] capabilities supprimées 
- [ ] health OK 
- [ ] image rescannée/exportée.

## Erreurs fréquentes : pistes

- Build : vérifier COPY/contexte.
- Permission : ownership sans root.
- Read-only : identifier écriture et tmpfs.
- Health : port/commande..

## Challenge

Comparer taille et findings ; ajouter seccomp/AppArmor.

## Questions

1. Pourquoi non-root ne suffit-il pas ?
2. Pourquoi digest ?
3. Pourquoi tmpfs ?

## Aller plus loin (optionnel)

Étudier distroless et policy-as-code runtime.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L02-02-container-hardening/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer conteneurs intermédiaires ; garder l'artefact utile à L04-01.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
