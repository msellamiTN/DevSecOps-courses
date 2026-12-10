# SecureBank demo API — hardened, digest-pinned base (same digest pattern as L02-02).
# Alpine userland: musl + minimal package set → the Trivy HIGH/CRITICAL gate
# actually passes; a stale debian-slim pin accumulates open CVEs.
FROM python:3.12-alpine@sha256:f78d4aeebc7903c6a445e7480e2d765dc0f67e6d235564e66f1f556172e60612

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --chown=10001:10001 app.py /app/app.py

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"]

ENTRYPOINT ["python", "/app/app.py"]
