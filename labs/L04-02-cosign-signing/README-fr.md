# L04-02 — Signature et vérification d'artefacts avec Cosign

> 🌐 Langue : **Français** · [Read the English version](README.md)

> **Statut :** BUILDING (CI réussie ; validation VM à compléter) · Praticien · 90 minutes

## 1. Scénario métier

SecureBank doit prouver que l'artefact exact destiné à la release porte une signature associée à une identité approuvée par la politique de release. Il faut également comprendre qu'une signature valide ne prouve pas que l'artefact est inoffensif.

> 🚀 **Projet de release — Phase 4/5 — Confiance de la chaîne d'approvisionnement.** Un SBOM décrit le contenu ; une signature le *lie* à une identité de signature. Signez le digest exact de l'archive image avec Cosign (keyless dans la CI, paire de clés locale sur VM) et prouvez qu'une altération est rejetée. **Entrées :** `securebank-image.tar` + SBOM. **Livrables :** `signing-policy.json` + preuve `Verified OK` — réutilisés dans les preuves de release de L04-03. Consultez le [scénario complet du projet](../../docs/scenario-based-labs.md).

## 2. Mission

Signer l'artefact de formation exporté exact, vérifier l'intégrité du payload et l'identité du signataire, rejeter une altération et expliquer les implications de confidentialité du journal de transparence.

> 📦 **Livrables attendus :**
> - `practice/signing-policy.json` — politique liant le digest exact à l'identité ;
> - `practice/securebank-image.sigstore.json` — bundle de signature ;
> - `practice/verification-evidence.txt` — preuve `Verified OK` ;
> - `practice/validation-evidence.txt` — sortie du correcteur.

> 🔗 **Dépendance :** L04-01 (`reports/securebank-image.tar` + image). **Suite :** la signature vérifiée devient une preuve `signature.*` dans le bundle de release L04-03 et le manifeste L05-02.

## 3. Objectifs pédagogiques

- Distinguer digest, signature, identité de certificat et émetteur (issuer).
- Utiliser la signature keyless Cosign avec une identité de workflow contrainte.
- Rejeter les payloads altérés et les incohérences d'identité.
- Expliquer les preuves publiques de transparence Sigstore et leurs implications pour la confidentialité.

## 4. Architecture et frontières de confiance

```mermaid
flowchart LR
  Artifact[Archive image SecureBank exportée] --> Sign[Signataire Cosign keyless]
  OIDC[Identité GitHub OIDC] --> Sign
  Sign --> Bundle[Bundle Sigstore + preuve Rekor]
  Artifact --> Verify[Vérificateur à identité contrainte]
  Bundle --> Verify
  Policy[Identité attendue + issuer] --> Verify
  Verify -->|valide| Accept[Preuve d'intégrité acceptée]
  Verify -->|invalide / altéré| Reject[Rejet]
```

Le fournisseur d'identité du workflow et le service de transparence sont des dépendances de confiance externes. Le bundle est un matériel de vérification public, pas un espace privé de stockage de preuves.

## 5. Prérequis

- Export Docker/Buildx.
- Cosign **3.1.6** (référence CI épinglée et vérifiée par checksum).
- GitHub OIDC dans la CI ou paire de clés locale jetable.
- Outils SHA-256.
- Artefacts synthétiques de formation.

### Installer Cosign sur une VM Linux propre

```bash
cd /tmp
curl -fsSLO https://github.com/sigstore/cosign/releases/download/v3.1.6/cosign-linux-amd64
curl -fsSLO https://github.com/sigstore/cosign/releases/download/v3.1.6/cosign_checksums.txt
grep "cosign-linux-amd64$" cosign_checksums.txt | sha256sum -c -   # doit afficher : OK
sudo install -o root -g root -m 0755 cosign-linux-amd64 /usr/local/bin/cosign
cosign version | grep GitVersion                               # attendu : v3.1.6
```

**Explication commande par commande :**
- `cd /tmp` utilise un répertoire temporaire pour le téléchargement.
- `curl -fsSLO` télécharge le binaire et le fichier de checksums ; `-f` échoue sur une réponse HTTP en erreur, `-sS` réduit la sortie tout en conservant les erreurs et `-O` conserve le nom distant.
- `grep` sélectionne la ligne du checksum correspondant au binaire Linux AMD64.
- `sha256sum -c -` lit la ligne de checksum depuis l'entrée standard et vérifie le fichier téléchargé. La sortie doit être `OK`.
- `sudo install` installe le binaire avec propriétaire root, groupe root et permissions 0755.
- `cosign version` affiche la version installée ; `grep GitVersion` extrait la ligne de version.

> ⚠️ Si le checksum ne correspond pas, n'installez pas le binaire. Ne contournez jamais cette vérification.

## 6. Environnement de départ

- Archive exportée : `reports/securebank-image.tar`. Si elle n'existe pas, créez-la depuis l'image durcie construite dans L04-01 :

  ```bash
  mkdir -p reports
  docker save securebank-api:hardened-ci -o reports/securebank-image.tar
  ```

  **Explication :** `docker save` exporte l'image locale dans une archive tar ; `-o` définit le chemin de sortie. L'archive est le payload exact qui sera signé dans ce parcours.

- Sortie du bundle : `reports/securebank-image.sigstore.json`.
- L'identité de certificat attendue doit inclure le dépôt exact, le chemin du workflow et la référence Git.
- N'utilisez jamais de clés de production et ne publiez pas les images des apprenants dans des registres publics.

## 7. LEARN — Comprendre le contexte

Le flux de requêtes que cet atelier sécurise :

```mermaid
sequenceDiagram
    participant CI as Runner CI
    participant C as Cosign
    participant FS as Fulcio + Rekor
    participant V as Vérificateur
    CI->>C: signe l'artefact (keyless)
    C->>FS: identité OIDC → cert éphémère + journal transparence
    FS-->>C: bundle de signature
    V->>C: verify (identité + émetteur + sha256)
    alt identité conforme à la politique
        C-->>V: vérifié — artefact de confiance
    else non conforme
        C-->>V: rejeté
    end
```

Un digest identifie des octets. Une signature lie un signataire ou une clé à ces octets selon un modèle de confiance. La vérification doit contraindre l'identité du signataire et l'émetteur ; une validité cryptographique sous une identité non contrainte est insuffisante.

Une signature valide ne prouve pas que l'artefact ne contient aucune vulnérabilité.

- **Digest :** empreinte du contenu exact.
- **Signature :** preuve cryptographique reliant un contenu à une clé/identité selon le mécanisme utilisé.
- **Identité de certificat :** identité présentée par le certificat issu du flux keyless.
- **Issuer :** fournisseur qui a émis le jeton d'identité OIDC.
- **Bundle Sigstore :** données nécessaires à la vérification, avec les éléments de transparence associés.

> 📝 **Variante du support (lab 04.3) :** le support pousse l'image vers un registre local (`localhost:5000/d2-app@sha256:...`) et signe la **référence par digest** avec une paire de clés Cosign. C'est le parcours local à clé de cet atelier : la référence de registre est interchangeable avec l'archive tar exportée si le même digest SHA-256 est signé et vérifié.

## 8. BUILD — Travaux étape par étape

### Tâche 1 — Initialiser `practice/signing-policy.json` avec des contraintes d'identité exactes

- **Répertoire de travail :** racine du dépôt.
- **Fichier cible :** `labs/L04-02-cosign-signing/practice/signing-policy.json` (à créer).

1. **Créer une branche de pratique et calculer le SHA-256 de l'artefact.**

   ```bash
   cd "$(git rev-parse --show-toplevel)"
   git stash push -m "wip: modifications accidentelles"   # neutralise les modifications accidentelles pour ne pas bloquer le checkout (sans effet si propre)
   git checkout main && git pull   # synchronise le contenu du cours à jour
   git switch -c practice/L04-02 2>/dev/null || git switch practice/L04-02   # crée ou reprend votre branche
   git merge main --no-edit   # y reporte les derniers correctifs
   mkdir -p "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice"
   sha256sum reports/securebank-image.tar
   ```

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


   **Explication :**
   - `git checkout main && git pull` synchronise le contenu du cours ; `git switch -c ... || git switch ...` cree ou reprend votre branche ; `git merge main` y reporte les derniers correctifs.
   - `mkdir -p` crée le répertoire de travail.
   - `sha256sum` calcule l'empreinte exacte de l'archive. Copiez les 64 caractères hexadécimaux dans la politique.

2. **Créer `practice/signing-policy.json`.**

   Le document doit épingler `artifact_sha256`, une `certificate_identity` exacte (sans wildcard `*`) et `certificate_oidc_issuer` (`https://token.actions.githubusercontent.com`) :

   Copiez ce code dans `practice/signing-policy.json` :

   ```json
   {
     "artifact_sha256": "<64-hex-sha256>",
     "certificate_identity": "https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main",
     "certificate_oidc_issuer": "https://token.actions.githubusercontent.com"
   }
   ```

   ```bash
   code "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json"   # VS Code : collez → Ctrl+S (ou : nano "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json")
   ```

   <details>
   <summary>⚡ **Raccourci** — écrire le fichier sans éditeur (digest calculé pour vous)</summary>

   ```bash
   DIGEST="$(sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar" | cut -d' ' -f1)"
   cat > "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/signing-policy.json" <<EOF
   {
     "artifact_sha256": "$DIGEST",
     "certificate_identity": "https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main",
     "certificate_oidc_issuer": "https://token.actions.githubusercontent.com"
   }
   EOF
   ```

   </details>

   **Explication :**
   - Remplacez `<64-hex-sha256>` par la valeur réellement calculée.
   - Remplacez `OWNER/REPOSITORY` par le dépôt autorisé.
   - Le chemin de workflow et la référence doivent correspondre à l'identité attendue par votre politique.
   - N'utilisez pas de wildcard : une politique trop large pourrait accepter un workflow ou dépôt non autorisé.

### Tâche 2 — Signer et vérifier l'archive exportée (keyless CI ou paire locale jetable)

- **Fichiers cibles :** `practice/securebank-image.sigstore.json` et `practice/verification-evidence.txt`.

#### Parcours keyless dans la CI autorisée

```bash
cosign sign-blob --yes --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" reports/securebank-image.tar
EXPECTED_IDENTITY="https://github.com/OWNER/REPOSITORY/.github/workflows/academy-quality.yml@refs/heads/main"
cosign verify-blob reports/securebank-image.tar \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  --certificate-identity "$EXPECTED_IDENTITY" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  2>&1 | tee "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/verification-evidence.txt"
```

**Explication :**
- `cosign sign-blob` signe le contenu du fichier fourni.
- `--yes` confirme automatiquement l'opération interactive dans le contexte autorisé.
- `--bundle` indique où écrire les éléments Sigstore nécessaires à la vérification.
- `EXPECTED_IDENTITY` définit l'identité de certificat attendue.
- `cosign verify-blob` vérifie la signature associée à l'archive.
- `--certificate-identity` impose l'identité exacte du certificat.
- `--certificate-oidc-issuer` impose l'émetteur OIDC attendu.
- `2>&1` redirige stderr vers stdout avant le pipe ; `tee` affiche et enregistre la preuve.

> ⚠️ **Détail important :** `Verified OK` est écrit sur **stderr**. La redirection `2>&1` avant `tee` est donc nécessaire. Sans elle, le fichier de preuve peut être vide et le correcteur échouer.

#### Alternative locale avec paire de clés jetable

À utiliser si GitHub OIDC n'est pas disponible, par exemple sur une VM de laboratoire. Ce parcours démontre les mécanismes cryptographiques, mais ne crée pas une identité d'entreprise de confiance.

```bash
cd "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice"
COSIGN_PASSWORD=<throwaway-password> cosign generate-key-pair
COSIGN_PASSWORD=<throwaway-password> cosign sign-blob --yes --key cosign.key \
  --bundle securebank-image.sigstore.json ../../../reports/securebank-image.tar
cosign verify-blob --key cosign.pub --bundle securebank-image.sigstore.json \
  ../../../reports/securebank-image.tar 2>&1 | tee verification-evidence.txt
```

**Explication :**
- `COSIGN_PASSWORD` fournit le mot de passe temporaire protégeant la clé privée. Utilisez un secret jetable, ne le commitez pas et ne l'inscrivez pas dans un journal partagé.
- `cosign generate-key-pair` génère `cosign.key` (privée) et `cosign.pub` (publique).
- `--key cosign.key` sélectionne la clé privée pour signer.
- `--key cosign.pub` sélectionne la clé publique pour vérifier.
- Les chemins relatifs remontent depuis le répertoire `practice` vers l'archive `reports/securebank-image.tar`.

Le sujet signé dans cet exercice est une archive exportée, et non le digest d'un manifeste OCI dans un registre.

## 9. VALIDATE — Auto-évaluation automatisée

**Questions de compréhension — répondez avant le correcteur :**

1. Une signature est vérifiée avec `Verified OK` : que cela prouve-t-il et que cela ne prouve-t-il **pas** concernant la sécurité de l'artefact ?
2. Pourquoi `certificate_identity` doit-elle être exacte (sans `*`) plutôt qu'un wildcard large ?

Lancez le correcteur local depuis la racine du dépôt :

```bash
python3 "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/validation/verify.py" --target practice \
  | tee "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/validation-evidence.txt"
```

<badge color="success">Sortie attendue</badge>

```text
[PASS] Task 1 — signing-policy.json pins exact 64-hex SHA-256
[PASS] Task 1 — signing-policy.json constrains exact OIDC identity & issuer (no wildcards)
[PASS] Task 2 — verification-evidence.txt records 'Verified OK' without private key material
LAB SCORE: 3/3 PASS
```

Consignez :
- SHA-256 de l'artefact ;
- version Cosign et checksum du binaire ;
- identité attendue ;
- issuer OIDC ;
- résultat de vérification ;
- hash du bundle.

Vérifiez que le payload original exact est accepté et qu'une identité différente ou un payload modifié est rejeté.

## 10. BREAK — Panne contrôlée

### Panne A — Payload altéré

**Étape 1 — Copiez l'archive et ajoutez un marqueur :**

```bash
cp "$(git rev-parse --show-toplevel)/reports/securebank-image.tar /tmp/tampered.tar
echo "TAMPERED" >> /tmp/tampered.tar
```

**Étape 2 — Vérifiez la copie altérée avec le bundle d'origine :**

```bash
cosign verify-blob --key "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/cosign.pub" \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  /tmp/tampered.tar; echo "exit=$?"
```

**Explication :**
- `cp` crée une copie temporaire de l'archive signée.
- `echo` ajoute des octets au fichier copié ; le contenu n'est donc plus identique au payload signé.
- `cosign verify-blob` vérifie la copie altérée avec le bundle d'origine.
- `echo "exit=$?"` affiche le code de sortie de la vérification.

**Résultat attendu :** `failed to verify signature: invalid signature` — le digest ne correspond plus aux octets signés.

### Panne B — Identité incorrecte

Relancez `verify-blob` en définissant `--certificate-identity` sur un autre dépôt ou workflow. La vérification doit échouer avec une incohérence d'identité, même si la signature est cryptographiquement valide.

Ne modifiez pas la politique de référence pour faire accepter l'identité incorrecte.

## 11. FIX — Diagnostic et remédiation

**Étape 1 — Restaurez l'artefact exact depuis le build de confiance** — son hash doit correspondre à `artifact_sha256` dans `signing-policy.json` :

```bash
sha256sum "$(git rev-parse --show-toplevel)/reports/securebank-image.tar
```

**Étape 2 — Relancez la vérification contrainte par l'identité sur l'artefact intact** (régénérez le bundle uniquement via le workflow de signature autorisé si les octets changent) :

```bash
cosign verify-blob --key "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/cosign.pub" \
  --bundle "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/securebank-image.sigstore.json" \
  "$(git rev-parse --show-toplevel)/reports/securebank-image.tar
```

**Attendu :** `Verified OK`.

**Étape 3 — Nettoyez la copie altérée :**

```bash
rm -f /tmp/tampered.tar
```

**Résultat attendu :** le hash de l'archive correspond à `artifact_sha256` dans `signing-policy.json` et Cosign affiche `Verified OK` pour le parcours local à clé.

Ne réutilisez jamais un bundle non fiable ou obsolète. Si les octets de l'artefact changent, le bundle ne correspond plus à cet artefact.

## 12. EXPLAIN — Raisonnement d'ingénierie

Expliquez :
- ce que la signature prouve ;
- ce qu'elle ne prouve pas ;
- pourquoi les contraintes d'issuer et d'identité sont essentielles ;
- pourquoi les métadonnées de transparence keyless sont publiques et append-only.

Distinguez l'intégrité du payload, l'identité du signataire, la confiance accordée à cette identité et l'assurance de sécurité du contenu.

## 13. CHALLENGE — Ingénierie autonome

Concevez une politique de vérification pour une deuxième identité de workflow. Démontrez :
- l'acceptation de l'identité exacte autorisée ;
- le rejet d'un dépôt différent ;
- le rejet d'un workflow différent ;
- le rejet d'une référence Git différente ;
- le rejet d'un issuer différent.

Fournissez les commandes, les résultats observés et les preuves assainies. N'élargissez pas la politique pour faire passer les cas négatifs.

## 14. SOLUTION — Implémentation de référence

Le workflow Academy utilise Cosign 3.1.6 épinglé par checksum, une identité de certificat exacte et l'issuer OIDC GitHub. Une alternative hors ligne formateur peut utiliser une paire de clés jetable, mais elle démontre uniquement les mécanismes et ne crée pas une confiance d'identité d'entreprise.

## 15. CLEANUP — Nettoyage

Supprimez les clés privées jetables, le matériel de mot de passe, les données de registre local, les copies altérées et les artefacts temporaires. Conservez uniquement les preuves publiques de vérification assainies.

Rappelez-vous que les entrées publiées dans Rekor ne peuvent pas être supprimées. N'y publiez aucune donnée confidentielle.

Exemples de contrôles :

```bash
rm -f "$(git rev-parse --show-toplevel)/labs/L04-02-cosign-signing/practice/cosign.key"
rm -f /tmp/tampered.tar
git status --short
```

Ne supprimez pas les preuves publiques nécessaires à la remise. Vérifiez qu'aucune clé privée ni aucun mot de passe n'a été ajouté au dépôt.

## 16. Liste de contrôle des preuves

- [ ] Digest de l'artefact et type exact du sujet consignés.
- [ ] Version Cosign et checksum du binaire consignés.
- [ ] Identité du signataire et issuer OIDC contraints exactement.
- [ ] Signature valide acceptée ; altération et incohérence d'identité rejetées.
- [ ] Implications de transparence et de confidentialité expliquées.
- [ ] Aucun secret ni aucune métadonnée confidentielle publié.
- [ ] Clés/artefacts temporaires supprimés et preuves hachées.

## 17. Dépannage

| Symptôme | Preuve à examiner | Cause probable | Correction / prévention |
|---|---|---|---|
| Jeton OIDC indisponible | Permissions et journaux du workflow | Permission `id-token` absente ou événement non pris en charge | Utiliser un contexte de workflow de confiance et la permission minimale nécessaire |
| Identité refusée | Identité du certificat affichée | Attente incorrecte sur dépôt/workflow/ref | Faire correspondre l'identité exacte ; ne pas utiliser de wildcard |
| Bundle absent | Sortie Cosign | Étape de signature en échec ou chemin différent | Vérifier le chemin de sortie et le résultat du job de signature |
| Altération acceptée de façon inattendue | Hashes artefact/bundle | Mauvais fichier vérifié | Comparer les chemins et SHA-256 exacts ; tester la copie réellement modifiée |

## 18. Validation sur VM réelle

<badge color="warning">G3 — Non exécuté sur snapshots propres</badge>

**État actuel : NON EXÉCUTÉ sur un snapshot Ubuntu 24.04 propre et un snapshot Windows 11 + WSL2 + Docker Desktop.**

Validez les mécanismes de paire de clés locale jetable sur les deux snapshots lorsque cela est pris en charge. Exécutez la signature keyless uniquement dans le workflow GitHub OIDC autorisé.

Consignez l'artefact exact, la version Cosign, l'identité/issuer, le rejet de l'altération, le nettoyage et les hashes. Ne revendiquez pas un comportement CI keyless Windows sur la seule base d'une CI Linux.

### Exécution enregistrée — 07/12/2026 (profil VM de laboratoire)

**WS-LINUX-2604 (VM OVH `devsecops`, Ubuntu 26.04 LTS, x86_64, 4 vCPU/15 GB) : PASS — correcteur 3/3 PASS sur le commit `9320386`.** Le parcours apprenant complet a été exécuté : installation/configuration, build, exécution, tests, correcteur et récupération après panne contrôlée lorsque définie. Les preuves de commandes et sorties sont disponibles dans `~/evidence/L04-02/run-log.txt` sur l'hôte de laboratoire.

Attention : il s'agit d'une VM persistante, et non d'un snapshot propre restauré. Cette exécution valide la répétition mécanique du profil Linux, mais ne satisfait pas le critère strict du snapshot propre.

**WS-WIN11-WSL2 : NON EXÉCUTÉ.** L'atelier reste **BUILDING** jusqu'à l'exécution du profil Windows 11 + WSL2 + Docker Desktop.

## Définition de terminé (Definition of Done)

L'artefact exact est vérifié sous une politique d'identité explicite, les altérations et incohérences d'identité sont rejetées, les risques de transparence sont compris et le nettoyage est terminé.
