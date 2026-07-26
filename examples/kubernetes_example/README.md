# Kubernetes example

Demonstrates debugx's Kubernetes detection. The Downward API env vars (`NODE_NAME`, `POD_NAME`,
`POD_NAMESPACE`) are optional -- debugx also reads the namespace directly from the projected service
account volume at `/var/run/secrets/kubernetes.io/serviceaccount/namespace`, which every pod has by default.

```bash
kubectl apply -f examples/kubernetes_example/deployment.yaml
kubectl logs deployment/debugx-example
```

Note that debugx never reads the service account **token** itself (only checks whether the file exists) --
that file is a credential and is deliberately left untouched.
