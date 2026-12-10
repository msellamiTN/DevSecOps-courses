# L06-05 — Secure AgentOps : DevSecOps pour systèmes IA autonomes

**Module 06 · Atelier avancé · 6 à 7 heures**

Ce laboratoire prolonge le pipeline DevSecOps L05-05 par la sécurisation du cycle de vie d'un agent IA : identité, autorisation des outils, validation des arguments, approbation humaine, tests adversariaux, observabilité et gouvernance.

Le scénario SecureBank est volontairement simulé et déterministe. Aucun LLM, aucune clé fournisseur, aucun GPU et aucun service bancaire réel ne sont nécessaires. Le planificateur propose des actions ; une passerelle indépendante décide si elles sont autorisées.

## Objectifs pédagogiques

- Modéliser les actifs, identités et frontières de confiance d'un agent.
- Séparer la décision du planificateur de l'autorisation effective.
- Appliquer le moindre privilège, une liste d'outils autorisés et la validation stricte des paramètres.
- Tester l'injection de prompt, les abus d'outils et l'escalade de privilèges.
- Imposer une approbation humaine distincte pour une action sensible.
- Observer les exécutions avec OpenTelemetry, Prometheus, Tempo et Grafana.
- Intégrer tests, SAST, scan d'image et SBOM dans la chaîne CI.

## Démarrage

```bash
cp .env.example .env
# Modifier les deux tokens, le token racine Vault (dev) et le mot de passe Grafana.
python validation/verify.py
docker compose up -d --build
docker compose ps
docker compose logs vault-init   # seed de secret/agent/* + jeton scopé pour l'agent
```

- API : http://127.0.0.1:8085/docs
- Vault UI : http://127.0.0.1:8201 — connexion par token (`VAULT_DEV_ROOT_TOKEN_ID`), inspecter `secret/agent/*`
- Grafana : http://127.0.0.1:3000
- Prometheus : http://127.0.0.1:9090

Le stack en marche — `agent-api` en bonne santé, plus Vault (+ seed `vault-init`), Grafana, Prometheus, le collector OTel et Tempo :

![Stack Compose — les services démarrés](assets/l06-05-stack-portainer.png)

## Intégrations réelles

- **Vault** : tokens d'API, PAT GitLab et clé LLM lus depuis `secret/agent/*` (fallback env hors Vault). `vault-init` crée une politique `agent-read` et mint un jeton scopé monté dans agent-api — le token racine dev n'atteint jamais l'agent.
- **Outil GitLab** : `gitlab.pipeline_status` effectue un vrai appel REST (`/api/v4/projects/:id/pipelines`) avec le PAT lu dans Vault.
- **LLM local souverain** : le service `llm` (llama.cpp CPU) sert le GGUF `unsloth/Qwen3-0.6B`, téléchargé une fois par `model-init` dans le volume `agent-models`. `AGENT_PLANNER=llm` + `LLM_BASE_URL=http://llm:8080/v1` (défauts `.env.example`) — aucun appel externe, `LLM_API_KEY` est un jeton factice gardé dans Vault. Tout autre endpoint compatible OpenAI fonctionne aussi (OpenAI, Azure OpenAI, Ollama, LiteLLM). Le modèle propose, la passerelle dispose — échec fermé (`denied`) si le LLM est injoignable.
- **Reranker souverain** : le service `ranker` (TEI, `BAAI/bge-reranker-base`) re-classe l'historique des runs par pertinence avant injection dans le prompt LLM (rappel mémoire, style RAG). `healthz` annonce `"ranker":"tei"` ; en cas de panne le contexte retombe sur l'ordre chronologique — le ranking est un bonus, jamais un point de défaillance.
- **Mémoire durable** : approbations + historique des runs en SQLite (`AGENT_STORE=sqlite`), exposés via `GET /agent/memory` et injectés en contexte au planificateur.

## Démonstration enregistrée

Requête autorisée (`balance.read`), injection de prompt refusée (`secrets.read` hors allowlist) et appel sans token (`401`) :

![Appel autorisé, injection refusée, 401 sans token](assets/l06-05-allowed-denied-401.png)

Flux d'approbation complet — `approval_required`, auto-approbation refusée (`403`, séparation des tâches), approbation superviseur à usage unique, exécution `SIMULATED_ONLY`, rejeu refusé :

![approval_required avec request_id](assets/l06-05-approval-required.png)
![Auto-approbation interdite — approbation superviseur acceptée](assets/l06-05-selfapprove-approved.png)
![Rejeu exécute SIMULATED_ONLY — le rejeu de l'approbation est refusé](assets/l06-05-simulated-replay.png)

Chaque décision est instrumentée — compteurs Prometheus et traces OTel visibles dans Grafana → Explore → Tempo :

![Métriques Prometheus — chaque décision de la passerelle est comptée](assets/l06-05-metrics.png)
![Grafana/Tempo — traces de l'agent filtrées sur POST /agent/run](assets/l06-05-grafana-traces.png)
![Grafana/Tempo — waterfall des spans d'un POST /agent/run](assets/l06-05-grafana-waterfall.png)

Le guide détaillé et les consignes apprenant sont dans [`docs/lab-guide.md`](docs/lab-guide.md) (version de référence en anglais). Pour le déploiement complet de la stack (Vault, LLM souverain, reranker, observabilité), voir [`docs/deployment-guide.md`](docs/deployment-guide.md). Les limites de sécurité, le threat model et les critères de validation sont documentés dans `docs/`.

**Important :** le planificateur par défaut est un simulateur déterministe (`AGENT_PLANNER=llm` active un vrai endpoint compatible OpenAI). Le transfert bancaire est simulé (`SIMULATED_ONLY`). Le mécanisme d'identité, le Vault en mode dev et le stockage SQLite sont réservés à ce laboratoire et ne doivent pas être exposés en production.
