# Module 01 — Environnement Vault partagé

> 🌐 Langue : **Français** · [Lire la version anglaise](README.md)

Ce répertoire contient l'environnement local partagé utilisé par L01-01, L01-02 et L01-03.

## Contrat d'environnement

- Image Vault Community : `hashicorp/vault:2.2.2@sha256:dfa48c2fa2b0099ccb47681ec5c4804bf5aec9d6879ecfee07ad4b92a5427ad6`.
- Vault s'exécute en mode développement avec stockage en mémoire et auto-unseal.
- L'API n'est publiée que sur la loopback de l'hôte : `127.0.0.1:8200`.
- Un jeton root de développement aléatoire est généré localement dans `.env` (ignoré) en mode 0600.
- Les identifiants AppRole sont générés localement sous `.app-credentials/` (ignoré).
- Le conteneur applicatif ne reçoit que les identifiants AppRole, montés en lecture seule.
- Toutes les données et tous les identifiants sont synthétiques et jetables.

**Ceci est un bac à sable d'apprentissage, pas une configuration Vault de production.** Le mode développement est volontairement non sécurisé et éphémère. N'exposez pas le port 8200, n'utilisez pas de vrais secrets, et ne réutilisez pas le jeton root généré.

## Démarrer

Depuis ce répertoire :

```bash
bash ./scripts/start.sh
```

## Configurer la politique de formation et l'AppRole

```bash
bash ./scripts/configure-approle.sh
bash ./scripts/validate-approle.sh
```

## Exécuter l'application d'exemple

```bash
docker compose --profile application run --rm app
```

L'application s'authentifie avec AppRole, récupère l'enregistrement KV v2 autorisé et affiche le nom d'utilisateur en masquant le mot de passe.

## Arrêter et nettoyer

```bash
bash ./scripts/cleanup.sh
```

Le nettoyage révoque le SecretID AppRole généré localement quand c'est possible, supprime les conteneurs et les identifiants locaux, et efface l'environnement éphémère.

## Carte du répertoire

- `compose.yaml` — services Vault et application d'exemple.
- `policies/app-read.hcl` — politique applicative au moindre privilège.
- `scripts/` — automatisation bootstrap, configuration, validation et nettoyage.
- `app/` — exemple Python minimal en bibliothèque standard.
- `.env.example` — documentation des variables seulement ; ne mettez jamais d'identifiants ici.

## Compatibilité

Le tag d'image est épinglé à 2.2.2 pour la baseline de ce cours. La CI vérifie la syntaxe shell et la logique locale déterministe, mais l'exécution de l'image Docker doit encore être validée sur le poste apprenant déclaré avant que le lab soit promu VALIDATED ou READY.
