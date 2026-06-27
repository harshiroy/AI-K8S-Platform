def _load_kubernetes_config():
    """Load in-cluster config first, then local kubeconfig for development."""
    try:
        from kubernetes import config

        config.load_incluster_config()
        return True, "in_cluster"
    except Exception:
        try:
            from kubernetes import config

            config.load_kube_config()
            return True, "local_kubeconfig"
        except Exception as exc:
            return False, str(exc)


def get_pods(namespace=None):
    """Return pod name, status, namespace, and restart count."""
    loaded, error = _load_kubernetes_config()
    if not loaded:
        return {"error": f"Kubernetes config unavailable: {error}", "items": []}

    try:
        from kubernetes import client

        api = client.CoreV1Api()
        pods = (
            api.list_namespaced_pod(namespace)
            if namespace
            else api.list_pod_for_all_namespaces()
        )
        items = []
        for pod in pods.items:
            restarts = 0
            for status in pod.status.container_statuses or []:
                restarts += status.restart_count or 0
            items.append(
                {
                    "name": pod.metadata.name,
                    "namespace": pod.metadata.namespace,
                    "status": pod.status.phase,
                    "restarts": restarts,
                }
            )
        return {"items": items}
    except Exception as exc:
        return {"error": str(exc), "items": []}


def get_hpa(namespace=None):
    """Return HPA replica settings and CPU target details."""
    loaded, error = _load_kubernetes_config()
    if not loaded:
        return {"error": f"Kubernetes config unavailable: {error}", "items": []}

    try:
        from kubernetes import client

        api = client.AutoscalingV2Api()
        hpas = (
            api.list_namespaced_horizontal_pod_autoscaler(namespace)
            if namespace
            else api.list_horizontal_pod_autoscaler_for_all_namespaces()
        )
        items = []
        for hpa in hpas.items:
            cpu_target = "not configured"
            for metric in hpa.spec.metrics or []:
                if metric.type == "Resource" and metric.resource.name == "cpu":
                    target = metric.resource.target
                    cpu_target = (
                        f"{target.average_utilization}%"
                        if target.average_utilization is not None
                        else str(target.average_value)
                    )
            items.append(
                {
                    "name": hpa.metadata.name,
                    "namespace": hpa.metadata.namespace,
                    "current_replicas": hpa.status.current_replicas,
                    "desired_replicas": hpa.status.desired_replicas,
                    "min_replicas": hpa.spec.min_replicas,
                    "max_replicas": hpa.spec.max_replicas,
                    "cpu_target": cpu_target,
                }
            )
        return {"items": items}
    except Exception as exc:
        return {"error": str(exc), "items": []}


def get_services(namespace=None):
    """Return Kubernetes services with type and exposed ports."""
    loaded, error = _load_kubernetes_config()
    if not loaded:
        return {"error": f"Kubernetes config unavailable: {error}", "items": []}

    try:
        from kubernetes import client

        api = client.CoreV1Api()
        services = (
            api.list_namespaced_service(namespace)
            if namespace
            else api.list_service_for_all_namespaces()
        )
        items = []
        for service in services.items:
            ports = []
            for port in service.spec.ports or []:
                ports.append(
                    {
                        "port": port.port,
                        "target_port": str(port.target_port),
                        "node_port": port.node_port,
                    }
                )
            items.append(
                {
                    "name": service.metadata.name,
                    "namespace": service.metadata.namespace,
                    "type": service.spec.type,
                    "ports": ports,
                }
            )
        return {"items": items}
    except Exception as exc:
        return {"error": str(exc), "items": []}


def get_pod_logs(namespace="default", pod_name=None, tail_lines=40):
    """Return recent pod logs for troubleshooting restart or crash questions."""
    loaded, error = _load_kubernetes_config()
    if not loaded:
        return {"error": f"Kubernetes config unavailable: {error}", "logs": ""}

    try:
        from kubernetes import client

        api = client.CoreV1Api()
        if not pod_name:
            pods = api.list_namespaced_pod(namespace)
            pod_name = pods.items[0].metadata.name if pods.items else None

        if not pod_name:
            return {"logs": "No pods found for log collection."}

        logs = api.read_namespaced_pod_log(
            name=pod_name,
            namespace=namespace,
            tail_lines=tail_lines,
        )
        return {"pod": pod_name, "namespace": namespace, "logs": logs}
    except Exception as exc:
        return {"error": str(exc), "logs": ""}


def get_cluster_summary():
    """Build a compact summary for Gemini to use in answers."""
    pods = get_pods()
    hpa = get_hpa()
    services = get_services()

    pod_items = pods.get("items", [])
    running_pods = len([pod for pod in pod_items if pod.get("status") == "Running"])
    total_restarts = sum(pod.get("restarts", 0) for pod in pod_items)

    summary = {
        "pods": {
            "running": running_pods,
            "total": len(pod_items),
            "total_restarts": total_restarts,
            "items": pod_items[:20],
            "error": pods.get("error"),
        },
        "hpa": {
            "items": hpa.get("items", []),
            "error": hpa.get("error"),
        },
        "services": {
            "items": services.get("items", [])[:20],
            "error": services.get("error"),
        },
    }

    if pod_items:
        first_pod = pod_items[0]
        summary["sample_logs"] = get_pod_logs(
            namespace=first_pod["namespace"],
            pod_name=first_pod["name"],
        )

    return summary
