# Linux/amd64 training agent. Adapt the release artifact names for ARM64.
ARG AGENT_BASE_IMAGE=jenkins/inbound-agent:3398.v6017b_7079644-1-jdk21
FROM ${AGENT_BASE_IMAGE}

ARG SEMGREP_VERSION=1.188.0
ARG TRIVY_VERSION=0.77.0
ARG SYFT_VERSION=1.57.2
ARG COSIGN_VERSION=3.1.6

USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git jq python3 python3-venv bash tar gzip unzip \
    && rm -rf /var/lib/apt/lists/*

# Semgrep CLI (version pinned).
RUN python3 -m venv /opt/semgrep \
    && /opt/semgrep/bin/pip install --no-cache-dir "semgrep==${SEMGREP_VERSION}" \
    && ln -s /opt/semgrep/bin/semgrep /usr/local/bin/semgrep

# Trivy CLI (version-pinned official GitHub release artifact).
RUN set -eux; \
    curl -fsSL "https://github.com/aquasecurity/trivy/releases/download/v${TRIVY_VERSION}/trivy_${TRIVY_VERSION}_Linux-64bit.tar.gz" -o /tmp/trivy.tar.gz; \
    tar -xzf /tmp/trivy.tar.gz -C /usr/local/bin trivy; \
    rm -f /tmp/trivy.tar.gz; \
    trivy --version

# Syft CLI (version-pinned installer from the upstream project).
RUN curl -sSfL https://raw.githubusercontent.com/anchore/syft/main/install.sh \
    | sh -s -- -b /usr/local/bin "v${SYFT_VERSION}" \
    && syft version

# Cosign CLI (version-pinned official release artifact).
RUN curl -fsSL "https://github.com/sigstore/cosign/releases/download/v${COSIGN_VERSION}/cosign-linux-amd64" \
      -o /usr/local/bin/cosign \
    && chmod 0755 /usr/local/bin/cosign \
    && cosign version

USER jenkins
