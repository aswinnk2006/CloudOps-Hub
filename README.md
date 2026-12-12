# CloudOps Hub

CloudOps Hub is a Flask-based deployment dashboard and DevSecOps learning
project. It combines an application and database with container workflows,
CI/CD, Ansible automation for existing Linux hosts, optional Kubernetes
manifests, and Prometheus/Grafana monitoring.

The repository does not provision AWS infrastructure. Its Ansible playbooks
configure and deploy to hosts that already exist in the inventory.

## Architecture

```text
Browser
  |
  +-- Flask application (Gunicorn, port 5000)
        +-- SQLite by default, PostgreSQL in Docker Compose/Kubernetes

Docker Compose:
  Flask + PostgreSQL + Prometheus + Node Exporter + Grafana

CI/CD:
  GitHub Actions CI -> tests
  GitHub Actions CD -> GHCR image after successful main-branch CI
  Jenkinsfile -> tests, Bandit scan, Docker image build

Operations:
  Ansible -> existing Debian/Ubuntu servers
  Kubernetes manifests -> isolated cloudops-hub namespace
```

### Technology stack

- Python 3.12, Flask, Flask-SQLAlchemy, Gunicorn, and pytest
- Docker and Docker Compose; PostgreSQL 16
- GitHub Actions, Jenkins, Ansible
- Kubernetes, Prometheus, Node Exporter, and Grafana
- Bandit and Trivy security scans

### Project structure

```text
app/                         Flask application, models, and tests
docker/                      Application Dockerfile
ansible/                     Ansible config, inventory, and playbooks
kubernetes/                  App, PostgreSQL, monitoring, and ingress manifests
monitoring/prometheus/       Prometheus config and alert rules for Compose
monitoring/grafana/          Grafana datasource, dashboard, and provisioning
.github/workflows/           CI, CD, and security workflows
security/                    Trivy configuration and ignore file
scripts/                     Deployment and health-check helpers
docs/                        Architecture, deployment, and monitoring guides
docker-compose.yml           Local application and monitoring stack
Jenkinsfile                  Jenkins build pipeline
```

## Application features

- Dashboard listing recent deployments and the total deployment count.
- Form to record a deployment for Development, Testing, or Production.
- JSON endpoints: `/api/deployments` and `/api/stats`.
- `/health` liveness endpoint and `/ready` database readiness endpoint.
- SQLite is the application default. Compose and Kubernetes configure
  PostgreSQL.

The deployment dashboard records deployment entries; it does not itself run
software deployments.

## Requirements and local setup

Install Python 3.12 or later, Git, and Docker Desktop with the Compose plugin.
For Ansible use WSL/Linux; Ansible does not support a native Windows control
node.

Install application dependencies and run the test suite from the repository
root:

```powershell
python -m pip install -r app/requirements.txt
python -m pytest app/tests -v
```

To run the application directly with its default SQLite database:

```powershell
python -m flask --app app.app init-db
python -m flask --app app.app run --host 127.0.0.1 --port 5000
```

Visit `http://127.0.0.1:5000/`. The direct Flask development server is for local
development; the container uses Gunicorn.

## Docker Compose and PostgreSQL

Compose requires two local environment variables in the ignored `.env` file:

- `POSTGRES_PASSWORD`: PostgreSQL password. Use a strong URL-safe value because
  the app's database URL includes it.
- `GRAFANA_ADMIN_PASSWORD`: Grafana administrator password.

Use distinct values, keep `.env` out of Git, and never use development
credentials in a shared or production environment. For a new Compose database,
generate a URL-safe password (for example, `openssl rand -hex 32`) and add it
to `.env` as `POSTGRES_PASSWORD`. Add a separate strong value as
`GRAFANA_ADMIN_PASSWORD`. Then run:

```powershell
docker compose config --quiet
docker compose up --build -d
docker compose ps
curl.exe --fail http://127.0.0.1:5000/health
curl.exe --fail http://127.0.0.1:5000/ready
```

The Compose stack defines the Flask app, PostgreSQL, Prometheus, Node Exporter,
and Grafana. The web app, Prometheus, and Grafana are bound to the local
machine; PostgreSQL and Node Exporter are reachable only within the Compose
network. Prometheus scrapes itself and Node Exporter and loads its alert rules.
Grafana provisions its Prometheus datasource and dashboard. The Flask app does
not expose a Prometheus metrics endpoint.

PostgreSQL reads `POSTGRES_PASSWORD` only when initializing an empty data
volume. Changing the `.env` value does not rotate a password in an existing
database volume; coordinate an explicit database password rotation with the
app configuration before changing it.

## CI/CD and Jenkins

- `.github/workflows/ci.yml` runs the application tests on pushes and pull
  requests targeting `main`.
- `.github/workflows/cd.yml` builds and publishes `latest` and commit-SHA
  images to GHCR after a successful main-branch CI workflow run. The workflow
  requires the repository's GitHub Actions package permissions to allow GHCR
  writes.
- `.github/workflows/security.yml` runs Bandit and Trivy. Findings from both
  scans fail their respective jobs.
- `Jenkinsfile` checks out the project, installs dependencies, runs tests and
  Bandit, and builds the application image. It does not publish or deploy it.

These workflows describe automation; a successful run should be confirmed in
the corresponding GitHub Actions or Jenkins interface.

## Security scanning

Run the scanners locally if they are installed:

```powershell
bandit -r app -x app/tests -f txt
trivy fs --skip-files .env --exit-code 1 .
```

Bandit scans application code, excluding pytest tests whose `assert` statements
are expected. The GitHub security workflow is configured to fail on scan
findings; it does not establish that the project or its dependencies are
vulnerability free. Review each reported finding and dependency/image update
before release.
The local Trivy misconfiguration scan reports medium image-registry trust
findings for the Kubernetes monitoring images and low UID/GID policy findings
for several workloads. These remain visible for review; do not suppress them
without an explicit risk decision.
The Trivy files under `security/` are repository configuration; the workflow
currently invokes the Trivy action directly with its own scan settings.

Compose credentials are supplied through `.env`. Kubernetes' checked-in
`kubernetes/secret.yaml` contains development placeholders only. Replace them
through an approved secret-management process before using Kubernetes outside
a local development cluster. Never commit actual credentials, keys, or tokens.

## AWS EC2 deployment

The project does not create EC2 instances, networks, or other AWS resources and
contains no Terraform configuration. To deploy to AWS, use an existing
Debian/Ubuntu EC2 instance that you are authorized to manage. These playbooks
do not support Amazon Linux. Configure its SSH access and firewall/security
group rules according to your environment; do not expose SSH or the app port
unnecessarily.

The Ansible deployment runs the container on the configured host port (5000 by
default) and persists the app's SQLite database on the existing instance. It
does not configure TLS, a reverse proxy, AWS IAM, or EC2 networking. Those
remain operator-managed.

## Ansible automation

The playbooks support Debian and Ubuntu hosts:

1. `setup-server.yml` installs APT and Python prerequisites.
2. `install-docker.yml` configures Docker's official APT repository and installs
   Docker Engine and Compose v2.
3. `deploy-app.yml` pulls the GHCR image, initializes the SQLite database,
   starts/replaces the app container when its image or settings change, and
   checks `/health`.

Add an existing host to `ansible/inventory/hosts.ini`, for example:

```ini
[cloudops]
my-server ansible_host=203.0.113.10 ansible_user=ubuntu
```

The example address is documentation-only; replace it with an authorized host.
Provide SSH access securely. The deployment uses privilege escalation and
pulls the default image `ghcr.io/aswinnk2006/cloudops-hub:latest`; override it
with `-e cloudops_image=...` when required. Because the playbook uses `become`,
ensure the elevated Docker user can authenticate to GHCR if the package is
private. No credentials are stored in the playbook.

From WSL/Linux, change to `ansible/`, select the existing config, and run syntax
checks before any deployment:

```bash
cd ansible
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
ansible-inventory --list
ansible-config dump --only-changed
ansible-playbook --syntax-check playbooks/setup-server.yml
ansible-playbook --syntax-check playbooks/install-docker.yml
ansible-playbook --syntax-check playbooks/deploy-app.yml
```

Syntax checks do not connect to hosts. To deploy, run the three playbooks in
order only after reviewing the inventory and confirming the target:

```bash
ansible-playbook playbooks/setup-server.yml
ansible-playbook playbooks/install-docker.yml
ansible-playbook playbooks/deploy-app.yml
```

## Kubernetes

The manifests describe an isolated `cloudops-hub` namespace with:

- A three-replica Flask Deployment and ClusterIP Service.
- PostgreSQL StatefulSet with a 2 GiB persistent volume claim.
- Prometheus and Grafana Deployments and internal Services.
- A CPU-based HPA targeting 70% of requested CPU, with 3–5 replicas.
- An Ingress resource for host `cloudops-hub.local`, class `nginx`.

Build the `cloudops-hub:dev` image locally, select the intended Docker Desktop
context, and apply the manifests from the repository root:

```powershell
kubectl config use-context docker-desktop
docker build -t cloudops-hub:dev -f docker/Dockerfile .
kubectl apply -f kubernetes/namespace.yaml
kubectl apply -f kubernetes/configmap.yaml -f kubernetes/secret.yaml
kubectl apply -f kubernetes/postgres.yaml -f kubernetes/service.yaml
kubectl apply -f kubernetes/deployment.yaml -f kubernetes/hpa.yaml -f kubernetes/ingress.yaml
kubectl apply -f kubernetes/monitoring/prometheus-deployment.yaml -f kubernetes/monitoring/grafana-deployment.yaml
```

The namespace, image, Secrets, and storage settings are intended for local
development. A compatible StorageClass is needed for the PostgreSQL claim.
Prometheus and Grafana use `emptyDir` storage, so their data is not retained
when their Pods are recreated. The Kubernetes Prometheus configuration scrapes
Prometheus itself; it does not currently scrape the app or Node Exporter.

The Ingress manifest exists, but routing requires an installed controller for
class `nginx`; no controller is installed by these manifests. Port-forwarding
is the local access option:

```powershell
kubectl port-forward -n cloudops-hub service/cloudops-hub 5000:80
kubectl port-forward -n cloudops-hub service/prometheus 9090:9090
kubectl port-forward -n cloudops-hub service/grafana 3000:3000
```

Run each port-forward in a separate terminal. Visit the app at
`http://127.0.0.1:5000/`, Prometheus at `http://127.0.0.1:9090/`, and Grafana at
`http://127.0.0.1:3000/`.

## Testing and verification

```powershell
# Application tests
python -m pytest app/tests -v

# Compose syntax/configuration (requires both variables in .env)
docker compose config --quiet

# Kubernetes resource and runtime status
kubectl get pods,deployments,statefulsets,services,pvc,hpa,ingress -n cloudops-hub
kubectl rollout status deployment/cloudops-hub -n cloudops-hub
kubectl rollout status statefulset/postgres -n cloudops-hub
kubectl rollout status deployment/prometheus -n cloudops-hub
kubectl rollout status deployment/grafana -n cloudops-hub
kubectl top nodes
kubectl top pods -n cloudops-hub
kubectl get hpa -n cloudops-hub
kubectl get ingressclass
```

The app's `/health` endpoint checks process health; `/ready` also checks its
database connection. A usable HPA needs Metrics Server and the Kubernetes
resource metrics API. Ingress routing needs an Ingress controller.

## Troubleshooting

- **Compose reports a missing variable:** Set both `POSTGRES_PASSWORD` and
  `GRAFANA_ADMIN_PASSWORD` in the ignored `.env` file. Use the same PostgreSQL
  password in the app's URL and database service (Compose supplies it to both).
- **App readiness fails:** Check `docker compose ps` or `kubectl describe pod`
  and confirm PostgreSQL is ready and the configured database URL and Secret
  keys match.
- **Kubernetes image pull or startup failure:** Confirm `cloudops-hub:dev` is
  built and available to the selected cluster, then inspect
  `kubectl describe pod -n cloudops-hub <pod>`.
- **HPA shows unknown CPU:** Check `kubectl get apiservices
  v1beta1.metrics.k8s.io`, `kubectl top nodes`, and Metrics Server logs. Do not
  change Metrics Server flags without confirming a current error.
- **Ingress has no address or route:** Check `kubectl get ingressclass` and
  install/configure an appropriate `nginx` controller only if ingress access
  is needed. Otherwise use local port-forwarding.
- **Monitoring data is missing:** In Compose, check Prometheus targets and
  Grafana's provisioned datasource. The Kubernetes Prometheus config currently
  scrapes only Prometheus itself.

## Screenshots

No screenshots are included yet. Add genuine captures after verifying the
relevant screen; do not use generated or illustrative images as evidence.

- Application dashboard: `[Screenshot placeholder]`
- Grafana dashboard: `[Screenshot placeholder]`
- Kubernetes workloads: `[Screenshot placeholder]`
