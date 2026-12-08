# L04-03 — Provenance de build et vérification des attestations

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · Praticien · 90 minutes

## 1. Scénario métier

SecureBank doit disposer de preuves décrivant comment un artefact de release a été construit, quelle révision du code source l'a produit et quel workflow/builder a émis cette déclaration.

> 🚀 **Projet de release — Phase 4/5 — Confiance de la chaîne d'approvisionnement.** Qui a construit cet artefact, quand et à partir de quel commit ? Analysez la provenance SLSA vérifiée dans le fichier release-evidence.json et appliquez la politique de release : un digest ou une révision incorrecte doit provoquer un échec fermé. **Entrées :** artefact signé + provenance. **Livrables :** release-evidence.json + release-policy.json — les entrées de confiance contrôlées par L04-04 dans le cluster. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Générer et vérifier indépendamment une attestation de provenance SLSA GitHub pour l'artefact exporté exact, puis imposer le digest du sujet, la révision source et l'identité du workflow.

> 📦 **Livrables attendus :**
> - practice/provenance-verification.json — rapport du vérificateur ;
> - practice/provenance-evidence.json — sortie normalisée de l'analyseur ;
> - practice/release-evidence.json + practice/release-policy.json ;
> - practice/validation-evidence.txt — sortie du correcteur.

> 🔗 **Dépendances :** L04-01 (hashes SBOM) + L04-02 (preuves de signature). **Suite :** release-evidence.json devient le gate de promotion consommé par le manifeste du capstone L05-02.

## 3. Objectifs pédagogiques

- Expliquer le sujet (subject), le prédicat (predicate), le builder et les dépendances source d'une provenance.
- Générer une attestation avec des permissions de workflow minimales.
- Vérifier le dépôt, le workflow signataire et la référence source.
- Valider le digest du sujet et la révision source avant l'évaluation de la politique de release.

## 4. Architecture et frontières de confiance

~~~mermaid
flowchart LR
  Source[Révision source protégée] --> Build[Workflow de build de confiance]
  Build --> Artifact[Archive image exportée]
  Build --> Attest[Génération de l'attestation]
  Artifact --> Attest
  Attest --> Store[Service d'attestation]
  Artifact --> Verify[Vérificateur indépendant]
  Store --> Verify
  Policy[Dépôt / ref / workflow / digest attendus] --> Verify
  Verify --> Decision[Décision de preuve de release]
~~~

Le workflow de build constitue une frontière de confiance. La provenance n'est fiable que dans la mesure où l'identité du builder, les protections du workflow et la politique de vérification le sont.

## 5. Prérequis

- GitHub CLI avec le support des attestations.
- Permissions GitHub Actions OIDC/attestation autorisées.
- Archive exportée reports/securebank-image.tar.
- Dépôt, ref et commit attendus.
- Analyseur de preuves du Module 04.

Dans le workflow CI, les permissions nécessaires comprennent notamment contents: read, id-token: write et attestations: write, conformément au parcours de génération d'attestation utilisé.

Vérifiez les versions et le contexte :

~~~bash
gh --version
git rev-parse HEAD
git remote -v
~~~

Consignez le dépôt et le SHA complet réellement utilisés. Ne supposez pas que la branche locale, la ref du workflow et le commit de l'artefact sont identiques.

## 6. Environnement de départ

- scripts/module-04/attestation_evidence.py — analyseur du rapport de vérification ;
- scripts/module-04/release_policy.py — évaluation de la politique de release ;
- workflow CI de référence : .github/workflows/academy-quality.yml ;
- sujet de l'attestation : archive image exportée.

Ne renommez pas cette archive en manifeste OCI de registre : le sujet de cet atelier est l'archive tar exportée.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant B as Builder
    participant A as Attestation (SLSA)
    participant R as Journal Rekor
    participant V as Vérificateur
    B->>A: entrées du build : dépôt + révision + étapes
    A->>R: provenance signée
    V->>A: vérifie artefact ↔ provenance
    A-->>V: identité builder + source_revision concordants
    V-->>V: décision de confiance — construit où déclaré ?
```

Une attestation est une déclaration signée à propos d'un sujet et d'un prédicat. La provenance décrit l'origine et le processus de build.

Trouver une attestation ne suffit pas. Il faut vérifier :
- l'identité du workflow signataire ;
- le dépôt source ;
- la référence source ;
- le digest du sujet ;
- l'identité du builder.

Le **subject** identifie l'artefact auquel la déclaration se rapporte. Le **predicate** porte les informations de provenance. Le **builder** représente l'identité du système ou du processus qui a exécuté le build.

Une provenance est une déclaration dont la confiance dépend du mécanisme de signature, du builder, des protections du workflow et des contraintes du vérificateur. Elle ne prouve pas à elle seule que le code est sûr.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Vérifier la provenance et extraire des preuves normalisées dans practice/

- **Répertoire de travail :** racine du dépôt.
- **Fichiers cibles :** `labs/L04-03-provenance-attestations/practice/release-evidence.json` et release-policy.json (à créer), ainsi que les rapports intermédiaires.

1. **Créer une branche de pratique et vérifier l'attestation avec GitHub CLI.**

   La commande de vérification doit être exécutée dans le contexte GitHub autorisé :

   ~~~bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L04-03 2>/dev/null || git switch practice/L04-03   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice"
   gh attestation verify reports/securebank-image.tar \
     --repo OWNER/REPOSITORY \
     --signer-workflow OWNER/REPOSITORY/.github/workflows/academy-quality.yml \
     --source-ref "$GITHUB_REF" \
     --format json > "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json"
   ~~~

   **Explication :**
   - gh attestation verify vérifie les attestations associées au fichier fourni.
   - Le premier argument est le sujet exact : reports/securebank-image.tar.
   - --repo contraint le dépôt attendu.
   - --signer-workflow contraint le workflow signataire.
   - --source-ref contraint la référence source attendue.
   - --format json demande un rapport structuré.
   - > écrit le résultat dans provenance-verification.json.

   Remplacez OWNER/REPOSITORY par le dépôt autorisé. GITHUB_REF doit être défini dans le contexte du workflow ; dans un terminal local, fournissez la ref exacte attendue plutôt que de laisser une variable vide.

2. **Analyser le rapport vérifié et extraire les éléments de provenance.**

   ~~~bash
   python3 scripts/module-04/attestation_evidence.py \
     --report "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" \
     --artifact reports/securebank-image.tar \
     --repository "$GITHUB_REPOSITORY" \
     --revision "$GITHUB_SHA" \
     --ref "$GITHUB_REF" \
     --workflow-path ".github/workflows/academy-quality.yml" \
     --output "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json"
   ~~~

   **Explication des arguments :**
   - --report indique le rapport produit par le vérificateur contraint.
   - --artifact indique le fichier dont le digest doit correspondre au sujet de l'attestation.
   - --repository indique le dépôt source attendu.
   - --revision indique le SHA de commit attendu.
   - --ref indique la référence Git attendue.
   - --workflow-path indique le chemin exact du workflow de build.
   - --output définit le fichier JSON normalisé à produire.

   **Limite fondamentale :** l'analyseur ne réalise pas lui-même la vérification cryptographique. Il consomme le résultat du vérificateur contraint qui a réussi. Ne lui fournissez pas un rapport arbitraire en le présentant comme une attestation vérifiée.

3. **Construire release-evidence.json et release-policy.json.**

   Le schéma attendu, contrôlé par scripts/module-04/release_policy.py, est fail-closed.

   Exemple de structure — remplacez toutes les valeurs indicatives par les valeurs calculées et vérifiées :

   ~~~json
   {
     "artifact": {"digest": "sha256:<64-hex du fichier reports/securebank-image.tar>"},
     "source": {"repository": "OWNER/REPOSITORY", "revision": "<40-hex commit>"},
     "sboms": {
       "cyclonedx_sha256": "<64-hex>",
       "spdx_sha256": "<64-hex>",
       "subject_digest": "sha256:<même digest artefact>"
     },
     "signature": {
       "verified": true,
       "subject_digest": "sha256:<même digest>",
       "signer_identity": "<identité CI exacte>",
       "issuer": "https://token.actions.githubusercontent.com",
       "verifier": "cosign verify-blob",
       "verifier_version": "v3.1.6"
     },
     "provenance": {
       "verified": true,
       "subject_digest": "sha256:<même digest>",
       "source_repository": "OWNER/REPOSITORY",
       "source_revision": "<commit>",
       "builder_identity": "<builder id issu de la sortie de l'analyseur>",
       "issuer": "https://token.actions.githubusercontent.com",
       "verifier": "gh attestation verify",
       "verifier_version": "<version gh>"
     }
   }
   ~~~

   Dans release-policy.json, définissez un seul bloc expected contenant les valeurs attendues auxquelles les preuves doivent correspondre exactement :

   ~~~json
   {
     "expected": {
       "artifact_digest": "sha256:<même digest>",
       "source_repository": "OWNER/REPOSITORY",
       "source_revision": "<commit>",
       "signer_identity": "<même identité>",
       "builder_identity": "<même builder>",
       "issuer": "https://token.actions.githubusercontent.com"
     }
   }
   ~~~

   <details>
   <summary>⚡ **Raccourci** — générer `release-policy.json` sans éditeur (digest + commit calculés pour vous)</summary>

   ```bash
   DIGEST="sha256:$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
   COMMIT="$(git rev-parse HEAD)"
   cat > "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/release-policy.json" <<EOF
   {"expected": {"artifact_digest": "$DIGEST", "source_repository": "OWNER/REPOSITORY", "source_revision": "$COMMIT", "signer_identity": "<exact CI identity>", "builder_identity": "<builder id from parser output>", "issuer": "https://token.actions.githubusercontent.com"}}
   EOF
   code "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/release-policy.json"   # remplacez OWNER/REPOSITORY + les deux <…>
   ```

   </details>

   **Règles de construction :**
   - Renseignez signature.* à partir de la vérification L04-02.
   - Renseignez provenance.* à partir de provenance-evidence.json.
   - Reprenez les hashes CycloneDX/SPDX depuis les preuves L04-01.
   - N'affirmez jamais manuellement qu'une vérification a réussi si elle n'a pas été exécutée.
   - Le digest doit être identique dans l'artefact, les SBOM, la signature, la provenance et la politique.

### Parcours VM hors ligne — sans GitHub OIDC

Sur une VM propre, gh attestation verify ne peut pas exécuter le parcours keyless GitHub si aucun contexte d'identité/attestation GitHub n'est disponible. La portée VM est donc limitée à la **mécanique de l'analyseur et aux cas négatifs** ; elle ne constitue pas une vérification cryptographique d'attestation.

1. Écrivez practice/provenance-verification.json sous la forme d'un rapport **synthétique** conforme à la structure gh attestation verify --format json : un tableau JSON contenant des objets {"verificationResult": {"statement": {...SLSA v1...}}}. Consultez tests/test_module04_attestation_evidence.py pour la structure exacte.
2. Liez le digest du sujet au SHA-256 réel de reports/securebank-image.tar et marquez clairement le document comme synthétique, par exemple avec un champ _synthetic.
3. Exécutez attestation_evidence.py sur ce rapport : l'analyseur doit faire correspondre exactement le digest du sujet, le dépôt/commit source, le chemin du workflow et l'identité du builder.
4. Indiquez dans les preuves qu'il s'agit d'une répétition mécanique, et non d'une attestation vérifiée cryptographiquement.
5. Exécutez la panne contrôlée ci-dessous : modifiez le digest du sujet ou la révision et confirmez que l'analyseur rejette avec matched=0.

<details>
<summary>💡 Astuce — conserver le marqueur synthétique dans le JSON</summary>

Ajoutez le champ "_synthetic": "LAB VM REHEARSAL — no cryptographic verification performed" au rapport. attestation_evidence.py parcourt l'arbre JSON à la recherche des clés statement ; les champs supplémentaires au niveau supérieur permettent de conserver cette indication sans modifier la structure de la déclaration.

</details>

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. attestation_evidence.py a réussi : pourquoi le guide précise-t-il toujours qu'il ne s'agit **pas** d'un vérificateur cryptographique ?
2. Quel champ unique lie la déclaration de provenance à *votre* build exact, et pas simplement à n'importe quel build du dépôt ?

Évaluez practice/release-evidence.json par rapport à practice/release-policy.json avec le correcteur local :

~~~bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/validation-evidence.txt"
~~~

<badge color="success">Sortie attendue</badge>

~~~text
[PASS] Task 1 — release_policy.py passes on practice/release-evidence.json & release-policy.json
LAB SCORE: 1/1 PASS
~~~

Exigez une déclaration SLSA v1 attendue, un digest SHA-256 de sujet correspondant, le dépôt et le commit source attendus, le dépôt/ref/chemin du workflow attendus et l'identité du builder attendue.

Conservez la sortie du vérificateur, celle de l'analyseur, le hash de l'artefact, les versions des outils et le commit exact.

## 10. BREAK — Panne contrôlée

Modifiez une copie du rapport, une déclaration à la fois, et prouvez que chaque incohérence est rejetée :

**Étape 1 — Copiez le rapport et altérez une déclaration :**

~~~bash
cp "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" /tmp/bad.json

# Panne A — digest de sujet différent :
python3 - <<'PYEOF'
import json
r=json.load(open("/tmp/bad.json"))
r[0]["verificationResult"]["statement"]["subject"][0]["digest"]["sha256"]="0"*64
json.dump(r,open("/tmp/bad.json","w"))
PYEOF
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/attestation_evidence.py --report /tmp/bad.json \
  --artifact "$(git rev-parse --show-toplevel)/reports/securebank-image.tar \
  --repository OWNER/REPOSITORY --revision <commit> --ref refs/heads/main \
  --workflow-path .github/workflows/academy-quality.yml --output /tmp/x.json; echo "exit=$?"
~~~

**Étape 2 — Répétez séparément pour chaque déclaration** — `gitCommit` différent, `workflow.path` incorrect, `builder.id` étranger — chaque incohérence doit provoquer un échec fermé.

**Explication :**
- cp conserve le rapport original et crée une copie temporaire.
- Le bloc Python remplace le digest SHA-256 du sujet par 64 zéros dans la copie.
- L'analyseur compare ensuite la déclaration au digest réel de l'archive et aux contraintes source/workflow fournies.
- echo "exit=$?" affiche le code de sortie de l'analyseur.

**Résultat attendu :** REJECT ... matched=0.

Ne modifiez pas une attestation signée pour la présenter ensuite comme authentique.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Identifiez précisément la déclaration incohérente**, reconstruisez depuis la révision source protégée attendue et régénérez la provenance via le workflow de confiance.

**Étape 2 — Relancez la vérification contrainte sur votre vrai rapport :**

~~~bash
python3 "$(git rev-parse --show-toplevel)/scripts/module-04/attestation_evidence.py \
  --report "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-verification.json" \
  --artifact "$(git rev-parse --show-toplevel)/reports/securebank-image.tar \
  --repository OWNER/REPOSITORY --revision <commit> --ref refs/heads/main \
  --workflow-path .github/workflows/academy-quality.yml \
  --output "$(git rev-parse --show-toplevel)/labs/L04-03-provenance-attestations/practice/provenance-evidence.json"
~~~

**Résultat attendu :** l'analyseur accepte uniquement les déclarations dont les champs attendus correspondent à l'artefact et à la révision fournis.

Réévaluez l'ensemble du bundle de preuves après toute modification de l'artefact : un nouveau digest invalide toutes les déclarations aval qui étaient liées à l'ancien digest.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez pourquoi la provenance est une déclaration et non une preuve qu'un build est sûr, pourquoi l'identité du builder est essentielle, pourquoi l'analyseur n'est pas un vérificateur cryptographique et pourquoi les preuves doivent être liées à un seul digest immuable.

Distinguez les éléments cryptographiquement vérifiés, les champs normalisés par l'analyseur et les hypothèses qui restent à confirmer.

## 13. CHALLENGE — Ingénierie autonome

Rédigez une décision de promotion qui référence les preuves utilisées. Rejetez une déclaration de provenance issue d'un autre dépôt, workflow ou ref. Documentez séparément les déclarations vérifiées et les hypothèses.

Votre remise doit inclure au moins un cas positif et des cas négatifs démontrant le rejet d'une incohérence de dépôt, de révision, de workflow, de builder ou de digest.

## 14. SOLUTION — Implémentation de référence

Le workflow Academy, son action d'attestation épinglée et l'invocation gh attestation verify constituent la référence.

L'analyseur vérifie indépendamment les champs attendus uniquement après la réussite du vérificateur. Ne transmettez jamais un JSON arbitraire non vérifié à une décision de politique de release.

## 15. CLEANUP — Nettoyage

Supprimez les archives et rapports temporaires après conservation des preuves assainies. Ne conservez aucun identifiant, jeton ou clé privée dans le dossier de preuves.

~~~bash
rm -f /tmp/bad.json /tmp/x.json
git status --short
~~~

Vérifiez que les rapports synthétiques sont clairement identifiés et qu'aucune donnée d'authentification n'a été ajoutée au dépôt.

## 16. Liste de contrôle des preuves

- [ ] Digest de l'artefact et commit source consignés.
- [ ] Permissions du workflow et révision de l'action épinglée consignées.
- [ ] Vérification cryptographique contrainte réussie.
- [ ] Digest du sujet, dépôt/ref/commit source et chemin du workflow correspondants.
- [ ] Cas négatifs d'incohérence rejetés.
- [ ] Limites de l'analyseur expliquées.
- [ ] Preuves assainies, hachées et fichiers temporaires supprimés.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| Aucune attestation trouvée | Sortie gh et exécution du workflow | Étape d'attestation en échec ou chemin du sujet différent | Confirmer le chemin exact de l'artefact et le résultat du job |
| Vérification du signataire rejetée | Identité du workflow signataire | Incohérence workflow/dépôt/ref | Aligner l'identité attendue sur la politique de release de confiance |
| Digest du sujet différent | Hash de l'archive et déclaration | Artefact modifié après l'attestation | Reconstruire et attester l'artefact final exact |
| Analyseur rejette le prédicat | Détails JSON et chemin du schéma | Version de prédicat incorrecte ou rapport mal formé | Examiner la sortie du vérificateur ; ne pas contourner les champs requis |

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop.**

Exécutez les contrôles locaux de l'artefact/hash et les cas négatifs de l'analyseur sur les deux snapshots. L'attestation GitHub keyless reste une opération du workflow CI.

Consignez OS/build, commit exact, versions CLI, digest du sujet, contraintes de vérification, tests négatifs, nettoyage et preuves hachées. Ne déduisez pas la validation WSL2 du statut d'un runner Windows.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH devsecops, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 1/1 PASS sur le commit 9320386.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans ~/evidence/L04-03/run-log.txt sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

La déclaration de provenance est vérifiée cryptographiquement sous des contraintes d'identité exactes, tous les champs requis de sujet/source/workflow correspondent, les cas négatifs échouent en mode fail-closed et le nettoyage est vérifié.


   <details>
   <summary>Visualisez la stack — interface web Portainer (optionnel)</summary>
   
   ```bash
   # module-01-vault embarque Portainer ; tout autre lab utilise start-or-create :
   docker start data2ai-portainer 2>/dev/null || docker run -d --name data2ai-portainer --restart unless-stopped \
     -p 9000:9000 -p 9443:9443 -v /var/run/docker.sock:/var/run/docker.sock:ro -v portainer-data:/data \
     portainer/portainer-ce:lts --http-enabled
     docker logs data2ai-portainer 2>&1 | grep setup_token   # requis a la premiere connexion
     hostname -I | cut -d" " -f1   # IP de la VM pour acces depuis l'hôte
   ```
   
   Ouvrez `https://localhost:9443` dans la VM ou `https://<ip-de-la-vm>:9443` depuis l'hôte (IP affichée ci-dessus ; certificat auto-signé — acceptez l'avertissement). Alternative `localhost` à chaud : `vagrant ssh devsec -- -L 9443:localhost:9443`. À la première connexion, collez le `setup_token` affiché ci-dessus, puis créez le mot de passe admin. Tous les conteneurs du lab sont sous **Home -> local**.
   
   </details>

   > **Première connexion ?** Récupérez le token : `docker logs data2ai-portainer 2>&1 | grep setup_token`
