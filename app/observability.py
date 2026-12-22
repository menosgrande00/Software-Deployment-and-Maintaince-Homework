"""Logging, metrics and tracing setup."""
import json
import logging
import os
import sys
from datetime import datetime, timezone

from prometheus_client import Counter, Gauge, Histogram

STUDENT_ID = os.getenv("STUDENT_ID", "unknown")

# ---------- Logging: one JSON object per line ----------

class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "student_id": STUDENT_ID,
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_logging():
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # hide Flask's plain-text access log
    return logging.getLogger("notes-api")


# ---------- Metrics: read by Prometheus from /metrics ----------

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request duration in seconds", ["endpoint"])
NOTES = Gauge("notes_total", "Number of stored notes")
Gauge("app_info", "Student IDs shown on the dashboard", ["student_id"]).labels(STUDENT_ID).set(1)


# ---------- Tracing: sends a trace of every request to Jaeger ----------

def setup_tracing(app):
    if os.getenv("OTEL_ENABLED") != "true":
        return
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.flask import FlaskInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({"service.name": "notes-api"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))  # address from OTEL_EXPORTER_OTLP_ENDPOINT
    trace.set_tracer_provider(provider)
    FlaskInstrumentor().instrument_app(app, excluded_urls="health,metrics")
