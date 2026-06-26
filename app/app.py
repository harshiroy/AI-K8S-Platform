import os
import time
import math
import random
from flask import Flask, jsonify, request
import psutil
from prometheus_client import Counter, Gauge, Histogram, generate_latest

app = Flask(__name__)

REQUEST_COUNT = Counter(
    "ai_k8s_http_requests_total",
    "Total HTTP requests handled by the demo service",
    ["endpoint"],
)
LOAD_DURATION = Histogram(
    "ai_k8s_load_duration_seconds",
    "Time spent generating artificial load",
)
CPU_GAUGE = Gauge("ai_k8s_cpu_percent", "Current CPU usage percentage")
MEMORY_GAUGE = Gauge("ai_k8s_memory_percent", "Current memory usage percentage")


@app.route("/")
def home():
    """Basic health endpoint for browser and Kubernetes checks."""
    return (
        "AI-powered Kubernetes demo service is running.\n"
        "Try /load?seconds=3&intensity=80 or /metrics-json\n",
        200,
        {"Content-Type": "text/plain; charset=utf-8"},
    )


@app.route("/load")
def load():
    """Simulate variable CPU load so HPA and monitoring have useful data."""
    REQUEST_COUNT.labels(endpoint="/load").inc()
    seconds = min(int(request.args.get("seconds", 3)), 15)
    intensity = min(int(request.args.get("intensity", 65)), 95)

    end_time = time.time() + seconds
    result = 0.0

    with LOAD_DURATION.time():
        while time.time() < end_time:
            for i in range(1, 3000):
                result += math.sqrt(i) * random.random()
            time.sleep((100 - intensity) / 1000)

    cpu = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory().percent
    CPU_GAUGE.set(cpu)
    MEMORY_GAUGE.set(memory)

    return jsonify(
        {
            "status": "load_generated",
            "seconds": seconds,
            "intensity": intensity,
            "cpu_percent": cpu,
            "memory_percent": memory,
            "sample": round(result, 2),
        }
    )


@app.route("/metrics-json")
def metrics_json():
    """Expose simple runtime metrics for local testing and AI scripts."""
    REQUEST_COUNT.labels(endpoint="/metrics-json").inc()
    cpu = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory().percent
    CPU_GAUGE.set(cpu)
    MEMORY_GAUGE.set(memory)

    return jsonify(
        {
            "cpu": cpu,
            "memory": memory,
            "pod_name": os.getenv("HOSTNAME", "local"),
        }
    )


@app.route("/metrics")
def metrics():
    """Expose Prometheus-format metrics."""
    REQUEST_COUNT.labels(endpoint="/metrics").inc()
    CPU_GAUGE.set(psutil.cpu_percent(interval=None))
    MEMORY_GAUGE.set(psutil.virtual_memory().percent)
    return generate_latest(), 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/fail")
def fail():
    """Intentional failure endpoint to demonstrate Kubernetes self-healing."""
    REQUEST_COUNT.labels(endpoint="/fail").inc()
    os._exit(1)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        threaded=True,
        use_reloader=False,
    )
