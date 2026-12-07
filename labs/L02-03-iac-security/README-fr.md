# L02 03 IAC SECURITY — Scanner et corriger l'IaC Terraform et Kubernetes

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 150 min |
| Difficulté | ★★☆ |
| Prérequis | Trivy 0.76.0 ; Terraform ; kubectl ; Python 3 |
| Outils et versions | Trivy ; Terraform ; kubectl ; YAML |
| Point de reprise | L02-01 |
| Services à démarrer | Aucun cluster requis pour le scan statique |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Les fixtures SecureBank contiennent `0.0.0.0/0` et `privileged: true`. Corriger avant déploiement.

## Contexte

Phase 2 — Construction et durcissement. Scanner Terraform/Kubernetes ; réduire exposition réseau ; durcir pod ; distinguer statique et runtime.

## Étapes

1. Vérifier `trivy --version`, `terraform version`, `kubectl version --client`.
2. Copier fixtures dans `practice/terraform/main.tf` et `practice/kubernetes/deployment.yaml`.
3. Scanner avant : `trivy config --format json --output labs/L02-03-iac-security/practice/before.json labs/L02-03-iac-security/practice`.
4. Restreindre CIDR/ports ; supprimer privileged ; ajouter non-root, read-only rootfs, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`.
5. Rescanner vers `after.json`, lancer grader. Ne pas faire `terraform apply` sur un cloud réel.

## Critères de réussite

- [ ] Findings initiaux 
- [ ] réseau restreint 
- [ ] pod non privilégié 
- [ ] rescan/grader cohérents 
- [ ] aucune ressource cloud.

## Erreurs fréquentes : pistes

- Fichier non détecté : chemin.
- Terraform init cloud : ne pas apply.
- YAML invalide : indentation.
- Finding persistant : lire ligne/règle..

## Challenge

Ajouter OPA/Conftest ou policy Trivy en CI.

## Questions

1. Pourquoi scanner avant déploiement ?
2. Pourquoi statique ≠ runtime ?
3. Risques privileged ?

## Aller plus loin (optionnel)

Comparer Trivy config, Checkov et OPA.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L02-03-iac-security/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Aucun apply ; supprimer fixtures/rapports après archivage.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
