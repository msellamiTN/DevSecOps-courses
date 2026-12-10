from __future__ import annotations

import logging
import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter, Histogram


resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "securebank-agent")})
provider = TracerProvider(resource=resource)
endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4317")
if os.getenv("OTEL_EXPORT_ENABLED", "true").lower() == "true":
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint, insecure=True)))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("data2ai.secure-agentops", "0.1.0")

AGENT_RUNS = Counter("agent_runs_total", "Agent runs", ["outcome"])
TOOL_CALLS = Counter("agent_tool_calls_total", "Tool gateway decisions", ["tool", "decision"])
APPROVALS = Counter("agent_approvals_total", "Human approval decisions", ["decision"])
RUN_DURATION = Histogram("agent_run_duration_seconds", "Agent request duration")


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        import json
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(record, "event", record.getMessage()),
            "run_id": getattr(record, "run_id", None),
            "actor_id": getattr(record, "actor_id", None),
            "tool": getattr(record, "tool", None),
            "decision": getattr(record, "decision", None),
        }
        return json.dumps(payload, separators=(",", ":"))


logger = logging.getLogger("agentops")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(JsonLogFormatter())
if not logger.handlers:
    logger.addHandler(handler)
logger.propagate = False
