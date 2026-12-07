# L00 02 THREAT MODELING — Modéliser les menaces du cycle de livraison SecureBank

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 60–90 min |
| Difficulté | ★☆☆ |
| Prérequis | L00-01 ; GitHub Actions ; Python 3.12 |
| Outils et versions | JSON ; STRIDE ; Python |
| Point de reprise | L00-01 |
| Services à démarrer | aucun |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

SecureBank livre une API via dépôt, CI, registre, signature et Kubernetes. Les actifs et frontières de confiance doivent être identifiés avant les contrôles.

## Contexte

Phase 0 — Fondations. Créer un modèle STRIDE, évaluer les risques, associer mesures et responsables, produire ADR-001.

## Étapes

1. Copier `starter/threat-model.template.json` vers `practice/threat-model.json`.
2. Définir système, périmètre, au moins deux actifs classifiés et deux frontières de confiance.
3. Cartographier PR → CI → registre → signature/provenance → promotion → Kubernetes → API/données.
4. Décrire des scénarios Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service et Elevation of Privilege.
5. Noter impact et vraisemblance de 1 à 5 ; score = produit (faible 1–4, moyen 5–9, élevé 10–16, critique 17–25).
6. Associer contrôle, propriétaire et risque résiduel ; rédiger `practice/ADR-001.md`.
7. Lancer `python3 labs/L00-02-threat-modeling/validation/verify.py --target practice`.

## Critères de réussite

- [ ] JSON valide 
- [ ] actifs/frontières 
- [ ] menaces STRIDE 
- [ ] scores cohérents 
- [ ] mesures et responsables 
- [ ] ADR-001 
- [ ] cas incomplet rejeté.

## Erreurs fréquentes : pistes

- JSON invalide : `python3 -m json.tool`.
- Menace sans frontière : relier au flux.
- Score incorrect : valeurs 1–5.
- Rejet : champs/IDs obligatoires..

## Challenge

Ajouter un scénario de compromission CI et expliquer les limites des contrôles d'identité et de provenance.

## Questions

1. Différence menace/vulnérabilité/risque ?
2. Pourquoi le score n'est-il pas une probabilité ?
3. Quelles frontières séparent PR et release ?

## Aller plus loin (optionnel)

Créer une matrice menace/contrôle et repérer les dépendances communes.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L00-02-threat-modeling/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Aucun service ; scénario fictif uniquement.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
