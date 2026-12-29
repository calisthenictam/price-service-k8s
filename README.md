# price-service: from a Python script to a hardened Kubernetes deployment

A take-home assignment I completed in November 2026 for the **Platform Engineering** team at **Rabot Energy** (working student role). I was given a small Python web app. My job was to containerise it, run it on Kubernetes, and make it possible to update its data while it runs, without rebuilding anything.

Before this assignment, Docker and Kubernetes were mostly new to me. I learned them while building this, tested every step on my own laptop, and prepared a live demo of the running system.

**Stack:** Python · Flask · gunicorn · Docker · Kubernetes (Docker Desktop) · kubectl · Git · GitHub

---

## The assignment

Rabot Energy provided a small Flask service, `price-service`. It serves one day of made-up hourly electricity prices (24 values in ct/kWh) from `prices.json`:

| Endpoint | Returns |
|---|---|
| `GET /health` | `{"status": "ok"}` |
| `GET /prices` | 24 hourly prices |

The brief had four tasks and one optional extra, with a suggested time of about 2 hours:

1. **Containerise it.** Write a Dockerfile so the service runs with `docker build` / `docker run` and answers on `localhost:8080/health`.
2. **Run it on Kubernetes locally** (kind, minikube or Docker Desktop). Write manifests so it runs after `kubectl apply`, and show how to reach `/health`.
3. **Update prices without a rebuild.** Prices change every day, so the running service must accept a new `prices.json` without a new image.
4. **Write `SOLUTION.md`**: how to run it, the choices and why, what was new, where I got stuck, what I'd improve, and how I used AI tools.
5. *Optional:* **harden the image** for production.

I submitted my work as a pull request. If invited onsite, candidates walk the team through the solution, give a live demo and answer questions.

> The starting code (`app.py`, `prices.json`) was provided by Rabot Energy. Everything else in this repository is my work.

---

## What I built

| Task | My solution |
|---|---|
| 1. Docker | `python:3.12-slim` image, dependencies installed before the code for layer caching, **gunicorn** (2 workers) instead of Flask's dev server, runs as a **non-root** user and works on a **read-only** filesystem |
| 2. Kubernetes | **Deployment** with 2 replicas, **readiness and liveness probes** on `/health`, resource requests and a memory limit, plus a **ClusterIP Service** reached with `kubectl port-forward` |
| 3. Live prices | Prices live in a **ConfigMap** mounted as a folder. Kubernetes swaps the file in place and the app reads it on every request, so **new prices go live in about a minute with zero restarts** |
| 4. Write-up | [`SOLUTION.md`](SOLUTION.md) with run steps, decisions, problems and improvements |
| 5. Hardening | Non-root, read-only root filesystem, all Linux capabilities dropped, no privilege escalation, seccomp `RuntimeDefault`, no service account token, pinned versions, `.dockerignore` |

```mermaid
flowchart LR
    U[Browser / curl] -->|localhost:8080| PF[kubectl port-forward]
    PF --> S[Service price-service :80]
    S --> P1[Pod 1 gunicorn :8080]
    S --> P2[Pod 2 gunicorn :8080]
    CM[(ConfigMap prices)] -. mounted at /config .-> P1
    CM -. mounted at /config .-> P2
```

---

## Run it yourself

You need Docker Desktop with Kubernetes enabled (or kind/minikube) and `kubectl`.

**Docker only**

```bash
docker build -t price-service:v1 .
docker run --rm --read-only -p 8080:8080 price-service:v1
# open http://localhost:8080/health and http://localhost:8080/prices
```

**Kubernetes**

```bash
docker build -t price-service:v1 .
kubectl apply -f k8s/
kubectl get pods                                   # wait for 2 pods: 1/1 Running
kubectl port-forward svc/price-service 8080:80     # leave this running
# open http://localhost:8080/health
```

On kind or minikube, load the local image first: `kind load docker-image price-service:v1` or `minikube image load price-service:v1`.

**Update prices without a rebuild**

```bash
# edit prices.json, then:
kubectl create configmap prices --from-file=prices.json --dry-run=client -o yaml | kubectl apply -f -
# after ~1 minute /prices shows the new data; kubectl get pods still shows RESTARTS 0
```

**Clean up:** `kubectl delete -f k8s/`

---

## Key decisions

- **Dependencies before code in the Dockerfile.** Docker caches the `pip install` layer, so a code change rebuilds in seconds.
- **gunicorn instead of `app.run()`.** Flask's built-in server is for development only.
- **Readiness vs. liveness.** Readiness decides whether a pod gets traffic. Liveness restarts a pod that hangs.
- **No CPU limit, but a memory limit.** CPU limits can throttle the app even when the node has spare capacity. A memory limit protects the node.
- **ConfigMap as a folder, not `subPath`.** Files mounted with `subPath` never update. A mounted folder is updated by the kubelet automatically.
- **App reads the file per request.** Together with the mounted folder, this is why a price update needs no restart and no rebuild.
- **`imagePullPolicy: IfNotPresent`.** This makes the cluster use the locally built image instead of trying to pull it from a registry.

The full reasoning, including the trade-offs, is in [`SOLUTION.md`](SOLUTION.md).

---

## Where I got stuck, and how I got unstuck

- **gunicorn wouldn't start on a read-only filesystem.** It writes temp files for its workers. Fixed with `--worker-tmp-dir /dev/shm` (memory-backed).
- **A pod stuck in `ContainerCreating`.** `kubectl describe pod` showed the cause in the Events: a typo in the ConfigMap name. While the new pods were stuck, the old ones kept serving traffic, which showed me how rolling updates protect a service.
- **No cluster for `kubectl`.** Kubernetes was switched off in Docker Desktop. I enabled it and restarted Docker Desktop.
- **Port 8080 already in use during rehearsal.** I stopped the leftover process, with port 8081 as a fallback.

---

## Live demo

I prepared and rehearsed a live demo of the running system: the container build and hardening checks, deploying to the cluster, a live price change with zero restarts, and self-healing (deleting a pod and watching the Deployment replace it). The step-by-step run-sheet is in [`docs/DEMO.md`](docs/DEMO.md).

---

## What I'd improve with more time

- Make readiness check that `prices.json` actually loads, instead of always returning ok
- Validate a new prices file (24 hours, numeric prices) before it reaches the cluster
- Pin the base image by digest and scan it in CI (for example with Trivy)
- Add an Ingress so port-forward isn't needed
- In production, fetch prices from storage or the price API instead of updating a ConfigMap by hand

---

## Skills demonstrated

Containerisation and Docker layer caching · Kubernetes Deployments, Services, ConfigMaps and probes · resource management · container security hardening · zero-downtime configuration updates · debugging with `kubectl describe` and `kubectl logs` · Git workflow with step-by-step commits and a pull request · technical writing

## How I used AI

I used Claude as an assistant to explain concepts, and to write and review files. I rebuilt the solution by hand, ran and tested every step on my own laptop, debugged the issues above myself, and rehearsed the live demo.

---

**Talal Al Meshal** · Information Engineering student, Hamburg · [talalalmeshal.com](https://talalalmeshal.com/)
