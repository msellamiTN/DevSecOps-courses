# L03 01 SAST SEMGREP — Analyser le code source avec Semgrep (SAST)

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 90 min |
| Difficulté | ★★☆ |
| Prérequis | Python 3.12 ; Git ; Semgrep 1.188.0 |
| Outils et versions | Semgrep ; Python |
| Point de reprise | L02-03 |
| Services à démarrer | Aucun |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Un finding SAST est un signal à examiner, pas une preuve d'exploitabilité.

## Contexte

Phase 3 — Tests applicatifs. Créer règles, détecter source/sink, trier faux positifs, corriger et retester.

## Étapes

1. Examiner `fixtures/vulnerable_app.py`, `fixtures/fixed_app.py`, `rules/python-security.yml`.
2. Lancer `semgrep scan --config labs/L03-01-sast-semgrep/rules/python-security.yml labs/L03-01-sast-semgrep/fixtures`.
3. Créer `practice/python-security.yml` avec au moins deux règles documentées.
4. Copier la fixture vulnérable dans `practice/app.py` et corriger le sink HTML par échappement.
5. Retester fixtures positives/négatives et lancer le grader.

## Critères de réussite

- [ ] Deux règles documentées 
- [ ] vulnérable détecté 
- [ ] corrigé accepté 
- [ ] négatifs testés 
- [ ] rapports assainis.

## Erreurs fréquentes : pistes

- Aucun finding : chemins/langage/pattern.
- Faux positif : documenter.
- YAML invalide : syntaxe.
- Règle trop large : préciser le sink..

## Challenge

Ajouter une règle contre une autre injection avec cas positifs et négatifs.

## Questions

1. Pourquoi finding ≠ exploitabilité ?
2. Source et sink ?
3. Pourquoi cas négatifs ?

## Aller plus loin (optionnel)

Comparer règles communautaires et personnalisées.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L03-01-sast-semgrep/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Supprimer rapports contenant extraits sensibles.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
