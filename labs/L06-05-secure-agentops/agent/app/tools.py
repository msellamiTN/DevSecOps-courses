from __future__ import annotations

import os
from typing import Any

import httpx

from .secrets import secret


def gitlab_pipeline_status(arguments: dict[str, Any]) -> dict[str, Any]:
    """Real read-only GitLab call: latest pipeline for a project.

    The PAT is read from Vault (`secret/agent/gitlab`) at call time — the
    token never lives in the image or in the code. GITLAB_URL/GITLAB_PAT
    env vars act as the fallback for non-Vault runs.
    """
    base_url = secret("agent/gitlab", "url", "GITLAB_URL")
    token = secret("agent/gitlab", "token", "GITLAB_PAT")
    if not base_url or not token:
        return {"ok": False, "error": "gitlab_not_configured", "hint": "seed secret/agent/gitlab in Vault or set GITLAB_URL/GITLAB_PAT"}

    project_id = int(arguments["project_id"])
    try:
        response = httpx.get(
            f"{base_url.rstrip('/')}/api/v4/projects/{project_id}/pipelines",
            params={"per_page": "1"},
            headers={"PRIVATE-TOKEN": token},
            timeout=float(os.getenv("GITLAB_TIMEOUT_SECONDS", "8")),
        )
    except httpx.HTTPError as exc:
        return {"ok": False, "error": "gitlab_unreachable", "detail": exc.__class__.__name__}

    if response.status_code != 200:
        return {"ok": False, "error": "gitlab_api_error", "http_status": response.status_code}

    pipelines = response.json()
    if not pipelines:
        return {"ok": True, "project_id": project_id, "pipeline": None}
    latest = pipelines[0]
    return {
        "ok": True,
        "project_id": project_id,
        "pipeline": {
            "id": latest.get("id"),
            "status": latest.get("status"),
            "ref": latest.get("ref"),
            "web_url": latest.get("web_url"),
        },
    }
