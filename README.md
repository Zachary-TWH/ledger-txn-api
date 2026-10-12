# Double-entry-ledger

A REST API for a double-entry bookkeeping ledger, built with FastAPI and PostgreSQL. Designed to mirror the kind of financial transaction system you'd find at a crypto exchange or fintech backend. Built this to learn backend engineering properly.

## What it does

- Create accounts and move money between them (deposit, withdraw, transfer)
- Every transaction creates two ledger entries (debit and credit) that must balance, the core double-entry principle
- Idempotency on all write operations, safe to retry without double-processing
- JWT access tokens plus long-lived refresh tokens, with server-side revocation on logout
- Row-level locking on balance updates to prevent race conditions under concurrent load
- Currency mismatch protection, transfers between accounts in different currencies are rejected
- Rate limiting on every endpoint to guard against abuse
- Balance integrity check, recomputes balance from ledger entries and flags any discrepancy, both on demand (endpoint) and automatically via a scheduled Celery Beat job (every minute)
- Redis caching on account lookups to reduce database load, with cache invalidation on writes so balances never go stale after a deposit, withdrawal, or transfer
- Background jobs (reconciliation and exchange rate fetching) run on a message queue instead of inside the API process, so they don't compete with API requests for resources and can be scaled independently
- Reconciliation and exchange rate fetching run on a schedule automatically via Celery Beat, with retry logic on the exchange rate fetch in case the external API call fails


## Stack

- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic (migrations)
- python-jose (JWT) and passlib/bcrypt (password hashing)
- slowapi (rate limiting)
- Redis (caching)
- RabbitMQ (message queue)
- Celery (background workers)
- Celery Beat (job scheduling)
- Kubernetes (Minikube)
- Terraform (`hashicorp/kubernetes` provider)
- Prometheus + Grafana
- Docker (container images, built and pushed via GitHub Actions to GHCR)
- pytest

## Infrastructure

- Kubernetes (Minikube), provisioned via Terraform using the `hashicorp/kubernetes` provider — all 6 services (`postgres`, `redis`, `rabbitmq`, `api`, `worker`, `beat`) run as Deployments, replacing Docker Compose
- Load balancing at two layers: Kubernetes Service load-balances across `api` replicas internally, Ingress (NGINX) handles external entry point
- Horizontal Pod Autoscaler on `api`, scales replicas based on CPU utilization
- Prometheus + Grafana (via Helm `kube-prometheus-stack`) for observability — FastAPI instrumented with `prometheus-fastapi-instrumentator`, exposing per-endpoint request rate, error rate, and latency percentiles (p50/p99), scraped via a Terraform-managed ServiceMonitor
- GitHub Actions CI/CD, builds and pushes to GHCR on every push, dual-tagged `:latest` and `:<git-sha>`

## Running locally

Requires Minikube and Terraform installed.

```bash
minikube start
cd terraform
terraform init
terraform apply
```

This provisions all services (`postgres`, `redis`, `rabbitmq`, `api`, `worker`, `beat`) as Kubernetes Deployments, plus an Ingress for external access.

Enable the Ingress controller (one-time):
```bash
minikube addons enable ingress
```

Expose the Ingress locally:
```bash
minikube tunnel
```

API available at `http://127.0.0.1/docs`.

Database migrations run automatically on API pod startup via Alembic

## Usage 

Register and login to get a token pair:
```bash
curl -X POST http://127.0.0.1/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "secret123"}'

curl -X POST http://127.0.0.1/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=alice&password=secret123"
```
Login returns an `access_token` (30 min expiry) and a `refresh_token` (7 day expiry, stored server side so it can be revoked).

Include the access token in subsequent requests:
```bash
curl -X POST http://127.0.0.1/accounts \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"owner_name": "Alice", "currency": "USD"}'
```

When the access token expires, use the refresh token to get a new one without logging in again:
```bash
curl -X POST http://127.0.0.1/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<refresh_token>"}'
```

## Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /register | Create a user |
| POST | /login | Get access and refresh token pair |
| POST | /refresh | Exchange a valid refresh token for a new access token |
| POST | /logout | Revoke a refresh token |
| POST | /accounts | Create an account |
| POST | /deposit | Deposit funds |
| POST | /withdraw | Withdraw funds |
| POST | /transfer | Transfer between accounts |
| GET | /accounts/{id} | Get account balance |
| GET | /accounts/{id}/transactions | Transaction history (paginated) |
| GET | /accounts/{id}/integrity | Verify balance against ledger entries |

## Running tests

```bash
pytest test_main.py -v
```

Tests run against a separate `ledger_test` database and wipe themselves clean after each test.

## Known limitations

- `SECRET_KEY` is hardcoded in `main.py` for local dev, needs to move to an environment variable before this touches anything real.
- `/dev-setup` is a convenience endpoint for quickly creating an EXTERNAL and test account locally. Not meant to exist in a production build.  