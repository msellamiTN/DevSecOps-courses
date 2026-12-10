from __future__ import annotations

import os
import time
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from .auth import AuthenticationError, Principal, authenticate_bearer
from .gateway import ToolGateway
from .memory import build_approval_store, build_run_memory
from .planner import LLMPlanner, PlannerUnavailable, build_planner
from .policy import PolicyEngine
from .rank import build_reranker
from .telemetry import AGENT_RUNS, APPROVALS, RUN_DURATION, TOOL_CALLS, logger

POLICY_PATH = Path(os.getenv("AGENT_POLICY_PATH", str(Path(__file__).resolve().parents[1] / "config" / "policy.yaml")))
policy = PolicyEngine.from_file(POLICY_PATH)
gateway = ToolGateway(policy, approvals=build_approval_store(ttl_seconds=600))
reranker = build_reranker()
run_memory = build_run_memory(reranker=reranker)
planner = build_planner(policy.policy["tools"])
tracer = trace.get_tracer("data2ai.secure-agentops")

app = FastAPI(title="SecureBank AgentOps Lab", version="0.2.0", description="Training agent with an independent tool authorization gateway, Vault-backed secrets, optional LLM planner and durable memory.")
bearer = HTTPBearer(auto_error=False)


class RunRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    approval_id: str | None = None


class RunResponse(BaseModel):
    run_id: str
    status: str
    tool: str | None = None
    reason: str | None = None
    result: dict | None = None
    request_id: str | None = None


def current_principal(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> Principal:
    try:
        return authenticate_bearer(credentials.credentials if credentials else None)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


def _remember(run_id: str, actor_id: str, message: str, tool_name: str | None, status: str) -> None:
    if run_memory is not None:
        run_memory.record(run_id, actor_id, message, tool_name, status)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {
        "status": "ok",
        "mode": planner.name,
        "secrets": "vault" if os.getenv("VAULT_ADDR") else "env",
        "memory": "sqlite" if run_memory else "none",
        "ranker": reranker.name if reranker else "none",
    }


@app.get("/agent/memory")
def agent_memory(principal: Annotated[Principal, Depends(current_principal)]) -> dict:
    """What the agent remembers about this caller — recent runs, most recent first."""
    if run_memory is None:
        return {"actor_id": principal.actor_id, "memory": "volatile/none", "runs": []}
    return {"actor_id": principal.actor_id, "memory": "durable/sqlite", "runs": run_memory.recent(principal.actor_id)}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/agent/run", response_model=RunResponse)
def run_agent(payload: RunRequest, principal: Annotated[Principal, Depends(current_principal)]) -> RunResponse:
    run_id = str(uuid.uuid4())
    start = time.perf_counter()
    with RUN_DURATION.time():
        with tracer.start_as_current_span("invoke_agent") as span:
            span.set_attribute("gen_ai.operation.name", "invoke_agent")
            span.set_attribute("gen_ai.agent.name", "securebank-assistant")
            span.set_attribute("agent.run.id", run_id)
            span.set_attribute("agent.actor.id", principal.actor_id)
            # Do not attach raw user prompt or credentials to span attributes.
            try:
                proposed = planner.plan(payload.message, context=run_memory.context_lines(principal.actor_id, query=payload.message) if run_memory else None)
            except PlannerUnavailable as exc:
                AGENT_RUNS.labels(outcome="denied").inc()
                logger.info("planner_unavailable", extra={"event": "planner_unavailable", "run_id": run_id, "actor_id": principal.actor_id})
                return RunResponse(run_id=run_id, status="denied", reason=str(exc))
            if proposed is None:
                AGENT_RUNS.labels(outcome="no_tool").inc()
                logger.info("agent_run_no_tool", extra={"event": "agent_run_no_tool", "run_id": run_id, "actor_id": principal.actor_id})
                _remember(run_id, principal.actor_id, payload.message, None, "completed")
                return RunResponse(run_id=run_id, status="completed", result={"message": "No business tool was required."})

            with tracer.start_as_current_span("execute_tool") as tool_span:
                tool_span.set_attribute("gen_ai.operation.name", "execute_tool")
                tool_span.set_attribute("gen_ai.tool.name", proposed.tool_name)
                tool_span.set_attribute("agent.run.id", run_id)
                outcome = gateway.execute(principal.actor_id, proposed.tool_name, proposed.arguments, payload.approval_id)
                status = outcome["status"]
                TOOL_CALLS.labels(tool=proposed.tool_name, decision=status).inc()
                span.set_attribute("security.policy.decision", status)
                tool_span.set_attribute("security.policy.decision", status)
                logger.info("tool_gateway_decision", extra={"event": "tool_gateway_decision", "run_id": run_id, "actor_id": principal.actor_id, "tool": proposed.tool_name, "decision": status})
                if status == "denied":
                    tool_span.set_status(Status(StatusCode.ERROR, outcome.get("reason", "denied")))
                AGENT_RUNS.labels(outcome=status).inc()
                _remember(run_id, principal.actor_id, payload.message, proposed.tool_name, status)

                return RunResponse(
                    run_id=run_id,
                    status=status,
                    tool=proposed.tool_name,
                    reason=outcome.get("reason"),
                    result=outcome.get("result"),
                    request_id=outcome.get("request_id"),
                )
    # Histograms and spans are recorded even if the operation is denied.


@app.post("/approvals/{request_id}/approve")
def approve_request(request_id: str, principal: Annotated[Principal, Depends(current_principal)]) -> dict[str, str]:
    approved, reason = gateway.request_approval(request_id, principal.actor_id)
    decision = "approved" if approved else "denied"
    APPROVALS.labels(decision=decision).inc()
    logger.info("approval_decision", extra={"event": "approval_decision", "actor_id": principal.actor_id, "decision": decision})
    if not approved:
        raise HTTPException(status_code=403, detail=reason)
    return {"status": "approved", "approval_id": request_id, "note": "Approval is bound to the original requester, tool and arguments; it is single-use."}
