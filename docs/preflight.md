# Preflight inventory

Finish this inventory before installing packages, downloading a model, or
changing remote access. Record the output privately; do not paste complete
reports into public issues.

## Mac checks

These commands are read-only.

```bash
# [Mac] OS and architecture
sw_vers
uname -m

# [Mac] client tools
ssh -V
git --version
curl --version | head -n 1

# [Mac] private-network state, when Tailscale is already installed
tailscale status
```

Expected baseline:

- a supported macOS release receiving security updates;
- ARM64 or x86-64 is acceptable for the controller;
- an SSH client and a route to the DGX;
- enough local disk for any files you intend to copy, but not necessarily models.

## DGX checks

Run these from the DGX console or an already verified SSH session. They are
read-only.

```bash
# [DGX] OS and CPU architecture
cat /etc/os-release
uname -m
uname -r

# [DGX] GPU and container baseline
nvidia-smi
docker version
docker info --format '{{json .Runtimes}}'

# [DGX] storage and memory pressure
df -h / "$HOME"
free -h

# [DGX] current containers and TCP listeners
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
ss -ltn
```

The DGX Spark is ARM64 (`aarch64`). A container may publish an ARM64 manifest
without actually supporting the GB10 software stack, so architecture is a
necessary check, not sufficient proof. Follow NVIDIA's current
[DGX Spark software guide](https://docs.nvidia.com/dgx/dgx-spark/software.html)
and [vLLM recipe](https://build.nvidia.com/spark/vllm) for the target release.

NVIDIA documents release-specific reporting limitations for unified memory.
Do not turn one `nvidia-smi` field into an automatic failure without checking
the current [DGX Spark release notes](https://docs.nvidia.com/dgx/dgx-spark/release-notes.html).

## Optional GPU-container test

This test is mutating because it may pull an image. Select a versioned CUDA image
that NVIDIA documents for the installed DGX OS; do not paste a floating `latest`
tag into production automation.

```bash
# [DGX, mutating] replace the placeholder with a reviewed image reference
docker run --rm --gpus all <reviewed-cuda-image> nvidia-smi
```

Record the exact image reference, including its digest when reproducibility
matters.

## Capacity decision

Before a model download, record:

| Item | Observation |
|---|---|
| DGX OS and kernel | |
| NVIDIA driver and CUDA | |
| Docker and NVIDIA runtime | |
| Free space on model/cache filesystem | |
| Existing model and image storage | |
| Desired model and quantization | |
| Model license or gated access | |
| Expected context length | |
| Intended bind address and port | |
| Recovery access if SSH fails | |

Allow space for model snapshots, old revisions, container layers, build output,
logs, and runtime caches. A repository's marketing size is not a reliable disk
or memory estimate.

## Stop conditions

Do not proceed when:

- the host is not the expected DGX or its SSH identity is unresolved;
- storage or filesystem health is questionable;
- Docker cannot see the NVIDIA runtime;
- an existing listener or container owns the planned port/name;
- the image or model license is unacceptable;
- the model needs unreviewed remote repository code;
- there is no console or rollback path for planned authentication changes.
