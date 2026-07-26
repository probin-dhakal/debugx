# Docker example

Demonstrates debugx's Docker detection (`debugx/collectors/docker.py`), which checks for `/.dockerenv` and
inspects `/proc/self/cgroup` -- no privileged access required.

```bash
docker build -t debugx-example -f examples/docker_example/Dockerfile .
docker run --rm -v "$(pwd)/reports:/app/reports" debugx-example
cat reports/debug_report.json | python -m json.tool | grep -A4 '"docker"'
```

You should see `"in_container": true` in the output.
