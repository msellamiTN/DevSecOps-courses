# L03 03 DAST ZAP — Tester l'application en exécution avec OWASP ZAP

> 🌐 Langue : **Français** · [Read the English version](README.md)

| Fiche | |
|---|---|
| Durée indicative | 120 min |
| Difficulté | ★★☆ |
| Prérequis | Python 3.12 ; Docker ; curl ; port 8088 libre |
| Outils et versions | OWASP ZAP stable ; Python ; curl |
| Point de reprise | L03-02 |
| Services à démarrer | Serveur SecureBank sur 127.0.0.1:8088 et ZAP |
| Corrigé | Document formateur séparé — ne pas consulter avant remise |

## Objectifs

Le DAST observe l'application en fonctionnement ; la cible doit être locale, isolée et autorisée.

## Contexte

Phase 3 — Tests applicatifs. Lancer serveur vulnérable, scan passif, interpréter alertes, corriger et retester.

## Étapes

1. Examiner `app/vulnerable_server.py` ; démarrer sur `127.0.0.1:8088`.
2. Vérifier avec `curl http://127.0.0.1:8088/`.
3. Lancer `zap-baseline.py` vers cette seule cible et produire `practice/zap-before.json`.
4. Interpréter les alertes ; corriger `practice/server.py` (headers et échappement).
5. Redémarrer, produire `zap-after.json`, lancer grader et arrêter les services. Scan actif hors périmètre.

## Critères de réussite

- [ ] Loopback seulement 
- [ ] rapport avant/après 
- [ ] corrections retestées 
- [ ] aucune cible externe ni scan actif.

## Erreurs fréquentes : pistes

- ZAP ne joint pas : réseau conteneur/hôte.
- Port occupé : identifier processus.
- JSON absent : volume `/zap/wrk`.
- Alerte persistante : vérifier serveur lancé..

## Challenge

Comparer scan passif et actif uniquement sur cible jetable autorisée.

## Questions

1. Que couvre le passif ?
2. Pourquoi actif exige autorisation ?
3. Pourquoi ZAP ne remplace pas SAST/SCA ?

## Aller plus loin (optionnel)

Étudier contextes, authentification et faux positifs ZAP.

## Validation et preuves

Depuis la racine du dépôt :

```bash
python3 labs/L03-03-dast-zap/validation/verify.py --target practice
```

Consignez commandes, versions, résultats positifs/négatifs et hashes des preuves assainies. Une CI verte ne prouve pas à elle seule la validation de tous les postes.

- Ubuntu 26.04 sur VM persistante : exécution des 17 ateliers rapportée le 07/12/2026 ; ce n'est pas un snapshot propre.
- Ubuntu 24.04 propre : ne pas déclarer PASS sans preuve dédiée.
- Windows 11 + WSL2 + Docker Desktop : ne pas déclarer PASS sans preuve dédiée.

Conserver le statut **BUILDING** jusqu'à satisfaction des profils requis et archivage des preuves.

## Nettoyage

Arrêter serveur et conteneurs ; supprimer rapports non assainis.

## Définition de terminé

Critères cochés, cas négatifs compris, correction retestée, preuves assainies et ressources temporaires supprimées.
