# L00-02-threat-modeling

| Fiche | |
|---|---|
| Durée indicative | 60–90 min |
| Difficulté | ★☆☆ Fondations |
| Prérequis | L00-01 ; notions GitHub Actions ; Python 3.12 |
| Outils et versions | Python 3.12 ; JSON ; STRIDE |
| Point de reprise | L00-01 |
| Services à démarrer | aucun |
| Corrigé | Document formateur séparé — ne pas consulter avant la remise |

## Objectifs

SecureBank livre une API de transactions via dépôt, CI, registre, signature et Kubernetes. Avant de construire les défenses, l'équipe doit identifier les actifs et frontières de confiance.

## Contexte

Phase 0 — Fondations. Identifier actifs/flux/frontières ; appliquer STRIDE ; calculer le risque impact × vraisemblance ; relier menaces, contrôles, propriétaires et risques résiduels.

## Étapes

1. Copier `starter/threat-model.template.json` vers `practice/threat-model.json`.
2. Définir le système, le périmètre, au moins deux actifs classifiés et deux frontières de confiance.
3. Décrire les flux Pull Request → CI → registre → signature/provenance → promotion → Kubernetes → API/données.
4. Associer les scénarios aux six catégories STRIDE. Noter impact et vraisemblance de 1 à 5 ; score = produit. Seuils : faible 1–4, moyen 5–9, élevé 10–16, critique 17–25.
5. Associer chaque menace à une mesure, un responsable et un risque résiduel.
6. Rédiger `practice/ADR-001.md` (contexte, décision, conséquences), notamment sur la récupération runtime des secrets depuis Vault.
7. Lancer `python3 labs/L00-02-threat-modeling/validation/verify.py --target practice`.

## Critères de réussite

- [ ] JSON valide 
- [ ] actifs et frontières identifiés 
- [ ] menaces STRIDE traçables 
- [ ] scores cohérents 
- [ ] mesures et responsables renseignés 
- [ ] ADR-001 présent 
- [ ] modèle incomplet rejeté.

## Erreurs fréquentes : pistes

- JSON invalide : `python3 -m json.tool`.
- Menace sans frontière : rattacher à un flux.
- Score incohérent : valeurs entières 1–5.
- Rejet du grader : lire le champ manquant et l'identifiant en doublon..

## Challenge

Ajoutez un scénario de compromission du workflow CI et montrez comment permissions, identité builder et provenance limitent l'impact.

## Questions

1. Différence menace/vulnérabilité/risque ?
2. Pourquoi le score n'est-il pas une probabilité ?
3. Quelles frontières séparent PR et release ?

## Aller plus loin (optionnel)

Construire une matrice menace/contrôle et repérer les dépendances communes.

## Validation et preuves

Depuis la racine du dépôt, exécuter :

```bash
python3 labs/L00-0--threat-modeling/validation/verify.py --target practice
```

Consigner les commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation sur chaque poste cible.

- **VM Linux Ubuntu 26.04 persistante :** exécution du parcours des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- **Ubuntu 24.04 propre :** ne pas déclarer PASS sans preuve dédiée.
- **Windows 11 + WSL2 + Docker Desktop :** ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils exigés et archivage des preuves.

## Nettoyage

Aucun service ; utiliser exclusivement le scénario fictif SecureBank.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies, ressources temporaires supprimées et résultats reproductibles.
