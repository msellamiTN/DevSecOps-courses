# L04 04 KUBERNETES PROMOTION ADMISSION — Contrôler la promotion Kubernetes par admission et moindre privilège

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90–120 min |
| Difficulté | ★★★ |
| Prérequis | Kubernetes API/RBAC/CRD/CEL ; Docker ; kubectl ; preuves L04-01 à L04-03 |
| Outils et versions | kind 0.27.0 ; Kubernetes 1.30 ; kubectl ; PostgreSQL pour fencing |
| Point de reprise | L04-03 |
| Services à démarrer | Cluster kind et PostgreSQL jetables |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Seul un receiver autorisé peut déployer l'artefact exact. Les écritures directes et requêtes obsolètes doivent être refusées.

## Contexte

Phase 4 — Confiance supply chain. Séparer contrôleur/receiver ; RBAC minimal ; CRD/CEL ; digest immuable ; fencing monotone ; matrice allow/deny.

## Étapes

1. Installer kind 0.27.0/kubectl ; `kind create cluster --name l04-04 --image kindest/node:v1.30.0`.
2. Examiner `k8s/module-04/` : namespace, CRD, RBAC, `deployment-fencing-admission.yaml`.
3. Appliquer les manifests dans l'ordre du workflow `module04-kind-integration.yml`.
4. Utiliser `kubernetes_deployment_applier.py` et `postgres_effect_receiver.py`.
5. Prouver allow receiver et deny writer direct, tag mutable, scale non autorisé et fence périmé.
6. Capturer matrice et lancer grader.

## Critères de réussite

- [ ] K8s 1.30 
- [ ] CRD/RBAC/CEL 
- [ ] receiver seul 
- [ ] digest immuable 
- [ ] rejets négatifs 
- [ ] fencing monotone 
- [ ] nettoyage.

## Erreurs fréquentes : pistes

- kind : vérifier Docker/ressources.
- VAP inconnue : version K8s.
- Receiver refusé : identité/annotations.
- Rejeu : idempotency et ledger..

## Challenge

Comparer CEL ValidatingAdmissionPolicy et Kyverno.

## Questions

1. Pourquoi séparer contrôleur/receiver ?
2. RBAC suffit-il ?
3. Rôle du fencing ?
4. Pourquoi protéger scale ?

## Aller plus loin (optionnel)

Étudier Kyverno et CEL.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L04-04-kubernetes-promotion-admission/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

`kind delete cluster --name l04-04` et supprimer PostgreSQL/volumes.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
