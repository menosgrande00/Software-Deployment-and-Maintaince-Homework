"""Notes API: a small Flask service with health, metrics, logs and traces."""
import itertools
import logging
import time
from datetime import datetime, timezone

from flask import Flask, g, jsonify, request
from opentelemetry import trace
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from werkzeug.exceptions import HTTPException

from app.observability import LATENCY, NOTES, REQUESTS, setup_logging, setup_tracing

log = setup_logging()
app = Flask(__name__)
setup_tracing(app)
tracer = trace.get_tracer("notes-api")

notes = {}                    # notes are kept in memory
next_id = itertools.count(1)
NOTES.set_function(lambda: len(notes))


# ---------- Record a metric and a log line for every request ----------

@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    if endpoint in ("/health", "/metrics"):
        return response

    seconds = time.perf_counter() - g.start
    status = response.status_code
    REQUESTS.labels(request.method, endpoint, status).inc()
    LATENCY.labels(endpoint).observe(seconds)

    level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
    log.log(level, f"{request.method} {request.full_path.rstrip('?')} {status}",
            extra={"fields": {"status": status, "duration_ms": round(seconds * 1000, 1)}})
    return response


@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        return jsonify(error=error.description), error.code
    log.exception("unhandled error")
    return jsonify(error="internal server error"), 500


# ---------- Endpoints ----------

@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.get("/notes")
def get_notes():
    # Demo options: ?delay=2 makes a slow request, ?fail=1 causes a 500 error
    if delay := request.args.get("delay", type=float):
        with tracer.start_as_current_span("slow_operation"):
            time.sleep(min(delay, 5))
    if request.args.get("fail") == "1":
        raise RuntimeError("simulated failure")

    if "id" not in request.args:
        return jsonify(list(notes.values()))

    note_id = request.args.get("id", type=int)
    if note_id is None:
        return jsonify(error="id must be a number"), 400
    if note_id not in notes:
        return jsonify(error="note not found"), 404
    return jsonify(notes[note_id])


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or not data.get("title") or not data.get("content"):
        return jsonify(error="title and content are required"), 400

    note = {
        "id": next(next_id),
        "title": str(data["title"]),
        "content": str(data["content"]),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    notes[note["id"]] = note
    return jsonify(note), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
