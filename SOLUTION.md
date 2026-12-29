# Solution

I added a Dockerfile, three Kubernetes manifests in `k8s/`, and gunicorn to `requirements.txt`. I didn't touch `app.py` or `prices.json`.

I worked on Windows 11 with Docker Desktop and its built-in Kubernetes.

## How to run it

### Docker

```bash
docker build -t price-service:v1 .
docker run --rm -p 8080:8080 price-service:v1
```

Then open http://localhost:8080/health and http://localhost:8080/prices.

### Kubernetes

1. Turn on Kubernetes in Docker Desktop (Settings > Kubernetes > Enable Kubernetes > Apply & restart).
2. Build the image:
   ```bash
   docker build -t price-service:v1 .
   ```
3. Deploy:
   ```bash
   kubectl apply -f k8s/
   kubectl get pods
   ```
4. Forward a local port to the service and keep it running:
   ```bash
   kubectl port-forward svc/price-service 8080:80
   ```
5. Open http://localhost:8080/health.

On kind or minikube the cluster can't see local images, so load it first with `kind load docker-image price-service:v1` or `minikube image load price-service:v1`.

### Updating prices without a rebuild

Replace the ConfigMap with the new file:

```bash
kubectl create configmap prices --from-file=prices.json --dry-run=client -o yaml | kubectl apply -f -
```

After about a minute `/prices` returns the new data. I tested this by changing the date and one price: the new values showed up after roughly 50 seconds and the pods didn't restart. If the change has to be live right away, `kubectl rollout restart deployment/price-service` does that.

## Choices and why

### Dockerfile

I started from `python:3.12-slim`. It's small and official, and I avoided Alpine because some Python packages have trouble with it.

`requirements.txt` is copied and installed before the code. That way Docker caches the install step, and a code change rebuilds in a few seconds.

Flask's built-in server is meant for development, so the container runs the app with gunicorn and 2 workers. `PORT` still works the same way as before.

The container runs as a normal user instead of root.

### Kubernetes

The Deployment runs 2 replicas, so if one pod dies the other keeps answering. I added a readiness probe so a pod only gets traffic when it's ready, and a liveness probe so Kubernetes restarts it if it hangs. Both use `/health`.

Each pod asks for a small amount of CPU and memory and has a 128 MiB memory limit. I left out a CPU limit because it can throttle the app even when the node has spare CPU.

The Service is a plain ClusterIP and I reach it with `kubectl port-forward`. It's the simplest option and works the same on any local cluster.

`imagePullPolicy: IfNotPresent` makes Kubernetes use the image I built locally. Without it, it tries to pull from a registry and fails.

### Prices in a ConfigMap

The prices are data, not code, so I didn't want them baked into the image. A ConfigMap is the standard place for config like this, and it's small enough (about 1 KB, the limit is 1 MiB).

The ConfigMap is mounted as a folder at `/config`, and `PRICES_FILE` points the app to `/config/prices.json`. Two things make updates work without a restart:

- `app.py` reads the file on every request, not once at startup.
- Kubernetes updates files in a mounted ConfigMap folder automatically. It does not do this for files mounted with `subPath`, so I mounted the whole folder.

The trade-off is a delay of up to about a minute, and during that time the two pods can briefly show different days. For a file that changes once a day, that's fine.

I also thought about a persistent volume, but copying one small file into a volume is more work for no real benefit.

### Hardening

- The container runs as a non-root user with a read-only root filesystem.
- All Linux capabilities are dropped, privilege escalation is off, and the default seccomp profile is on.
- The pod doesn't get a service account token, because the app never talks to the Kubernetes API.
- `.dockerignore` keeps `.git` and any local secrets out of the image.
- Python, Flask and gunicorn versions are pinned.

## What was new to me

Docker and Kubernetes were both mostly new to me. I learned them from the official docs, by asking questions, and by running everything on my laptop until it worked. The two things I learned the most from were why the order of Dockerfile steps matters for caching, and how a ConfigMap can update a running app without a restart.

## Where I got stuck

Git wasn't installed on my laptop. Instead of installing it I ran git and the GitHub CLI from a small Docker container.

Kubernetes was turned off in Docker Desktop, so `kubectl` had no cluster to talk to. I enabled it in the settings and restarted Docker Desktop.

I wasn't sure the cluster would find my local image. With Docker Desktop's cluster it did, as long as `imagePullPolicy` wasn't `Always`.

gunicorn wouldn't start with a read-only filesystem because it writes temporary files for its workers. Pointing them to memory with `--worker-tmp-dir /dev/shm` fixed it.

## What I'd improve with more time

- `/health` always says ok, even if the prices file is missing or broken. I'd make readiness check that the file loads.
- Validate a new `prices.json` (24 hours, all prices numbers) before it goes into the cluster.
- Pin the base image by digest and scan it in CI, for example with Trivy.
- Add an Ingress so port-forward isn't needed.
- In production I'd fetch the prices from storage or the price API instead of updating a ConfigMap by hand.

## Tools I used

I used Claude as an AI assistant. It helped me write and check the files, and I tested everything on my laptop.
