# Kubernetes, Monitoring, and Graph Commands

Run commands from the project root:

```powershell
cd C:\Users\Lenovo\Downloads\AI-K8S-Platform\ai-k8s-project
```

## 1. Build Docker Image

Start Docker Desktop first.

```powershell
docker build -t ai-k8s-app:latest -f docker/Dockerfile .
```

## 2. Start Minikube

```powershell
minikube start
minikube addons enable metrics-server
minikube image load ai-k8s-app:latest
```

## 3. Deploy App To Kubernetes

```powershell
kubectl apply -f k8s/
kubectl get pods
kubectl get svc
kubectl get hpa
```

## 4. Open App

```powershell
minikube service ai-k8s-service
```

If it does not open automatically:

```powershell
minikube service ai-k8s-service --url
```

## 5. Test Self-Healing

```powershell
kubectl get pods
kubectl delete pod <pod-name>
kubectl get pods -w
```

Viva line:

```text
This demonstrates Kubernetes self-healing because the Deployment controller automatically recreates failed pods.
```

## 6. Generate Load For HPA

Replace `<APP-URL>` with the Minikube service URL.

```powershell
for ($i=1; $i -le 10; $i++) {
  curl "<APP-URL>/load?seconds=5&intensity=95"
}
```

Check scaling:

```powershell
kubectl get hpa
kubectl get pods
```

## 7. Deploy Prometheus And Grafana

```powershell
kubectl apply -f monitoring/prometheus.yaml
kubectl apply -f monitoring/grafana.yaml
```

Open Prometheus:

```powershell
minikube service prometheus-service -n monitoring
```

Open Grafana:

```powershell
minikube service grafana-service -n monitoring
```

Grafana login:

```text
username: admin
password: admin
```

## 8. Add Prometheus Data Source In Grafana

Use this URL:

```text
http://prometheus-service.monitoring.svc.cluster.local:9090
```

## 9. Import Dashboard

In Grafana:

1. Go to Dashboards.
2. Click New.
3. Click Import.
4. Upload this file:

```text
monitoring/grafana-dashboard.json
```

## 10. Prometheus Queries For Graphs

HTTP request rate:

```promql
rate(ai_k8s_http_requests_total[1m])
```

CPU percent:

```promql
ai_k8s_cpu_percent
```

Memory percent:

```promql
ai_k8s_memory_percent
```

Average load endpoint duration:

```promql
rate(ai_k8s_load_duration_seconds_sum[1m]) / rate(ai_k8s_load_duration_seconds_count[1m])
```

Service health:

```promql
up
```
