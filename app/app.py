import os
import time
import math
import random
from flask import Flask, jsonify, render_template, request
import psutil
from prometheus_client import Counter, Gauge, Histogram, generate_latest

from kubernetes_ai import get_cluster_summary
from llm import ask_gemini

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
TEMPLATE_DIR = (
    os.path.join(BASE_DIR, "templates")
    if os.path.isdir(os.path.join(BASE_DIR, "templates"))
    else os.path.join(PROJECT_DIR, "templates")
)
STATIC_DIR = (
    os.path.join(BASE_DIR, "static")
    if os.path.isdir(os.path.join(BASE_DIR, "static"))
    else os.path.join(PROJECT_DIR, "static")
)

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)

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


def collect_local_metrics():
    """Return the same runtime metric shape used by /metrics-json."""
    cpu = psutil.cpu_percent(interval=None)
    memory = psutil.virtual_memory().percent
    CPU_GAUGE.set(cpu)
    MEMORY_GAUGE.set(memory)
    return {
        "cpu": cpu,
        "memory": memory,
        "pod_name": os.getenv("HOSTNAME", "local"),
    }


@app.route("/")
def home():
    """Basic health endpoint for browser and Kubernetes checks."""
    return (
        "AI-powered Kubernetes demo service is running.\n"
        "Try /load?seconds=3&intensity=80, /metrics-json, or /chat\n",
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
    return jsonify(collect_local_metrics())


@app.route("/metrics")
def metrics():
    """Expose Prometheus-format metrics."""
    REQUEST_COUNT.labels(endpoint="/metrics").inc()
    CPU_GAUGE.set(psutil.cpu_percent(interval=None))
    MEMORY_GAUGE.set(psutil.virtual_memory().percent)
    return generate_latest(), 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/chat", methods=["GET"])
def chat_page():
    """Render the AI Kubernetes Assistant dashboard chat page."""
    REQUEST_COUNT.labels(endpoint="/chat").inc()
    return render_template("chat.html")


@app.route("/chat", methods=["POST"])
def chat_api():
    """Answer Kubernetes troubleshooting questions using metrics + cluster context."""
    REQUEST_COUNT.labels(endpoint="/chat").inc()
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()

    if not message:
        return jsonify({"answer": "Please enter a Kubernetes question to analyze."}), 400

    # AI flow: collect live app metrics and Kubernetes state, then pass both
    # as grounded context to Gemini so answers are specific to this cluster.
    metrics_data = collect_local_metrics()
    cluster_summary = get_cluster_summary()
    context = {
        "application_metrics": metrics_data,
        "kubernetes_cluster": cluster_summary,
    }

    answer = ask_gemini(message, context)
    return jsonify({"answer": answer})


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
