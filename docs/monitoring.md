# Monitoring

The Docker Compose monitoring stack consists of Prometheus, Node Exporter, and
Grafana. Prometheus scrapes itself and Node Exporter, evaluates the rules in
`monitoring/prometheus/alerts.yml`, and stores time series in the persistent
`prometheus_data` volume. Grafana is provisioned with the Prometheus datasource
and the CloudOps dashboard from the files under `monitoring/grafana/`.

## Access and security

Prometheus and Grafana are published only on the host's loopback interface:

- Prometheus: `http://127.0.0.1:9090`
- Grafana: `http://127.0.0.1:3000`

Node Exporter has no published host port; Prometheus reaches it over the
Compose network. Do not change these bindings to `0.0.0.0` or expose these
ports through a public firewall. For remote administration, use a secured
SSH tunnel or another approved private access path.

Grafana's administrator password is supplied through
`GRAFANA_ADMIN_PASSWORD` in the local, ignored `.env` file. Do not commit that
file or place credentials in monitoring configuration.

## Start or update monitoring

From the project directory, apply the Compose configuration without stopping
the other services:

```sh
docker compose up -d prometheus node-exporter grafana
```

This leaves the Flask and PostgreSQL services running and preserves all named
volumes. Grafana provisions its Prometheus datasource and dashboard on startup;
the dashboard appears in the **CloudOps** folder. Provisioned files are
read-only inside the container and should be updated in source control.

## Verify

```sh
docker compose ps prometheus node-exporter grafana
```

In Prometheus, check **Status → Targets** and confirm the `prometheus` and
`node-exporter` targets are `UP`; check **Alerts** for the configured rules.
In Grafana, open **Dashboards → CloudOps → CloudOps Hub - Infrastructure
Monitoring** and confirm the panels return data.

Prometheus evaluates the configured alert rules, but this stack does not
include Alertmanager or an external notification receiver. Rules are visible
in Prometheus; notifications require a separately configured alert-delivery
service.
