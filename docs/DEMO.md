# Live demo run-sheet

This is the script I prepared to demo the solution live, from a fresh start to clean-up. Terminal A runs everything. Terminal B only holds the port-forward tunnel.

Names used: image `price-service:v1`, Deployment and Service `price-service`, ConfigMap `prices`.

## Before the demo

1. Docker Desktop is running and shows **Kubernetes Active**.
2. Check the cluster: `kubectl get nodes` shows one node, `Ready`.
3. Check that nothing is deployed yet: `kubectl get pods`.

## 1. Docker: the container works and is hardened

```bash
docker build -t price-service:v1 .
docker run --rm --read-only -p 8080:8080 price-service:v1
```

Open `localhost:8080/health` (`{"status":"ok"}`) and `localhost:8080/prices` (24 prices). The terminal shows gunicorn starting 2 workers and logging each request. Stop it with Ctrl+C, then:

```bash
docker run --rm price-service:v1 whoami     # prints: appuser
```

> "It runs with gunicorn as a non-root user, on a read-only filesystem."

## 2. Kubernetes: deploy and reach it

```bash
kubectl apply -f k8s/
kubectl get pods          # repeat until both pods are 1/1 Running
kubectl get services
```

> "1/1 means the readiness probe on /health passed."

In **Terminal B**, start the tunnel and leave it running:

```bash
kubectl port-forward svc/price-service 8080:80
```

Open `localhost:8080/health`.

> "The Service is only reachable inside the cluster, so I tunnel to it."

## 3. Live prices: no rebuild, no restart

Change the first price in `prices.json` to `99.9`, save, then:

```bash
kubectl create configmap prices --from-file=prices.json --dry-run=client -o yaml | kubectl apply -f -
```

Refresh `localhost:8080/prices` until `99.9` appears (about a minute), then:

```bash
kubectl get pods          # same pods, RESTARTS 0
```

> "New price, same pods, no restart and no rebuild. The app reads the file on every request, and Kubernetes swaps the file in the mounted ConfigMap folder. With subPath it would never update."

Put the prices back:

```bash
kubectl apply -f k8s/configmap.yaml
git restore prices.json
```

## 4. Self-healing (done last, so the tunnel can't break mid-demo)

```bash
kubectl get pods
kubectl delete pod <one-pod-name>
kubectl get pods          # a replacement appears within seconds
```

> "The Deployment keeps 2 running."

## 5. Clean up

Stop the port-forward with Ctrl+C in Terminal B, then:

```bash
kubectl delete -f k8s/
```

## If something goes wrong live

| Problem | Fix |
|---|---|
| Pod not Running | `kubectl describe pod <name>` and read the Events at the bottom |
| Pod keeps restarting | `kubectl logs <name>` |
| `ErrImagePull` | The image isn't built yet: run `docker build` first |
| Port 8080 busy | `kubectl port-forward svc/price-service 8081:80` and open `localhost:8081` |
| kubectl or docker fails | Check that Docker Desktop is running with Kubernetes Active |
