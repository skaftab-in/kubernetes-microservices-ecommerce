# Monitoring Detailed Guide

This document provides a detailed overview of the monitoring stack used in the microservices application, comprising Prometheus for metrics collection and Grafana for visualization.

## Architecture Overview

The monitoring system consists of three main components:

1.  **Exporters**: The microservices themselves, which expose metrics at a specific endpoint (usually `/metrics`).
2.  **Prometheus**: The time-series database that scrapes (collects) these metrics at regular intervals.
3.  **Grafana**: The visualization tool that queries Prometheus and displays the data in dashboards.

## 1. Metrics Exposition (The Application Layer)

Each microservice (User, Product, Order) uses the `prometheus-flask-exporter` library. This library automatically instruments the Flask application to track:

-   Request duration
-   Request count
-   Error rates
-   Memory usage

### Code Implementation

In `app.py`:

```python
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)
```

This exposes a `/metrics` endpoint on the service. For example, `http://user-service:8000/metrics` returns data in a format Prometheus understands:

```text
# HELP flask_http_request_total Total number of HTTP requests
# TYPE flask_http_request_total counter
flask_http_request_total{method="GET",status="200"} 123.0
```

## 2. Prometheus Configuration

Prometheus is configured via a ConfigMap in `k8s/monitoring/prometheus.yaml`.

### Scrape Configuration

The `scrape_configs` section tells Prometheus where to find the metrics.

```yaml
scrape_configs:
  - job_name: 'user-service'
    static_configs:
      - targets: ['user-service.backend.svc.cluster.local:8000']
```

-   **job_name**: A label attached to all metrics from this target.
-   **targets**: The DNS name and port of the service to scrape.

### Deployment Details

Prometheus is deployed as a single-replica Deployment in the `monitoring` namespace. It uses a PersistentVolume to store the metrics data, ensuring data is not lost if the pod restarts.

## 3. Grafana Configuration

Grafana is deployed in the `monitoring` namespace and is pre-configured to connect to Prometheus.

### Data Source

A ConfigMap `grafana-datasources` defines Prometheus as the default data source.

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    url: http://prometheus.monitoring.svc.cluster.local:9090
    access: proxy
    isDefault: true
```

This configuration allows Grafana to query the Prometheus service directly within the cluster network.

## 4. Dashboards

Dashboards are JSON files that define the visualization panels. We use a custom dashboard to monitor the microservices.

### Key Metrics Monitored

1.  **Request Rate**: The number of requests per second.
    -   Query: `sum(rate(flask_http_request_total[5m])) by (job)`
2.  **Response Time**: The 95th percentile of request duration.
    -   Query: `histogram_quantile(0.95, sum(rate(flask_http_request_duration_seconds_bucket[5m])) by (job, le))`
3.  **Error Rate**: The percentage of requests returning 4xx or 5xx status codes.
    -   Query: `sum(rate(flask_http_request_total{status=~"4..|5.."}[5m])) / sum(rate(flask_http_request_total[5m])) * 100`
4.  **Memory Usage**: The resident memory used by the process.
    -   Query: `process_resident_memory_bytes / 1024 / 1024`

### Visualization Types

-   **Graph**: Used for metrics that change over time (Request Rate, Response Time).
-   **Gauge**: Used for instantaneous values (Current Memory Usage, Health Status).
-   **Bar Gauge**: Used for comparing values across services.

## 5. Accessing Monitoring Tools

### Prometheus UI

Access at `http://<minikube-ip>:30090`.
Use this to debug raw queries and verify that targets are being scraped (Status -> Targets).

### Grafana UI

Access at `http://<minikube-ip>:30300`.
Default credentials: `admin` / `admin123`.
Use this for day-to-day monitoring and viewing dashboards.

## 6. Pros and Cons of this Monitoring Stack

### Pros

-   **Standardization**: Prometheus and Grafana are industry standards.
-   **Integration**: Seamless integration with Kubernetes and Python/Flask.
-   **Flexibility**: Extremely powerful query language (PromQL) and visualization options.
-   **Cost**: Open-source and free to use.

### Cons

-   **Complexity**: Requires learning PromQL and Grafana configuration.
-   **Storage**: Long-term storage of high-cardinality metrics can be resource-intensive.
-   **Pull Model**: Prometheus pulls metrics, which requires targets to be accessible (though this fits well with Kubernetes).
