# L05-05 — Jenkins DevSecOps Pipeline with Docker Compose

**Phase 5/5 · Data2AI DevSecOps Academy**  
**Level:** Advanced lab · **Estimated duration:** 2–3 hours · **Execution:** Linux VM with Docker Compose

You are the platform engineer finalising the SecureBank release pipeline. Management has selected Jenkins because the auditor requires a self-hosted CI system that can operate in a restricted or air-gapped environment. Your task is to deploy Jenkins with Docker Compose and turn the security controls from the previous labs into mandatory pipeline gates.

The pipeline must not merely run scanners. It must stop when a required control fails, preserve verifiable evidence for every build, and require an explicit human decision before release promotion.

![alt text](assets/l05-05-jenkins-pipeline.gif)

> **Lab safety boundary:** this exercise mounts the host Docker socket into Jenkins. A process with access to that socket can obtain host-level control of the Docker Engine and may gain effective root-equivalent control of the VM. Use only the disposable lab VM. Do not reuse this topology for a shared or production Jenkins controller.

---

## Table of contents

- [Mission and scope](#mission-and-scope)
- [Learning objectives](#learning-objectives)
- [Architecture and trust boundaries](#architecture-and-trust-boundaries)
- [Pipeline design and release gates](#pipeline-design-and-release-gates)
- [Execution model: Docker sibling containers](#execution-model-docker-sibling-containers)
- [Vault runtime secret retrieval](#vault-runtime-secret-retrieval)
- [Artifact identity and audit evidence](#artifact-identity-and-audit-evidence)
- [Prerequisites](#prerequisites)
- [Starter environment](#starter-environment)
- [Clean VM run — from scratch](#clean-vm-run--from-scratch)
- [LEARN](#learn)
- [BUILD](#build)
  - [Task 1 — Start the Jenkins stack](#task-1--start-the-jenkins-stack)
  - [Task 2 — Seed Vault and configure Jenkins credentials](#task-2--seed-vault-and-configure-jenkins-credentials)
  - [Task 3 — Create the pipeline job](#task-3--create-the-pipeline-job)
  - [Task 4 — Execute the pipeline](#task-4--execute-the-pipeline)
- [VALIDATE](#validate)
- [BREAK](#break)
- [FIX](#fix)
- [EXPLAIN](#explain)
- [CHALLENGE](#challenge)
- [SOLUTION](#solution)
- [CLEANUP](#cleanup)
- [Evidence checklist](#evidence-checklist)
- [Troubleshooting](#troubleshooting)
- [Real VM validation](#real-vm-validation)
- [Security notes and production considerations](#security-notes-and-production-considerations)

---

## Mission and scope

### In scope

- Hardened container build patterns from **L02-02**.
- Secret-detection rules from **L03-01**.
- DAST patterns from **L03-03**.
- SBOM generation from **L04-01**.
- Vault deployment and runtime secret retrieval from **L01-01 / L01-04**.
- Cosign signing patterns from **L04-02**.

### Deliverable

A hardened declarative `Jenkinsfile` in `practice/Jenkinsfile`, supported by a Docker Compose environment and a per-build evidence set.

The pipeline must demonstrate:

1. Version- or digest-pinned tool images.
2. A stable, immutable identity for the built application image.
3. Runtime retrieval of application secrets from Vault.
4. Fail-closed security gates.
5. Per-stage evidence and a SHA-256 evidence manifest.
6. A human approval step before release promotion.

### Scenario

The target application is the SecureBank transaction API. See [`docs/scenario-based-labs.md`](docs/scenario-based-labs.md) for the wider scenario and its assets, trust boundaries, and threat assumptions.

---

## Learning objectives

By the end of this lab, you will be able to:

1. Deploy a self-hosted Jenkins controller with Docker Compose.
2. Explain the Docker-socket / sibling-container execution pattern and its security implications.
3. Implement security checks as pipeline gates that return a failing exit status.
4. Retrieve application secrets from Vault at runtime without storing those application secrets in Jenkins.
5. Capture build identity, scan output, SBOM and signing evidence.
6. Produce an evidence manifest that an auditor can independently verify.
7. Separate automated technical validation from human release authorisation.

---

## Architecture and trust boundaries

The Jenkins controller orchestrates the pipeline. It uses the host Docker Engine to start short-lived sibling containers for the security tools. The tool containers do not run inside the Jenkins container.

```mermaid
flowchart TB
    subgraph VM["DISPOSABLE LAB VM · LINUX GUEST"]
        subgraph HOST["HOST TRUST DOMAIN · DOCKER ENGINE"]
            subgraph JENKINS["JENKINS CONTROLLER CONTAINER"]
                direction LR
                UI["Jenkins Web UI<br/>127.0.0.1:8080"]
                PIPE["Declarative Pipeline<br/>Jenkinsfile"]
                CREDS[("Jenkins credentials<br/>vault-token · cosign-key")]
                HOME[("JENKINS_HOME<br/>Jobs · build history")]
                UI --> PIPE
                CREDS --> PIPE
                PIPE --> HOME
            end

            SOCKET["⚠ Docker socket<br/>/var/run/docker.sock<br/>Host-level control"]

            subgraph TOOLS["EPHEMERAL SIBLING CONTAINERS"]
                direction LR
                GL["Gitleaks<br/>Secret detection"]
                SEM["Semgrep<br/>SAST"]
                TRIVY["Trivy<br/>Image scan · SBOM"]
                VCLI["Vault CLI<br/>Runtime secret fetch"]
                COSIGN["Cosign<br/>Blob signing"]
            end

            subgraph DASTNET["DAST TARGET NETWORK"]
                direction LR
                ZAP["OWASP ZAP<br/>DAST scanner"]
                TARGET["Ephemeral SecureBank<br/>target container"]
                ZAP -->|"HTTP scan"| TARGET
            end

            REPO[("Host repository<br/>$REPO_ROOT · read-only")]
            EVID[("Evidence directory<br/>dedicated writable mount")]
            VAULT[("Vault server<br/>127.0.0.1:8200")]
        end
    end

    PIPE -->|"Docker API"| SOCKET
    SOCKET -->|"Create · execute · remove"| TOOLS
    SOCKET -->|"Create · execute · remove"| DASTNET
    REPO -.->|"Same absolute path · RO"| PIPE
    REPO -->|"Read-only source"| GL
    REPO -->|"Read-only source"| SEM
    REPO -->|"Build / scan input"| TRIVY
    EVID <-->|"Writable evidence exchange"| TOOLS
    EVID <-->|"DAST report"| DASTNET
    VCLI -->|"Vault API · host network"| VAULT
    CREDS -.->|"Stage-scoped authentication"| VCLI
    COSIGN -->|"Signature output"| EVID

    classDef controller fill:#dbeafe,stroke:#2563eb,color:#172554,stroke-width:2px
    classDef security fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef critical fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px
    classDef storage fill:#f1f5f9,stroke:#64748b,color:#1e293b
    classDef network fill:#fef3c7,stroke:#d97706,color:#78350f
    class UI,PIPE,CREDS controller
    class GL,SEM,TRIVY,VCLI,COSIGN,ZAP security
    class SOCKET critical
    class HOME,REPO,EVID,VAULT storage
    class TARGET network
```

### Trust-boundary interpretation

| Boundary / component | Responsibility | Security implication |
|---|---|---|
| Jenkins controller | Orchestrates stages and stores job configuration | Protect the UI, credentials and controller state. |
| Docker socket | Allows Jenkins to request containers from the host daemon | Treat access as host-root-equivalent. Restrict this to the disposable lab. |
| Sibling tool containers | Run Gitleaks, Semgrep, Trivy, Vault CLI, ZAP and Cosign | Pin images, minimise mounts and avoid unnecessary privileges. |
| Vault | Stores application secrets | Jenkins stores Vault authentication material, not the application deployment secret. |
| Source repository | Supplies pipeline and application source | Mount read-only into scanner containers wherever possible. |
| Evidence directory | Receives scanner reports, image identity and signatures | Must be writable by the appropriate tool containers and readable by Jenkins for archiving. |
| DAST target | Short-lived application instance | Keep it isolated and remove it even when the scan fails. |

> **Important mount design:** do not make the same path both read-only and writable by assumption. Mount the source repository read-only, and provide a separate, explicit writable evidence directory. The evidence directory can be a dedicated host path mounted into Jenkins and the sibling containers. Copy its contents into the Jenkins workspace before calling `archiveArtifacts`, because Jenkins archives workspace-relative paths.

---

## Pipeline design and release gates

Every required control is a gate. A scanner that reports findings but returns success regardless of policy is not an enforcement control.

```mermaid
flowchart TD
    START([Build Now]) --> GL

    subgraph GATES["AUTOMATED SECURITY GATES"]
        direction TB
        GL["01 · SECRETS SCAN<br/>Gitleaks<br/>--exit-code 1"]
        SAST["02 · SAST<br/>Semgrep<br/>--error"]
        BUILD["03 · BUILD<br/>Unique build tag<br/>Capture image ID"]
        SCAN["04 · IMAGE SCAN<br/>Trivy<br/>--exit-code 1<br/>HIGH · CRITICAL"]
        SBOM["05 · SBOM<br/>CycloneDX<br/>SHA-256"]
        SECRETS["06 · RUNTIME SECRETS<br/>Fetch from Vault<br/>Never echo secret"]
        DAST["07 · DAST<br/>OWASP ZAP<br/>Configured failure policy"]
        SIGN["08 · SIGN<br/>Cosign sign-blob<br/>Preserve signature evidence"]
        GL -->|PASS| SAST
        SAST -->|PASS| BUILD
        BUILD -->|Image identity| SCAN
        SCAN -->|PASS| SBOM
        SBOM --> SECRETS
        SECRETS --> DAST
        DAST -->|PASS| SIGN
    end

    SCA["OPTIONAL CHALLENGE<br/>SCA · pip-audit<br/>Strict dependency gate"]
    SAST -.->|"Insert before Build"| SCA
    SCA -.->|PASS| BUILD

    SIGN --> APPROVAL{"09 · HUMAN RELEASE GATE<br/>Jenkins input step"}
    APPROVAL -->|Approved| PROMOTE["PROMOTE<br/>Same immutable artifact"]
    APPROVAL -->|Rejected / timeout| REJECT([Release not promoted])

    GL -->|FAIL| STOP([Pipeline stopped])
    SAST -->|FAIL| STOP
    SCAN -->|FAIL| STOP
    DAST -->|FAIL| STOP
    SIGN -->|FAIL| STOP

    PROMOTE --> ACCEPT([Release accepted])
    ACCEPT --> POST
    REJECT --> POST
    STOP --> POST
    POST["POST · ALWAYS<br/>Build evidence manifest<br/>Archive evidence"] --> END([Build completed])

    classDef gate fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef decision fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:2px
    classDef blocked fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef proof fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class GL,SAST,BUILD,SCAN,SBOM,SECRETS,DAST,SIGN,SCA gate
    class APPROVAL decision
    class STOP,REJECT blocked
    class PROMOTE,ACCEPT success
    class POST proof
```

### Gate policy

| Stage | Tool / mechanism | Required behaviour | Evidence example |
|---|---|---|---|
| Secrets scan | Gitleaks | Fail on detected secrets (`--exit-code 1`) | `gitleaks.json` |
| SAST | Semgrep | Fail on findings according to the configured rules (`--error`) | `sast.json` |
| Build | Docker | Use a unique build identifier; capture image ID / digest | `image-id.txt` |
| Image scan | Trivy | Fail on HIGH or CRITICAL findings (`--exit-code 1`) | `trivy.json` |
| SBOM | Trivy CycloneDX | Generate an SBOM for the exact image that was built | `sbom.cdx.json`, checksum |
| Runtime secrets | Vault CLI | Retrieve the application secret only when required; never print it | Non-sensitive status evidence only |
| DAST | OWASP ZAP | Apply an explicitly documented failure threshold | `zap-baseline.json` |
| Sign | Cosign | Sign the selected evidence blob and preserve signature output | Signature and certificate / bundle, as configured |
| Release gate | Jenkins `input` | Require an authorised human decision | Jenkins input / approval record |
| Post actions | Jenkins `post { always { ... } }` | Generate the evidence manifest and archive available evidence | `SHA256SUMS` and Jenkins archive |

**Fail-closed means that a failed required control returns a non-zero status and prevents promotion.** Do not silently catch scanner errors, convert them to success, or allow a missing report to count as a pass. Decide and document the policy for scanner infrastructure errors separately from the policy for detected findings.

---

## Execution model: Docker sibling containers

Jenkins uses the Docker CLI to ask the host Docker daemon to create tool containers. Those containers are siblings of Jenkins in the host's Docker environment; they are not nested processes inside the Jenkins container.

```mermaid
flowchart LR
    subgraph JENKINS["JENKINS CONTAINER"]
        STAGE["Pipeline stage"] --> CLI["Docker CLI<br/>docker run"]
    end

    subgraph HOST["LINUX LAB VM · HOST"]
        SOCKET["/var/run/docker.sock<br/>Docker API"] --> ENGINE["Host Docker Engine"]
        REPO[("Repository<br/>read-only bind mount")]
        EVID[("Evidence directory<br/>read-write bind mount")]
        subgraph SIBLINGS["SIBLING CONTAINERS"]
            G["Gitleaks"]
            S["Semgrep"]
            T["Trivy"]
            Z["ZAP"]
        end
        ENGINE --> SIBLINGS
        REPO -->|RO| G
        REPO -->|RO| S
        REPO -->|RO| T
        EVID <-->|RW| SIBLINGS
    end

    CLI -->|"Docker API request"| SOCKET

    RULES["Execution rules<br/>1. Containers run on the host daemon<br/>2. Bind source paths are resolved on the host<br/>3. Source should be read-only<br/>4. Evidence needs an explicit writable mount"]
    ENGINE -.-> RULES

    classDef jenkins fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef engine fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:2px
    classDef tools fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f1f5f9,stroke:#64748b,color:#1e293b
    class STAGE,CLI jenkins
    class SOCKET,ENGINE engine
    class G,S,T,Z tools
    class RULES note
```

### Why the same absolute repository path matters

When Jenkins sends a `docker run -v` request through the socket, the host Docker daemon resolves the source side of the bind mount on the host. A path that exists only inside the Jenkins container will not automatically refer to the same files on the host.

The lab therefore exposes the repository at the same absolute path inside Jenkins and on the host. Scanner containers receive that host path as a read-only bind mount.

### Evidence mount contract

Use a dedicated writable host directory for reports. Make it available to Jenkins and each sibling tool container at a known path. Before archiving, copy the evidence into the Jenkins job workspace, for example:

```bash
mkdir -p "$WORKSPACE/evidence"
cp -a "$EVIDENCE_DIR"/. "$WORKSPACE/evidence/"
```

The exact mount source and destination must match `practice/docker-compose.yml` and the `docker run` commands in `practice/Jenkinsfile`. Do not rely on a read-only repository mount to accept report output.

---

## Vault runtime secret retrieval

Jenkins should hold only the credentials needed to authenticate to Vault and perform the signing operation. The application deployment token remains in Vault and is retrieved only by the relevant pipeline stage.

```mermaid
sequenceDiagram
    autonumber
    actor OP as Pipeline operator
    participant J as Jenkins pipeline
    participant C as Jenkins credentials
    participant V as Vault server
    participant R as Runtime stage
    participant A as Protected operation

    OP->>J: Start build
    Note over J: Secrets scan and SAST run before application credentials are bound
    J->>C: Resolve vault-token in Secrets stage
    C-->>J: Vault authentication token
    J->>R: Execute stage with scoped credential
    R->>V: Request secret/deploy/securebank
    V-->>R: Application deploy_token
    Note over R: Secret remains in runtime context
    R->>A: Use deploy_token
    A-->>R: Operation result
    Note over R: Never echo or archive the secret value
    R-->>J: Non-sensitive stage status
```

### Credential inventory

| Jenkins credential ID | Jenkins kind | Purpose | Must not contain |
|---|---|---|---|
| `vault-token` | Secret text | Authenticate the pipeline to Vault | Application deployment token |
| `cosign-key` | Secret file | Sign the selected evidence blob | Vault or application credentials |

> Jenkins does hold the Cosign signing key as a credential in this lab. The security objective is that **application secrets** remain in Vault and are not copied into Jenkins credentials or source control. Protect and rotate the Vault token and signing key according to the lab's credential lifecycle.

---

## Artifact identity and audit evidence

A secure pipeline must prove that the image tested is the image intended for promotion. A mutable tag such as `latest` is not an adequate identity. Tag the build with a unique identifier, capture the image ID and preferably its registry digest, and carry that exact identity through scanning and promotion.

```mermaid
flowchart TD
    SOURCE[("Source repository<br/>Git commit SHA")] --> BUILD["Build image<br/>Unique build tag"]
    BUILD --> ID["Capture artifact identity<br/>Image ID · registry digest"]
    ID --> SCAN["Security validation<br/>Image scan · DAST"]
    SCAN --> SBOM["Generate CycloneDX SBOM"]
    SBOM --> SIGN["Cosign sign-blob<br/>Sign selected evidence"]

    SOURCE -.-> EVID
    ID --> EVID
    SCAN --> EVID
    SBOM --> EVID
    SIGN --> EVID
    EVID[("Per-build evidence archive")] --> MANIFEST["SHA-256 evidence manifest"]
    MANIFEST --> AUDIT["Independent hash verification"]
    SIGN --> APPROVAL{"Human approval"}
    APPROVAL -->|Approved| PROMOTE["Promote the same image identity"]
    APPROVAL -->|Rejected| NO["No promotion"]

    classDef input fill:#f1f5f9,stroke:#64748b,color:#1e293b
    classDef control fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef proof fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef approval fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef release fill:#dcfce7,stroke:#16a34a,color:#14532d
    class SOURCE input
    class BUILD,ID,SCAN,SBOM,SIGN control
    class EVID,MANIFEST,AUDIT proof
    class APPROVAL approval
    class PROMOTE release
    class NO input
```

### Evidence layout

The following is the expected logical content. Adapt exact filenames only when the pipeline and validation script use the same names.

```text
practice/
├── Jenkinsfile
├── docker-compose.yml
├── evidence/
│   ├── gitleaks.json
│   ├── sast.json
│   ├── trivy.json
│   ├── sbom.cdx.json
│   ├── zap-baseline.json
│   ├── image-id.txt
│   ├── *.sha256
│   └── SHA256SUMS
└── validation-evidence.txt
```

Recommended additional provenance fields include the Git commit SHA, Jenkins build number, tool image references, image digest, scan timestamps, scan exit statuses and the identifier of the approval decision. Do not include tokens, private keys or other secret values.

### Important distinction: blob signing versus image signing

`cosign sign-blob` signs a file (for example, an SBOM or evidence manifest). It does **not**, by itself, sign the Docker image. If the release policy requires image signing, add a separate image-signing operation against the immutable image digest and verify that signature before promotion. Keep the two claims distinct in the lab evidence.

---

## Prerequisites

- A **clean, disposable Linux VM** with Docker Engine and Docker Compose — this lab was validated on the dedicated **`pipeline` VM** shipped in `env/vagrant/` (see `env/vagrant/README.md`): `vagrant up pipeline --no-provision` → `.\resize-pipeline-disk.ps1` → `vagrant provision pipeline` deploys this whole chain from zero, keeping your `devsec` workstation VM untouched.
- **≥ 60 GB of disk** for the end-to-end run (tool images + Dependency-Track + its NVD mirror + the saved image tar). The default `boxen/ubuntu-24.04` vhdx caps near 20 GB and saturates mid-scan — the resize step is not optional.
- The ZAP image is the largest single pull.
- `docker compose version` succeeds.
- The Vault stack from **L01-01** is running and reachable.
- The repository contains the sibling labs and validation scripts.
- Access to the required image registries during the initial tool-image pull, or a pre-staged local image cache for restricted / air-gapped execution.

### Tool images

The starter prerequisite list uses these versioned image tags:

```bash
docker pull zricethezav/gitleaks:v8.24.2
docker pull returntocorp/semgrep:1.118.0
docker pull aquasec/trivy:0.76.0
docker pull hashicorp/vault:1.20
docker pull ghcr.io/zaproxy/zaproxy:stable
```

For a reproducible release pipeline, prefer immutable digest references (`image@sha256:...`) over tags. The `stable` ZAP tag is mutable and should be replaced with a tested version or digest before treating the lab as fully pinned. Record the exact image references used by the run in the evidence.

---

## Starter environment

`starter/` provides:

- `docker-compose.yml` — Jenkins service definition.
- `Dockerfile.jenkins` — Jenkins `lts-jdk21` image with Docker CLI installed (`lts-jdk17` is frozen on an EOL Java).
- `plugins.txt` — declarative plugin list installed at image build time by `jenkins-plugin-cli`.
- `init.groovy.d/` — boot-time Jenkins-as-Code: `01-security.groovy` (auth realm, `admin`/`admin` lab-only), `02-credentials.groovy` (seeds `vault-token`/`cosign-key` from env vars), `03-seed-job.groovy` (creates `securebank-release` from `practice/Jenkinsfile` and re-syncs it on restart).
- `Jenkinsfile` — deliberately unsafe baseline for the BREAK exercise.

`solution/Jenkinsfile` contains the hardened reference. Do not inspect it until your own implementation is blocked or the exercise explicitly reaches the solution stage.

The repository layout is expected to resemble:

```text
labs/L05-05-jenkins-devsecops-pipeline/
├── README.md
├── starter/
│   ├── docker-compose.yml
│   ├── Dockerfile.jenkins
│   ├── plugins.txt
│   ├── init.groovy.d/
│   │   ├── 01-security.groovy
│   │   ├── 02-credentials.groovy
│   │   └── 03-seed-job.groovy
│   └── Jenkinsfile
├── practice/
│   └── Jenkinsfile              # create and harden this
├── solution/
│   └── Jenkinsfile
├── validation/
│   └── verify.py
└── docs/
    └── scenario-based-labs.md
```

---

## Clean VM run — from scratch

The validated end-to-end path: a dedicated Hyper-V guest that deploys the
**whole chain at provision time** and leaves your `devsec` workstation VM
untouched. This is exactly the topology used to prove the full run —
no pre-existing state, nothing carried over. Requires Windows
Pro/Enterprise (Hyper-V), Vagrant, and an **administrator** PowerShell in
`env\vagrant`.

```powershell
# 🪟 1. Create + boot the VM (the box vhdx is still ~20 GB here)
vagrant up pipeline --no-provision

# 🪟 2. Grow the virtual disk to 60 GB — MANDATORY before any pull.
#       Skipping it is the single most common cause of mid-run
#       "no space left on device" failures.
.\resize-pipeline-disk.ps1

# 🪟 3. Full provisioning (~20-40 min): Docker + course repo clone +
#       bootstrap-env.sh (secrets + cosign keypair) + compose up --build +
#       vault-init + dtrack-init (admin password, API key, Jenkins credential)
vagrant provision pipeline
```

```bash
# 🐧 4. Inside the VM — the stack is already up and initialized
vagrant ssh pipeline
docker ps   # jenkins / vault / dtrack-apiserver / dtrack-db healthy + portainer
docker logs data2ai-dtrack-init | tail -3   # expect: "dtrack-init done …"

# 🐧 5. Trigger the release build — jenkins-cli needs no CSRF crumb
docker exec data2ai-jenkins sh -c 'cd /tmp && \
  curl -sO http://127.0.0.1:8080/jnlpJars/jenkins-cli.jar && \
  java -jar jenkins-cli.jar -s http://127.0.0.1:8080 \
    -auth admin:admin build securebank-release'

# 🐧 6. Follow the run live (~8-15 min): gitleaks → semgrep → build →
#       trivy gate → SBOM → Vault fetch → ZAP baseline → cosign+Rekor →
#       Dependency-Track upload (or watch Console Output in the UI)
docker exec data2ai-jenkins sh -c \
  'tail -f /var/jenkins_home/jobs/securebank-release/builds/lastBuild/log'
```

The chain then pauses at **Release gate — human approval** ("All gates
green. Promote this digest?"). Approve in the UI at `http://<vm-ip>:8080`
(admin/admin — `hostname -I` in the VM prints the address) or headless:

```bash
# 🐧 7. Approve the human gate from the shell (or click "Promote" in the UI)
docker exec -i data2ai-jenkins sh -c 'cd /tmp && \
  java -jar jenkins-cli.jar -s http://127.0.0.1:8080 -auth admin:admin groovy =' <<'EOF'
def b = Jenkins.instance.getItemByFullName('securebank-release').getLastBuild()
b.getAction(org.jenkinsci.plugins.workflow.support.steps.input.InputAction)
 .getExecutions().each { it.doProceed('Promote') }
EOF

# 🐧 8. Verify the sealed evidence bundle — expect Finished: SUCCESS first
docker exec data2ai-jenkins sh -c \
  'tail -3 /var/jenkins_home/jobs/securebank-release/builds/lastBuild/log'
cat ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence/dtrack-upload.json
# → {"token":"…","projectUuid":"…"}
cd ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence \
  && sha256sum -c evidence.sha256
```

The same run driven from the UI — **Build Now** → stages turn green under
*Pipeline Steps* → **Paused for Input** in the left menu → **Promote**:

![Pipeline Steps — stages green, run paused waiting for input](assets/l05-05-pipeline-steps-input.png)
![Release gate — human approval prompt](assets/l05-05-release-gate-input.png)
![Console — Finished: SUCCESS](assets/l05-05-build-success-console.png)
![Job history — green build](assets/l05-05-job-green.png)

**After a VM reboot** — Vault runs in dev mode, so its secrets live in memory
and are lost on restart. Re-seed before any new build:

```bash
cd ~/DevSecOps-courses/labs/L05-05-jenkins-devsecops-pipeline/practice
docker compose up vault-init     # re-seed secret/deploy/securebank
docker compose up dtrack-init    # re-seed secret/dtrack + Jenkins credential
```

**Rebuild from zero** — `vagrant destroy pipeline -f`, then repeat from
step 1. Provisioning is fully idempotent; the only non-recoverable state is
the Dependency-Track portfolio itself (wipe `practice_dtrack-data` +
`practice_dtrack-pg` **together** if you ever need it reset — see
Troubleshooting for the KEK pairing rule).

---

## LEARN

### 1. Sibling containers, not Docker-in-Docker

The Docker socket mount allows the Docker CLI inside Jenkins to call the host daemon. The host daemon creates the Gitleaks, Semgrep, Trivy, Vault CLI, ZAP and Cosign containers.

### 2. A gate must enforce a policy

A command that only prints findings is not a gate. The pipeline must check the tool's exit status and stop when the configured policy is violated. For example:

- Gitleaks: `--exit-code 1`.
- Semgrep: `--error`.
- Trivy: `--exit-code 1 --severity HIGH,CRITICAL`.
- ZAP: configure and document the alert threshold and the exit-code policy.

Do not mask non-zero scanner exit codes with `|| true` or a broad exception handler.

### 3. Vault indirection

Jenkins stores the Vault authentication credential. The application secret is fetched from `secret/deploy/securebank` at runtime and used only within the relevant stage. Do not print it, write it to a report, pass it as a command-line argument where it could be exposed in process listings, or archive it.

### 4. Immutable release identity

Use a unique build tag, capture the resulting image ID, and record the registry digest when the image is pushed. Scan and promote the same artifact identity. Do not rebuild after approval and do not substitute a mutable tag such as `latest`.

### 5. Evidence is part of the product

Each stage should write a machine-readable report or a non-sensitive status record. The post section should calculate hashes for the evidence files and archive the evidence even when a stage fails. A hash manifest supports integrity verification; it does not, by itself, prove who created the files or when. Signing the manifest adds a separate authenticity control.

---

## BUILD

### Repository setup

**Step 0 — work INSIDE a course VM**, not on the Windows host:

| Option | VM | Commands (admin PowerShell in `env\vagrant`) |
|---|---|---|
| A — shared workstation | `devsec` (provisioned with `vagrant up`) | `vagrant ssh devsec` |
| B — clean dedicated VM (validated path) | `pipeline` | `vagrant up pipeline --no-provision` → `.\resize-pipeline-disk.ps1` → `vagrant provision pipeline`, then `vagrant ssh pipeline` |

Best editor experience: **VS Code → Remote-SSH** onto the VM (`devsec` or
`pipeline`) — file tree, terminal and automatic port forwarding in one window.
The repo lives at `~/DevSecOps-courses` inside the VM. On the `pipeline` VM
provisioning already deployed the whole stack with the **solution**
Jenkinsfile synced into the job — `docker ps` shows it healthy; re-doing
Task 1 just re-copies the starter (that is fine: Task 3 rebuilds it).

Run these commands from the course repository root. Preserve any unrelated work before switching branches.

```bash
cd "$(git rev-parse --show-toplevel)"
git stash push -m "wip: stray tracked edits"
git checkout main && git pull
git switch -c practice/L05-05 2>/dev/null || git switch practice/L05-05
cd labs/L05-05-jenkins-devsecops-pipeline
```

### Task 1 — Start the Jenkins stack (fully bootstrapped)

Copy ALL starter files into `practice/`, then generate the `.env` — `bootstrap-env.sh` writes `practice/.env` (mode 600) with `REPO_ROOT` (auto), a fresh `VAULT_TOKEN` (reusing L01-01's when `module-01-vault/.env` exists) and a random `DTRACK_DB_PASSWORD`. `.env` carries **only the root of trust**: `deploy_token` is generated inside Vault by `vault-init`, and the DTrack admin password + API key by `dtrack-init` — nothing else secret lives outside Vault.

```bash
cp -r starter/. practice/          # compose + Dockerfile + plugins + init.groovy.d + Jenkinsfile
bash scripts/bootstrap-env.sh      # → practice/.env (mode 600); --force overwrites
mkdir -p practice/evidence         # writable sub-mount inside the :ro repo mount
```

The Compose file exposes `practice/evidence` as a writable mount, separately from the read-only source mount. The Jenkins controller and sibling containers must use the same host evidence path.

Start Jenkins — the image build installs the declared plugins (`plugins.txt`) and first boot runs `init.groovy.d/` which configures: the security realm (`admin`/`admin`), the `vault-token` credential from `VAULT_TOKEN`, the `cosign-key` credential if `COSIGN_KEY_PATH` points at a readable key file, and the `securebank-release` job seeded from `practice/Jenkinsfile`:

```bash
docker compose -f practice/docker-compose.yml up -d --build
docker compose -f practice/docker-compose.yml ps
```

Wait until the Jenkins service reports healthy, then check what is up:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
# data2ai-jenkins          (healthy)   0.0.0.0:8080->8080
# data2ai-vault            Up          127.0.0.1:8200->8200
# data2ai-dtrack-api/db/frontend        :8081 5432 :8082
# data2ai-portainer        Up          0.0.0.0:9000/:9443
```

Sign in with **`admin` / `admin`** — inside the VM at `http://127.0.0.1:8080`,
or from the host browser at `http://<vm-ip>:8080` (`hostname -I` prints the
VM address; on the `pipeline` VM Jenkins binds all interfaces, which the
Default Switch NAT keeps host-reachable only). Verify Jenkins serves its
login page:

```bash
curl -fsS http://127.0.0.1:8080/login | head -3
```

Expected: HTML is returned, the Jenkins service remains healthy, and the dashboard already contains the `securebank-release` job. Check the bootstrap log if a seed is missing: `docker logs data2ai-jenkins | grep "init.groovy"`.

> All-interface binding is a convenience reserved to the NAT-isolated `pipeline` VM. On a bridged/shared network, keep loopback (`127.0.0.1:8080`) + `vagrant ssh -- -L 8080:localhost:8080` — never expose an unauthenticated Jenkins controller to a shared LAN.

### Task 2 — Vault-seeded secrets and Jenkins credentials

`vault-init` already ran at `up -d`: it **generates `deploy_token` inside Vault** and writes `secret/deploy/securebank` — the value never exists outside Vault. Read it back (the dev root token lives in the vault container's env; the CLI needs `VAULT_ADDR=http` explicitly — it defaults to https):

```bash
T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/deploy/securebank
```

`dtrack-init` (one-shot, idempotent) did the rest: forced the admin password, created an Automation API key, stored **both** at `secret/dtrack`, and injected the key into Jenkins via REST as `dtrack-api-key`:

```bash
docker logs data2ai-dtrack-init          # expect "done — UI login admin/<…>"
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/dtrack    # admin_password + api_key
```

The `vault-token` credential was seeded automatically from `VAULT_TOKEN` in `.env` (and `cosign-key` too if `COSIGN_KEY_PATH` was set). Verify under:

**Manage Jenkins → Credentials → System → Global credentials**

| ID | Kind | Seeded from | Value |
|---|---|---|---|
| `vault-token` | Secret text | `VAULT_TOKEN` in `.env` | The Vault authentication token |
| `dtrack-api-key` | Secret text | `dtrack-init` via REST | The DTrack Automation `odt_…` key |
| `cosign-key` | Secret file | `COSIGN_KEY_PATH` env var | The private signing key created in L04-02 |

If a credential is missing, check `docker logs data2ai-dtrack-init` first (it re-runs safely) — or create it manually via **Add Credentials**, or fix the env value and `docker compose -f practice/docker-compose.yml restart` (init.groovy.d is idempotent and fills gaps).

The pipeline should bind credentials only inside the stage that needs them. Do not declare the Vault token or signing key as a global environment variable for the entire pipeline.

### Task 3 — Harden the seeded pipeline job

Two jobs are seeded automatically — pick your consumption model:

| Job | Script source | Trigger |
|---|---|---|
| `securebank-release` | Inline, synced from `practice/Jenkinsfile` on boot | Manual (`Build Now`) — fastest iterate loop |
| `securebank-release-scm` | **Pipeline script from SCM** on `file://$REPO_ROOT`, path `practice/Jenkinsfile` | **`pollSCM` every 2 min — a commit fires the build** |

**Commit-driven flow (the real CI pattern)** — your pipeline runs because you *committed*, not because you clicked:

```bash
# on your practice/L05-05 branch, after hardening the file:
git add -f practice/Jenkinsfile        # -f: practice/ is git-ignored for artifacts, not this contract
git commit -m "harden pipeline stages"
# ≤2 min later: securebank-release-scm builds automatically — watch Console Output
```

For the faster inline loop: edit `practice/Jenkinsfile` → `docker compose -f practice/docker-compose.yml restart` → job re-syncs → **Build Now**. (In production this maps to webhooks/multibranch PR builds — `pollSCM` is the webhook-free lab equivalent; see EXPLAIN.)

#### Edit the job — step by step

1. **Open the script** — `practice/Jenkinsfile`: `nano`/`vim` in the SSH session, or the VS Code Remote-SSH explorer (recommended).
2. **Spot each seeded flaw** in the starter script and apply the hardened counterpart (`solution/Jenkinsfile` is the reference — look only if blocked):

   | Starter flaw | Hardened pattern |
   |---|---|
   | `DEPLOY_TOKEN = 'd2ai-plaintext-token-1234'` | `credentials('vault-token')` scoped to the Secrets stage + `vault kv get` at runtime |
   | `IMAGE = 'securebank-api:latest'` | immutable `TAG = "b${BUILD_NUMBER}"` + recorded image ID / digest |
   | one `Build` stage echoing a secret into `build-log.txt` | the 9-stage chain below — secrets never echoed or archived |
   | `docker run …:latest` unpinned tools | pinned image tags (digests preferred) |

3. **Sync the job**: inline model → `docker compose -f practice/docker-compose.yml restart`, then open *securebank-release → Configure* and confirm YOUR script is displayed (`gitleaks`, `input`, `withCredentials`…); SCM model → `git add -f practice/Jenkinsfile && git commit` and let `pollSCM` fire the build.
4. **Run it**: **Build Now** → watch stages turn green under *Pipeline Steps* / *Console Output* → approve the gate (Task 4).

Build `practice/Jenkinsfile` yourself. Do not paste the solution before attempting the task. The pipeline must include the following stages and behaviours:

| Required stage | Implementation requirement |
|---|---|
| `Secrets scan` | Run Gitleaks first, before application credentials are bound. Generate JSON evidence and fail on findings. |
| `SAST` | Run Semgrep against the source and fail according to the configured rules. Generate JSON evidence. |
| `Build` | Build the application image with a unique build tag; capture its image ID and, when available, registry digest. |
| `Scan` | Run Trivy against the exact built image; fail on HIGH / CRITICAL findings. |
| `SBOM` | Generate a CycloneDX SBOM for the same image and calculate its SHA-256. |
| `Secrets` | Bind `vault-token` in a scoped block and retrieve `secret/deploy/securebank` from Vault. Never echo or archive the secret value. |
| `DAST` | Start an ephemeral target, scan it using ZAP, preserve the report and remove the target even on failure. |
| `Sign` | Bind `cosign-key` in a scoped block and sign the selected evidence blob. Preserve the signature output. |
| `Release gate` | Use the Jenkins `input` step to require explicit human approval before promotion. |
| `post.always` | Generate the evidence SHA-256 manifest, copy evidence into the Jenkins workspace and archive available evidence. |

<details>
<summary><strong>Per-stage build guide</strong> — open when your own attempt stalls; these are the tool invocations, you still assemble the <code>stage(){}</code> blocks</summary>

Stage order IS the trust order: scan source before building, build once,
verify that artifact, fetch secrets late, prove, promote. Sibling containers
see the host filesystem — all `-v` paths must be host paths (`$REPO_ROOT`, `$EVIDENCE`).

**Stage 0 — `environment {}`** (non-secret, pipeline-wide values only):

```groovy
APP_SRC    = "${env.REPO_ROOT}/labs/L05-05-jenkins-devsecops-pipeline/observability/securebank-api"
RULES      = "${env.REPO_ROOT}/labs/L03-01-sast-semgrep/rules/python-security.yml"
IMAGE      = 'securebank-api';  TAG = "${env.BUILD_NUMBER}"
EVIDENCE   = "${env.REPO_ROOT}/labs/L05-05-jenkins-devsecops-pipeline/practice/evidence"
DOCKER_RUN = 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock'
```

**1. Secrets scan — Gitleaks (first gate)** — before ANY credential is bound:

```groovy
sh 'mkdir -p "$EVIDENCE"'
sh '$DOCKER_RUN -v "$APP_SRC:/src:ro" -v "$EVIDENCE:/out" \
      zricethezav/gitleaks:v8.24.2 dir /src --report-path /out/gitleaks.json --exit-code 1'
```

`--exit-code 1` makes findings a hard fail → `gitleaks.json`.

**2. SAST — Semgrep:**

```groovy
sh '$DOCKER_RUN -v "$APP_SRC:/src:ro" -v "$RULES:/rules.yml:ro" -v "$EVIDENCE:/out" \
      returntocorp/semgrep:1.118.0 \
      semgrep scan --config /rules.yml --error --json -o /out/sast.json /src'
```

`--error` makes rule hits fail the build → `sast.json`.

**3. Build — once, with immutable identity:**

```groovy
sh 'docker build -t "$IMAGE:$TAG" "$APP_SRC"'
sh 'docker image inspect "$IMAGE:$TAG" --format "{{.Id}}" | tee "$EVIDENCE/image-id.txt"'
```

Never `:latest` → `image-id.txt` anchors the artifact.

**4. Scan — Trivy gate (fail-closed):**

```groovy
sh '$DOCKER_RUN --network host -v data2ai-trivy-cache:/root/.cache -v "$EVIDENCE:/out" \
      -e TRIVY_DB_REPOSITORY=ghcr.io/aquasecurity/trivy-db \
      aquasec/trivy:0.76.0 image --exit-code 1 --severity HIGH,CRITICAL \
      --format json -o /out/trivy.json "$IMAGE:$TAG"'
```

Scan the *same* `$TAG`. Cache volume avoids the ~60MB DB re-pull;
`--network host` + the ghcr fallback survive flaky lab DNS/mirror → `trivy.json`.

**5. SBOM — CycloneDX of that artifact:**

```groovy
sh '$DOCKER_RUN --network host -v data2ai-trivy-cache:/root/.cache -v "$EVIDENCE:/out" \
      aquasec/trivy:0.76.0 image --format cyclonedx -o /out/sbom.cdx.json "$IMAGE:$TAG"'
sh 'sha256sum "$EVIDENCE/sbom.cdx.json" | tee "$EVIDENCE/sbom.sha256"'
```

**6. Secrets — Vault runtime fetch** (credential bound HERE, not globally):

```groovy
withCredentials([string(credentialsId: 'vault-token', variable: 'VAULT_TOKEN')]) {
    sh '''$DOCKER_RUN --network host \
            -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN="$VAULT_TOKEN" \
            hashicorp/vault:1.20 \
            vault kv get -format=json -mount=secret deploy/securebank \
            > "$EVIDENCE/vault-read.json"'''
}
```

Redirect from the Jenkins shell. Value stays in a 0600 file — hash it as
proof (`deploy-token.sha256`), never `echo` it.

**7. DAST — ephemeral ZAP target:**

```groovy
sh 'docker run -d --name zap-target --read-only --cap-drop ALL -p 127.0.0.1:8090:8080 "$IMAGE:$TAG"'
sh 'sleep 3'
sh 'docker run --rm --network host -v "$EVIDENCE:/zap/wrk:rw" \
      ghcr.io/zaproxy/zaproxy:stable \
      zap-baseline.py -t "http://127.0.0.1:8090/health" -J zap-baseline.json 2>&1 | tail -4'
// stage post { always { sh 'docker rm -f zap-target …' } } — remove even on failure
```

**8. Sign — cosign** (`cosign-key` scoped): `docker save` the exact image →
`sha256sum` → `cosign sign-blob` → `image.tar` / `image.sha256` / `image.sig`.

**9. Observability — Dependency-Track upload** (`dtrack-api-key` scoped):

```groovy
sh '''$DOCKER_RUN --network host -v "$EVIDENCE:/out" curlimages/curl:8.11.1 \
        -sS --fail-with-body -X POST http://127.0.0.1:8081/api/v1/bom \
        -H "X-Api-Key: $DTRACK_KEY" -F autoCreate=true -F projectName=securebank-api \
        -F projectVersion=$TAG -F bom=@/out/sbom.cdx.json > "$EVIDENCE/dtrack-upload.json"'''
```

Redirect **from the shell** (the curl image uid 100 can't write into the mount
— exit 23). `--fail-with-body` keeps the server's error body in evidence.

**10. Release gate — `input`:**

```groovy
input message: 'All gates green. Promote this digest?', ok: 'Promote'
```

**post.always** — seal + archive even on failure:

```groovy
sh 'sha256sum "$EVIDENCE"/*.json 2>/dev/null | tee "$EVIDENCE/evidence.sha256" || true'
archiveArtifacts artifacts: 'evidence/**', allowEmptyArchive: true
```

</details>

#### Implementation constraints

- Use pinned tool image references. Tags are the minimum for this lab; digest pinning is preferred.
- Do not use `latest` for the application artifact.
- Do not bind application secrets before the Gitleaks and SAST stages have passed.
- Keep the repository source mount read-only.
- Give evidence output an explicit writable mount.
- Ensure the DAST target is cleaned up in a `finally`-style cleanup or equivalent pipeline `post` action.
- Ensure scanner failures remain failures. Do not suppress their exit statuses.
- Make release promotion consume the exact image ID / digest that passed the gates.
- Archive evidence on both success and failure.

Validate the implementation:

```bash
python3 validation/verify.py --target practice
```

Expected: `LAB SCORE: 9/9 PASS` when all nine rubric checks are satisfied.

### Task 4 — Execute the pipeline

In Jenkins, open `securebank-release` and select **Build Now**. Follow **Console Output** and inspect the stage results.

Expected behaviour:

1. Gitleaks runs first.
2. Semgrep runs after Gitleaks passes.
3. The application image is built once and its identity is captured.
4. Trivy scans that exact image.
5. The SBOM is generated from that exact image.
6. The Secrets stage retrieves the deployment secret from Vault without disclosing it.
7. ZAP scans the ephemeral target and writes its report.
8. Cosign signs the selected evidence blob.
9. The pipeline pauses at the human `input` gate — left menu **Paused for Input** (or `…/<n>/input/`): *"All gates green. Promote this digest?"*
10. After checking the evidence, an authorised operator approves or rejects promotion — click **Promote** → `Finished: SUCCESS` (the captured screenshots in *Clean VM run* show this exact flow).
11. The post section creates the evidence manifest and archives the evidence.

Inspect the evidence and record the result:

```bash
find practice/evidence -maxdepth 1 -type f -printf '%f\n' | sort \
  | tee practice/validation-evidence.txt
```

The Jenkins archive is the authoritative per-build evidence copy. The local `practice/evidence/` directory is the lab working copy and should be populated through the configured evidence mount / copy-back process.

---

## VALIDATE

Run the lab grader:

```bash
python3 validation/verify.py --target practice \
  | tee -a practice/validation-evidence.txt
```

Expected result:

```text
LAB SCORE: 9/9 PASS
```

Also validate the runtime behaviour, not only the static grader:

- Confirm the Gitleaks stage is first.
- Confirm a deliberately introduced test secret causes the pipeline to stop before build and before application-secret retrieval. Use a disposable test value only; never commit a real credential.
- Confirm a scanner finding causes a non-zero stage result.
- Confirm the image ID / digest used by Trivy matches the image recorded for release.
- Confirm the Vault value does not appear in the console log or archived files.
- Confirm the ZAP target is removed after the DAST stage.
- Confirm the pipeline pauses for human approval.
- Confirm the evidence archive is available from the Jenkins build page.
- Verify the evidence hashes with `sha256sum -c` against the generated manifest.

---

## BREAK

Back up the hardened pipeline and restore the deliberately unsafe baseline:

```bash
cp practice/Jenkinsfile practice/Jenkinsfile.bak
cp starter/Jenkinsfile practice/Jenkinsfile
python3 validation/verify.py --target practice
```

Expected: the checks for secrets handling, required stages, fail-closed gates, Vault use and approval fail. The exact grader output depends on the implementation of `validation/verify.py`.

The purpose is to demonstrate that a pipeline can be operational while still being insecure. A green Jenkins job is not evidence of a secure release unless the required controls are enforced.

---

## FIX

Restore the hardened pipeline and re-run the grader:

```bash
mv practice/Jenkinsfile.bak practice/Jenkinsfile
python3 validation/verify.py --target practice
```

Expected: `LAB SCORE: 9/9 PASS`.

Add one line per restored control to `practice/validation-evidence.txt`. Explain what the control checks and what failure it prevents.

---

## EXPLAIN

Answer these questions in your lab notes or during the instructor review.

1. **Why use the Docker-socket / sibling-container pattern in this lab?**  It avoids running a nested daemon and keeps the lab deployment small. The trade-off is that socket access grants broad control over the host Docker Engine. Production alternatives include dedicated ephemeral agents, rootless Docker-in-Docker where appropriate, or a remote isolated build service.
2. **Why does Jenkins warn about builds on the master node?** `agent any` runs on the controller — a lab shortcut. Production isolates builds on ephemeral agents so a compromised build cannot reach the controller's configuration or credential store.
3. **pollSCM vs webhooks?** `pollSCM('H/2')` asks Jenkins to check the repo every 2 minutes — wasteful at scale but webhook-free (perfect inside a VM with no ingress). Production inverts it: the forge *pushes* a webhook to Jenkins on push/PR, or you use a multibranch pipeline where each PR gets its own job with status reporting back to the PR. The control flow is identical — the difference is latency and load.
2. **Why does Jenkins store a Vault token rather than the application deployment token?**  The Vault token is an authentication credential used to retrieve the application secret at runtime. The application secret remains centrally managed and can be rotated in Vault without copying it into Jenkins job configuration.
3. **Why must Gitleaks run before credential binding?**  A committed secret should stop the pipeline before later stages need application credentials. Keep credentials stage-scoped rather than binding them globally.
4. **Why capture the image ID or digest?**  It establishes the identity of the built artifact so that scanning and promotion can refer to the same object.
5. **Why generate an evidence hash manifest?**  It lets an auditor detect changes to archived evidence by recomputing the hashes. A hash manifest alone does not establish signer identity; signing the manifest is an additional control.
6. **What is the difference between `cosign sign-blob` and image signing?**  `sign-blob` signs a file. Image signing must target the image identity, preferably its immutable digest, using the appropriate Cosign image-signing workflow.
7. **Why should the DAST target be ephemeral?**  It reduces the lifetime of the test service and helps prevent test containers from accumulating or being mistaken for production services.

---

## CHALLENGE

Add an **SCA** stage between SAST and Build.

Requirements:

- Use a pinned `pip-audit` image or an equivalently controlled execution environment.
- Scan the Python dependency manifest / lock file used by the application.
- Configure strict failure behaviour; findings that violate the course policy must fail the stage.
- Write machine-readable output to `evidence/sca.json`.
- Include the SCA report in the evidence manifest and Jenkins archive.
- Update the pipeline diagram and validation evidence.

The resulting order should be:

`Secrets scan → SAST → SCA → Build → Image scan → SBOM → Secrets → DAST → Sign → Release gate`.

---

## SOLUTION

The hardened reference pipeline is available at:

```text
solution/Jenkinsfile
```

Use it only after attempting the BUILD tasks. Compare it with your implementation and explain every difference that affects security, repeatability or evidence quality.

Self-grade after copying the reference into the practice directory:

```bash
cp solution/Jenkinsfile practice/Jenkinsfile
python3 validation/verify.py --target practice
```

---

## CLEANUP

Remove the Jenkins stack and its persistent volume after exporting any evidence you need to retain:

```bash
docker compose -f practice/docker-compose.yml down -v
docker rm -f zap-target 2>/dev/null || true
```

`-v` removes the Compose-managed Jenkins volume, including `JENKINS_HOME` and credentials. Preserve the evidence archive before cleanup if it is required for assessment or audit.

Remove only lab-created images and containers. Do not run broad Docker prune commands on a shared host.

---

## Evidence checklist

- [ ] `practice/Jenkinsfile` contains the hardened declarative pipeline.
- [ ] `practice/docker-compose.yml` contains the Jenkins service and explicit source / evidence mount configuration.
- [ ] Jenkins starts and reports healthy.
- [ ] Gitleaks runs first and blocks on a test finding.
- [ ] Semgrep is a fail-closed SAST gate.
- [ ] The built image has a unique build identity; image ID / digest is recorded.
- [ ] Trivy scans the exact image that was built.
- [ ] CycloneDX SBOM and checksum are generated.
- [ ] Vault application secret is fetched at runtime and is absent from logs and evidence.
- [ ] ZAP report is generated and the ephemeral target is removed.
- [ ] Cosign signature output is preserved and its signed subject is identified accurately.
- [ ] Human approval is required before promotion.
- [ ] Evidence manifest is generated in the post section.
- [ ] Jenkins archives evidence on success and failure.
- [ ] `practice/validation-evidence.txt` contains `LAB SCORE: 9/9 PASS`.
- [ ] Jenkins Console Output screenshot shows the security stages and the approval gate.

---

## Optional — GitHub Actions twin

The same pipeline exists as a GitHub Actions workflow: `github-actions/securebank-release.yml`. Same fail-closed gates (Gitleaks → Semgrep → digest-pinned build → Trivy → SBOM → Vault fetch → ZAP → cosign → approval), native orchestration:

| Jenkins | GitHub Actions |
|---|---|
| `credentials('vault-token')` | Repository **Secrets** (`${{ secrets.X }}`) |
| `pollSCM` on `file://` remote | `on: push` (paths-filtered) — the webhook IS native |
| `docker run` via mounted socket | `docker run` on the runner's own daemon |
| `input {}` approval stage | Protected **Environment** (`release`) with required reviewers |
| `archiveArtifacts evidence/` | `actions/upload-artifact` |
| `init.groovy.d` bootstrap | None needed — runners are ephemeral, secrets live in repo settings |
| Vault via `--network host` | Vault as a **service container** (`services:`) |

**Test it on GitHub:** copy to `.github/workflows/securebank-release.yml` on your pushed branch, `git add -f` the practice sources it scans (they're gitignored), and set repo secrets `DEPLOY_TOKEN`, `COSIGN_KEY`, `COSIGN_PASSWORD`. Enable required reviewers on the `release` environment to reproduce the `input` gate.

The comparison is the lesson: **same controls, different trust boundary** — Jenkins keeps secrets and runners in-house (air-gap capable); Actions hands the boundary to GitHub (managed runners, OIDC, hosted secret store).

## Optional — Evidence as observability (the pioneer stack)

`archiveArtifacts` is retention, not observability. The stack pioneer DevSecOps orgs run turns each gate output into continuous telemetry:

| Need | Real-world tool | Where it fits your pipeline |
|---|---|---|
| Continuous SBOM monitoring | **Dependency-Track** (OWASP flagship) — ingest CycloneDX, new CVEs flagged *without rescan*, per-project/version metrics | In the **same compose stack** (apiserver `:8081`, UI `:8082`) — the pipeline's `Observability` stage uploads `sbom.cdx.json` every build |
| Verifiable attestations | `cosign attest` + in-toto/SLSA — evidence bound to the image **in the registry** | One step past `sign-blob`: `cosign attest --predicate sbom.cdx.json` |
| Supply-chain graph | **GUAC** (Google/OpenSSF) — SBOM+SLSA+vulns as a queryable graph | Frontier — mention, don't deploy |
| Findings aggregation | **DefectDojo** — dedup, SLA tracking; ingests Trivy/Semgrep/ZAP natively | Push `trivy.json`/`sast.json`/`zap-baseline.json` via API |
| Admission enforcement | **Kyverno / OPA Gatekeeper** — no valid attestation → no deploy | Module 6 territory (K8s admission) |
| Evidence metadata API | **Grafeas** — Google's Binary Authorization is built on it | Reference architecture |

A self-contained SecureBank API ships with the tier — `observability/securebank-api/` (stdlib-only service: `/health`, `/accounts`, `/balance`; digest-pinned non-root Dockerfile). Full loop, no dependency on other labs' `practice/` dirs:

```bash
# 1. Build + evidence dir
docker build -t securebank-api:obs-demo observability/securebank-api
mkdir -p practice/evidence

# 2. CycloneDX SBOM of THIS artifact
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$PWD/practice/evidence:/out" aquasec/trivy:0.76.0 \
  image --format cyclonedx -o /out/sbom.cdx.json securebank-api:obs-demo

# 3. .env FIRST, then the platform stack — DTRACK_DB_PASSWORD is fail-closed
bash scripts/bootstrap-env.sh            # writes practice/.env; --force overwrites
docker compose -f practice/docker-compose.yml up -d
# Jenkins → 127.0.0.1:8080 · Vault → :8200 · DTrack API → :8081 · DTrack UI → :8082 · Portainer → :9000/:9443
# Host-reachable UIs (all interfaces): Jenkins http://<vm-ip>:8080 and
# Portainer https://<vm-ip>:9443 (self-signed — accept). First Portainer
# login: paste the setup token then create admin within ~5 min
# (`docker restart data2ai-portainer` re-arms if it locks):
#   docker logs data2ai-portainer 2>&1 | grep setup_token
# Vault + DTrack stay loopback — tunnel when needed:
#   vagrant ssh pipeline -- -L 8200:localhost:8200 -L 8082:localhost:8082

# 4. vault-init + dtrack-init ran automatically — everything else lives in
#    Vault: deploy_token generated at secret/deploy/securebank; DTrack admin
#    password + Automation API key at secret/dtrack, the key also injected
#    into Jenkins as 'dtrack-api-key' (idempotent — safe to re-run).
docker logs data2ai-dtrack-init          # wait for "done — UI login admin/<…>"
T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)
docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get secret/dtrack    # admin_password + api_key

# Manual upload (smoke test without the pipeline) — key straight from Vault:
DTRACK_API_KEY=$(docker exec -e VAULT_ADDR=http://127.0.0.1:8200 -e VAULT_TOKEN=$T \
  data2ai-vault vault kv get -field=api_key secret/dtrack)
curl -X POST http://127.0.0.1:8081/api/v1/bom -H "X-Api-Key: $DTRACK_API_KEY" \
  -F autoCreate=true -F projectName=securebank-api -F projectVersion=obs-demo \
  -F bom=@practice/evidence/sbom.cdx.json
```

Design rule pioneers apply: address evidence by **image digest**, never by tag — tags move, proofs don't.

## Troubleshooting

| Symptom | Likely cause | Remediation |
|---|---|---|
| `docker: not found` inside Jenkins | Docker CLI is missing from the controller image | Rebuild with `docker compose -f practice/docker-compose.yml up -d --build`; verify `Dockerfile.jenkins` installs Docker CLI. |
| Jenkins warns "unsecured / builds on master / Java EOL / outdated LTS" | The `lts-jdk17` tag is frozen on an old release; `runSetupWizard=false` alone leaves no auth | Rebuild on `lts-jdk21`; authentication comes from `init.groovy.d/security.groovy` (`admin`/`admin`, lab only). Master-node builds are a documented lab trade-off — see EXPLAIN. |
| `permission denied /var/run/docker.sock` | Jenkins process cannot access the mounted socket | For this disposable lab only, verify the documented root execution and socket mount. Do not treat running Jenkins as root as a production fix. |
| `Connection refused :8200` | Vault is stopped or the selected network path is incorrect | Start the L01-01 Vault stack and verify its listener. The lab's `--network host` approach assumes a Linux Docker host. |
| SCM job fails with `fatal: detected dubious ownership in repository` | The `file://` repo is owned by the host user (`vagrant`), not the container's `jenkins` user | `Dockerfile.jenkins` now sets `git config --system --add safe.directory '*'` at build — rebuild (`up -d --build`). Without a rebuild: `docker exec data2ai-jenkins git config --global --add safe.directory '*'`. |
| Gitleaks stage fails: `unknown flag: --source` | `gitleaks dir` v8.24+ takes the scan path **positionally** — `--source` is a `detect`-era flag | Use `gitleaks dir /src --report-path /out/gitleaks.json --exit-code 1` (fixed in `solution/Jenkinsfile`). |
| Post/stage steps fail with `tee: …: Read-only file system` | `$EVIDENCE` sits under the `:ro` repo mount — daemon-side `-v` writes (gitleaks, trivy) work, Jenkins-side writes don't | `docker-compose.yml` now adds a **writable sub-mount** for `practice/evidence` inside the ro mount — recreate: copy updated `starter/docker-compose.yml` to `practice/` then `up -d --build`. |
| `no space left on device` / `E: You don't have enough free space in /var/cache/apt/archives/` | Tool images or build layers exhausted the VM disk | Reclaim first: `docker builder prune -f`, `docker image prune -a -f` (running containers are spared), `rm -rf ~/.cache/pip`, `sudo apt-get clean`. Then extend the LV if the VG has free extents — the real fix: `sudo vgs` → if `VFree` &gt; 0, `sudo lvextend -l +100%FREE /dev/mapper/ubuntu--vg-ubuntu--lv && sudo resize2fs /dev/mapper/ubuntu--vg-ubuntu--lv`. See `env/vagrant/README.md`. |
| Grader reports a missing stage | Stage name does not match the grader's expected keyword | Ensure the stage name contains the expected keyword, such as `DAST`. |
| Tool container cannot find the repository | Host source path is not mounted at the same absolute path | Compare `$REPO_ROOT` on the host, in Jenkins and in the `docker run -v` source path. |
| Tool container cannot write its report | Evidence path is read-only or is not mounted into the sibling container | Create a dedicated writable evidence host directory and mount it into Jenkins and the relevant tool containers. |
| Jenkins cannot archive the report | Report is outside the Jenkins workspace | Copy the evidence into `$WORKSPACE/evidence` before calling `archiveArtifacts`. |
| ZAP exits but no report is produced | Target is unreachable, startup delay is insufficient, or output path is wrong | Check target readiness, network reachability, scan arguments and the writable evidence mount. |
| Vault command reaches the wrong loopback interface | Container network mode differs from the lab's Linux host-network assumption | Verify where Vault listens and select a network path that resolves to the Vault service from the CLI container. |
| Image scan uses a different image than the build | Pipeline resolves a mutable tag again or rebuilds the application | Capture the image ID / digest once and pass that exact identity to scan and promotion stages. |
| `Bind for 127.0.0.1:8200 failed: port is already allocated` on `data2ai-vault` | The L01-01 Vault stack (`data2ai-vault-lab`) already holds the port — two Vaults can't share it | Keep the L01-01 Vault (the pipeline reaches `127.0.0.1:8200` via `--network host` either way): remove the `vault:` + `vault-init:` blocks from your `practice/docker-compose.yml` copy — or stop the L01-01 stack and let the embedded Vault serve. Export `VAULT_TOKEN` from whichever Vault actually runs. |
| `Bind for 127.0.0.1:8081 failed: port is already allocated` on `dtrack-apiserver` | A leftover standalone DTrack stack still runs | `docker rm -f observability-dtrack-frontend-1 observability-dtrack-apiserver-1 observability-dtrack-db-1` then `up -d`. |
| Observability stage fails: `dtrack-api-key` credential missing or HTTP 401 | `dtrack-init` failed or hasn't run yet | `docker logs data2ai-dtrack-init`; re-run it: `docker compose -f practice/docker-compose.yml up -d --force-recreate dtrack-init` (idempotent — reuses the stored admin password). Manual fallback: `:8082` → Teams → Automation → copy `odt_…` → `export DTRACK_API_KEY` → `up -d`. |
| Observability stage times out on `:8081` | apiserver still starting — first boot mirrors the NVD (v5 needs a fresh volume; can take several minutes) | `curl -s http://127.0.0.1:8081/api/version` until it answers; check `docker logs data2ai-dtrack-api`. |
| Compose fails: `Set DTRACK_DB_PASSWORD` | `practice/.env` missing — the DB password has no default (fail-closed) | `bash scripts/bootstrap-env.sh` then `up -d`. |
| ~20× `WARN The "X" variable is not set` on `up` | Stale `practice/docker-compose.yml` — compose interpolates `$VAR` at parse time; init scripts need `$$` escapes | Re-copy after merge: `git merge origin/main --no-edit` then `cp starter/docker-compose.yml practice/`. |
| `data2ai-dtrack-db` crash-loops, `unhealthy` | Leftover `practice_dtrack-pg` volume from a postgres:16 run — pg18 can't read it | `docker compose -f practice/docker-compose.yml rm -fs dtrack-db && docker volume rm practice_dtrack-pg && docker compose -f practice/docker-compose.yml up -d`. |
| `vault kv get` → `server gave HTTP response to HTTPS client` | The vault CLI defaults to https | Always `-e VAULT_ADDR=http://127.0.0.1:8200` on `docker exec`. |
| `vault kv get` → `invalid token` / `permission denied` | `.env`'s `VAULT_TOKEN` ≠ the token Vault actually booted with (e.g. `bootstrap-env.sh` re-run after `up`) | `T=$(docker exec data2ai-vault printenv VAULT_DEV_ROOT_TOKEN_ID)` → use `$T`; then `sed -i "s/^VAULT_TOKEN=.*/VAULT_TOKEN=$T/" practice/.env` and `up -d` to keep Jenkins' `vault-token` credential in sync. |
| `dtrack-init` → `admin password already changed` / `not in vault`, or Vault has no `secret/dtrack` after a reboot | Vault dev storage is in-memory — reboots lose every secret; or a previous run rotated the password without storing it — value unrecoverable | After reboots, re-seed: `docker compose -f practice/docker-compose.yml up vault-init` then `up dtrack-init` (idempotent). If the password is truly lost, wipe the **pair** `practice_dtrack-data` + `practice_dtrack-pg` together (`rm -fs dtrack-db` first — it owns the pg volume), `up -d dtrack-db dtrack-apiserver`, wait for `/api/version`, then `up dtrack-init`. ⚠ Never wipe `dtrack-data` alone — the DB keeps referencing the old KEK keyset and the apiserver refuses to boot (`KEK keyset mismatch` in its log). |
| `dtrack-upload.json` empty → `JSONDecodeError` (cosign signed fine) | Jenkins still holds a **stale** `dtrack-api-key` — `createCredentials` never overwrites an existing id, and an invalid key is rejected at the auth layer with an **empty body** (a valid-but-unauthorized key returns a real error message) | `dtrack-init` now retries via `updateCredentials` — re-run `up dtrack-init`, or update manually: Credentials → `dtrack-api-key` → Update, key from `vault kv get -field=api_key secret/dtrack`. |
| Upload stage → `The principal does not have permission to create project` | `autoCreate=true` requires `PROJECT_CREATION_UPLOAD`; `BOM_UPLOAD`/`VIEW_PORTFOLIO` are only the built-in Automation defaults | `dtrack-init` grants all three via `POST /api/v1/permission/{p}/team/{uuid}` (DT 5.x answers 405 to PUT). Re-run `up dtrack-init`, or grant under Teams → Automation → Permissions. |
| `POST /job/securebank-release/build` → `403 No valid crumb was included` | The crumb is session-bound — it must be fetched with a cookie jar (`-c`) and replayed with it (`-b`); parsing the issuer JSON by field position also breaks when order changes | Fetch crumb+jar in one call, or skip CSRF entirely with the bundled CLI (works for builds and `groovy =` scripts incl. approving `input` gates): `docker exec data2ai-jenkins sh -c 'cd /tmp && curl -sO http://127.0.0.1:8080/jnlpJars/jenkins-cli.jar && java -jar jenkins-cli.jar -s http://127.0.0.1:8080 -auth admin:admin build securebank-release'` |
| Trivy stage fails pulling its DB (`OCI error` / rate limit on `mirror.gcr.io`) | mirror registry flakiness; without a cache volume the ~150 MB DB re-downloads every run | Solution pins `-e TRIVY_DB_REPOSITORY=ghcr.io/aquasecurity/trivy-db` + `-v data2ai-trivy-cache:/root/.cache` — sync the current `solution/Jenkinsfile` to `practice/`. |
| Tool containers: `i/o timeout` resolving registries while host DNS works | Container bridge DNS broken after a host/VM reboot — NAT'd lookups die on the ICS resolver | `docker restart` may not restore it; run external-pull tools with `--network host` (trivy/curl stages already do). |
| Build stage → `invalid checksum digest length` | Hand-transcribed digest in the pinned `FROM …@sha256:` line | Re-fetch the real digest (`docker buildx imagetools inspect <img>:<tag>` or the registry API) — never retype it from a screenshot. |

---

## Real VM validation

The course validation environment is the Vagrant guest `ubuntu-vg`, documented with an approximately 9.8 GB logical volume. The baseline exercise reported:

- Docker Compose stack became healthy in approximately 40 seconds.
- The solution pipeline produced the expected evidence files.
- The static grader returned `9/9 PASS` against the solution copy.
- The ZAP image was the largest pull (approximately 2.5 GB in that recorded run) and should be pre-staged when working with a restricted network.

These are reference observations from the course VM, not performance guarantees. Image sizes, pull times and health-check duration vary by image revision, registry and VM resources. Record the actual values observed in your own run.

---

## Security notes and production considerations

This lab intentionally optimises for a small, disposable VM. It is not a production Jenkins reference architecture.

For a production implementation:

- Do not expose the controller's Docker socket to untrusted pipeline jobs.
- Prefer isolated, short-lived build agents with narrowly scoped permissions.
- Separate controller and build execution responsibilities.
- Use immutable tool image digests and a controlled image mirror for air-gapped operation.
- Manage Vault authentication with short-lived, narrowly scoped policies and an appropriate authentication method.
- Keep signing keys in a managed signing service or hardware-backed key store where feasible; restrict who can invoke signing.
- Verify image signatures and attestations before deployment.
- Define explicit thresholds for every scanner, including treatment of tool errors and unavailable services.
- Protect evidence archives against alteration and apply appropriate retention and access controls.
- Require authenticated, attributable release approvals and record the approver and decision.
- Promote the exact artifact that passed validation; do not rebuild between validation and release.

**Completion criterion:** the lab is complete when the pipeline enforces every required security gate, keeps application secrets out of Jenkins job configuration and evidence, records the identity of the validated artifact, preserves verifiable build evidence, and waits for an authorised human release decision.
