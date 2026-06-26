# AI-Powered Kubernetes Platform for Failure Recovery and Resource Scaling

This final-year engineering project demonstrates a production-style but beginner-friendly platform that combines Python, Docker, Kubernetes, Prometheus, Grafana, and machine learning.

The system shows:

- Kubernetes self-healing through automatic pod recovery.
- AI-based failure prediction using anomaly detection.
- Intelligent resource scaling using Kubernetes HPA and AI recommendations.

## Project Structure

```text
ai-k8s-project/
|-- app/
|   |-- app.py
|   `-- requirements.txt
|-- docker/
|   `-- Dockerfile
|-- k8s/
|   |-- deployment.yaml
|   |-- service.yaml
|   `-- hpa.yaml
|-- monitoring/
|   |-- prometheus.yaml
|   `-- grafana.yaml
|-- ai/
|   |-- collect_metrics.py
|   |-- train_model.py
|   |-- predict_failure.py
|   `-- requirements.txt
`-- README.md
```

## File Guide

### app/app.py

Creates a Flask microservice with four endpoints:

- `/` returns service health.
- `/load` simulates CPU load for scaling tests.
- `/metrics-json` returns CPU and memory values.
- `/metrics` exposes Prometheus-format metrics.
- `/fail` intentionally exits the process to demonstrate Kubernetes self-healing.

### app/requirements.txt

Lists Flask, psutil, and Prometheus client dependencies required by the microservice.

### docker/Dockerfile

Builds a lightweight Python container, installs dependencies, exposes port `5000`, and starts the Flask app.

### k8s/deployment.yaml

Deploys two replicas of the application with CPU and memory requests, limits, readiness probes, and liveness probes.

### k8s/service.yaml

Exposes the application as a NodePort service on port `30080`.

### k8s/hpa.yaml

Configures Kubernetes Horizontal Pod Autoscaler to scale from 2 to 6 pods when average CPU usage crosses 60%.

### monitoring/prometheus.yaml

Creates a monitoring namespace, Prometheus configuration, Prometheus deployment, and NodePort service.

### monitoring/grafana.yaml

Deploys Grafana and exposes it on NodePort `30300`. Default login is `admin/admin`.

### ai/collect_metrics.py

Generates realistic sample Kubernetes metrics, including CPU, memory, pod restarts, latency, and failure labels.

### ai/train_model.py

Trains an Isolation Forest anomaly detection model and saves both model artifacts and prediction output.

### ai/predict_failure.py

Loads the trained model, predicts high-risk states, and prints recommended operational actions.

### ai/requirements.txt

Lists Python packages required for the AI module.

## Setup Requirements

Install these tools:

- Python 3.10 or newer
- Docker
- Minikube
- kubectl

Start a local Kubernetes cluster:

```bash
minikube start
```

Enable metrics server for HPA:

```bash
minikube addons enable metrics-server
```

## Run the Application Locally

```bash
cd ai-k8s-project/app
pip install -r requirements.txt
set PORT=5050
python app.py
```

Open:

```text
http://localhost:5050/
http://localhost:5050/load?seconds=5&intensity=80
```

In VS Code, press `F5` and choose `Run Flask App`, or run the `Run Flask App` task. Both use local port `5050`.

## Build Docker Image

Run from the `ai-k8s-project` directory:

```bash
docker build -t ai-k8s-app:latest -f docker/Dockerfile .
```

For Minikube, load the image into the cluster:

```bash
minikube image load ai-k8s-app:latest
```

## Deploy to Kubernetes

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
```

Check resources:

```bash
kubectl get pods
kubectl get svc
kubectl get hpa
```

Open the application:

```bash
minikube service ai-k8s-service
```

## Demonstrate Self-Healing

Delete one running pod:

```bash
kubectl get pods
kubectl delete pod <pod-name>
kubectl get pods -w
```

Expected result: Kubernetes automatically creates a replacement pod because the Deployment desired state is two replicas.

You can also trigger application failure:

```bash
curl http://<node-ip>:30080/fail
kubectl get pods -w
```

The liveness and deployment controller mechanisms recover the failed container or pod.

## Deploy Monitoring

```bash
kubectl apply -f monitoring/prometheus.yaml
kubectl apply -f monitoring/grafana.yaml
```

Open dashboards:

```bash
minikube service prometheus-service -n monitoring
minikube service grafana-service -n monitoring
```

In Grafana, add Prometheus as a data source:

```text
http://prometheus-service.monitoring.svc.cluster.local:9090
```

Useful metrics to discuss:

- CPU usage
- Memory usage
- Pod restart count
- Number of running replicas
- Response latency during load

## Run the AI Module

```bash
cd ai-k8s-project/ai
pip install -r requirements.txt
python collect_metrics.py --rows 250 --output metrics.csv
python train_model.py --input metrics.csv --model failure_model.pkl --predictions predicted.csv
python predict_failure.py --model failure_model.pkl --input metrics.csv
```

Expected result: the AI module prints high-risk states and recommended actions such as scaling before CPU saturation or investigating memory pressure.

If Pandas or Scikit-learn fail to install on a very new Python version, the scripts still run in fallback mode using Python's standard library:

```powershell
cd C:\Users\Lenovo\Downloads\AI-K8S-Platform\ai-k8s-project\ai
& "C:\Users\Lenovo\AppData\Local\Programs\Python\Python314\python.exe" .\collect_metrics.py
& "C:\Users\Lenovo\AppData\Local\Programs\Python\Python314\python.exe" .\train_model.py
& "C:\Users\Lenovo\AppData\Local\Programs\Python\Python314\python.exe" .\predict_failure.py
```

## Complete System Workflow

1. A Flask microservice runs inside Docker.
2. Kubernetes deploys the service with two replicas.
3. Kubernetes monitors pod health using probes.
4. If a pod fails, Kubernetes automatically recreates or restarts it.
5. Prometheus collects operational metrics from the cluster.
6. Grafana visualizes CPU, memory, pod status, and restart behavior.
7. The AI module analyzes metrics using Isolation Forest anomaly detection.
8. High-risk states are identified before visible failure.
9. HPA scales pods based on CPU usage.
10. AI recommendations explain when proactive scaling or investigation is needed.

## Testing Steps

### Test 1: Application Health

```bash
curl http://localhost:5050/
```

Expected: JSON response showing service status as running.

### Test 2: Load Generation

```bash
curl "http://localhost:5050/load?seconds=10&intensity=90"
```

Expected: CPU usage increases and HPA may scale pods after metrics are available.

### Test 3: Kubernetes Self-Healing

```bash
kubectl delete pod <pod-name>
kubectl get pods -w
```

Expected: a new pod is created automatically.

### Test 4: HPA Scaling

Generate repeated load:

```bash
for i in 1 2 3 4 5; do curl "http://<node-ip>:30080/load?seconds=10&intensity=95"; done
kubectl get hpa -w
```

Expected: replica count increases when CPU utilization rises.

### Test 5: AI Failure Prediction

```bash
python collect_metrics.py
python train_model.py
python predict_failure.py
```

Expected: high-risk metric records and recommended actions are printed.

## Viva-Ready Explanation

This project transforms Kubernetes from a reactive platform into a more intelligent self-healing platform. Kubernetes already provides automatic recovery and horizontal scaling, while the AI layer studies system metrics such as CPU usage, memory usage, restarts, and latency. By detecting anomalies, the platform can identify high-risk behavior before complete service failure. This improves availability, reduces downtime, and helps engineers take proactive scaling or recovery actions.

In simple words:

> Kubernetes recovers the application after failure, and AI helps predict risky conditions before failure happens.

## Future Enhancements

- Connect AI scripts directly to the Prometheus HTTP API.
- Add Grafana dashboard provisioning as code.
- Use custom Kubernetes metrics for predictive autoscaling.
- Add alerting with Alertmanager.
- Deploy to a cloud Kubernetes service such as EKS, AKS, or GKE.
- Replace simulated metrics with real cluster metrics.
- Add CI/CD using GitHub Actions.
- Store model predictions in a database for historical analysis.
