from datetime import datetime, timezone

from flask import Flask, jsonify, request, Response

from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

licznik = Counter("log_attempts", "Number of password checks", ["found"])

@app.post("/log")
def log_attempt():
    data = request.get_json(silent=True) or {}
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hash_prefix": str(data.get("hash_prefix", ""))[:5],
        "found": bool(data.get("found")),
    }
    print(f"log: {entry}", flush=True)
    
    if entry["found"]: 
        licznik.labels(found="true").inc()
    else: 
        licznik.labels(found="false").inc()

    return jsonify({"status": "logged"}), 201

@app.get("/health")
def health():
    return jsonify({"status": "ok"})

@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(),
        content_type=CONTENT_TYPE_LATEST
    )