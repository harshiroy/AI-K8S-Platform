<#
Automated deployment helper for the AI-K8S platform.
Run from the project root with PowerShell:

  .\deploy.ps1

This script builds the Docker image, starts Minikube, enables metrics-server,
loads the image into Minikube, and deploys the Kubernetes and monitoring manifests.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Write-Section {
    param([string]$Message)
    Write-Host "\n=== $Message ===" -ForegroundColor Cyan
}

function Run-Command {
    param([string]$Command)
    Write-Host "Running: $Command" -ForegroundColor Yellow
    Invoke-Expression $Command
}

function Ensure-Command {
    param([string]$Name, [string]$CheckCommand)
    try {
        Invoke-Expression $CheckCommand | Out-Null
        Write-Host "$Name is available." -ForegroundColor Green
        return $true
    } catch {
        Write-Host "$Name is not available or failed to run." -ForegroundColor Red
        return $false
    }
}

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $Root

Write-Section 'Checking required tools'
$missing = @()
if (-not (Ensure-Command 'Python' 'python --version')) { $missing += 'Python' }
if (-not (Ensure-Command 'Docker' 'docker version --format "{{.Client.Version}}"')) { $missing += 'Docker' }
if (-not (Ensure-Command 'Minikube' 'minikube version')) { $missing += 'Minikube' }
if (-not (Ensure-Command 'kubectl' 'kubectl version --client --short')) { $missing += 'kubectl' }

if ($missing.Count -gt 0) {
    Write-Host "Missing required tools: $($missing -join ', ')" -ForegroundColor Red
    Write-Host 'Install the missing tools before running deploy.ps1.' -ForegroundColor Red
    exit 1
}

Write-Section 'Starting Minikube and enabling metrics-server'
Run-Command 'minikube delete --all --purge'
Run-Command 'minikube start --driver=docker'
Run-Command 'minikube addons enable metrics-server'

Write-Section 'Building Docker image'
Run-Command 'docker build -t ai-k8s-app:latest -f docker\Dockerfile .' 

Write-Section 'Loading image into Minikube'
Run-Command 'minikube image load ai-k8s-app:latest'

Write-Section 'Deploying Kubernetes resources'
Run-Command 'kubectl apply -f k8s/deployment.yaml'
Run-Command 'kubectl apply -f k8s/service.yaml'
Run-Command 'kubectl apply -f k8s/hpa.yaml'

Write-Section 'Deploying Monitoring'
Run-Command 'kubectl apply -f monitoring/prometheus.yaml'
Run-Command 'kubectl apply -f monitoring/grafana.yaml'

Write-Section 'Verification'
Run-Command 'kubectl get pods -A'
Run-Command 'kubectl get svc -A'
Run-Command 'kubectl get hpa'

Write-Section 'Service URLs'
try {
    $appUrl = minikube service ai-k8s-service --url
    Write-Host "Application URL: $appUrl" -ForegroundColor Green
} catch {
    Write-Host 'Could not resolve ai-k8s-service URL automatically.' -ForegroundColor Yellow
}
try {
    $promUrl = minikube service prometheus-service -n monitoring --url
    Write-Host "Prometheus URL: $promUrl" -ForegroundColor Green
} catch {
    Write-Host 'Could not resolve Prometheus URL automatically.' -ForegroundColor Yellow
}
try {
    $grafUrl = minikube service grafana-service -n monitoring --url
    Write-Host "Grafana URL: $grafUrl" -ForegroundColor Green
} catch {
    Write-Host 'Could not resolve Grafana URL automatically.' -ForegroundColor Yellow
}

Pop-Location
Write-Section 'Deployment complete'
Write-Host 'If there are errors, please review the output and fix Docker/Minikube connectivity.' -ForegroundColor Yellow
