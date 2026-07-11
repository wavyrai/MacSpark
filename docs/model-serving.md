# Model serving

Start with one runtime, one model, and one private endpoint. Add routing,
persistence, and client integrations only after the local API works.

## Select a supported path

Use NVIDIA's current [vLLM for DGX Spark](https://build.nvidia.com/spark/vllm)
recipe as the compatibility source for DGX OS, CUDA, ARM64 images, and supported
models. Use the upstream [vLLM serving documentation](https://docs.vllm.ai/en/latest/serving/openai_compatible_server/)
for API and engine flags.

Before choosing a model, review:

- license and gated-access requirements;
- weight format and quantization support;
- expected disk and unified-memory demand;
- context length and multimodal overhead;
- chat template, reasoning parser, and tool-call parser compatibility;
- whether the repository requires custom Python code.

Leave remote model code disabled unless you reviewed that specific repository.
A model card claiming vLLM compatibility is not proof for the installed DGX
software stack.

## Download and cache ownership

Authenticate interactively on the DGX rather than passing tokens through chat or
command-line arguments:

```bash
# [DGX, mutating: stores a Hugging Face credential]
hf auth login

# [DGX, read-only]
hf auth whoami
hf cache ls
```

The Hugging Face CLI documents cache inspection and removal. Avoid deleting
cache internals directly; snapshots use shared blobs and links. Keep cache paths
writable by the UID/GID used inside the runtime container.

## Build the launch plan first

Record a complete plan before calling `docker run`:

| Decision | Example, not a default |
|---|---|
| Image | Versioned ARM64/GB10-compatible reference and digest |
| Model | Exact organization/name and reviewed revision |
| Container name | `macspark-vllm` |
| Bind | DGX loopback or explicit Tailscale address |
| Port | `8000`, after collision check |
| Runtime identity | Image-supported non-root user where practical |
| Cache mounts | Explicit host and container paths |
| GPU allocation | `--gpus all` for the single-Spark case |
| Shared memory | Image guidance for `--ipc=host` or `--shm-size` |
| Context and utilization | Conservative initial values based on the model |
| Authentication | Private tunnel, or an API key/gateway where supported |
| Restart policy | Add only after a successful manual launch |

Inspect a shell-escaped command or a Compose rendering before execution. Do not
remove an existing container until every field validates.

The upstream vLLM image runs as root by default but documents a supported
non-root user. NVIDIA's DGX-specific image may differ. Verify the chosen image's
user and writable paths rather than applying an arbitrary UID blindly.

## Treat model profiles as advisory cache

Automation can inspect a model's `config.json` to propose context length,
multimodal limits, reasoning support, and tool parsers. Keep that profile as
structured data tied to the exact model snapshot, and validate every field
before turning it into runtime arguments.

Repository metadata can be missing, stale, or intentionally executable. Parse
JSON without importing model code. Cap numeric values to operator-approved
ranges, expose explicit overrides, and regenerate the profile when the model
revision or runtime changes. A profile is a launch proposal, not proof that the
model fits memory or supports a parser.

## Startup verification

Container creation success does not mean the model is ready. Check state and
logs, then query the endpoint locally:

```bash
# [DGX, read-only]
docker ps -a --filter 'name=^/macspark-vllm$'
docker logs --tail 100 macspark-vllm
ss -ltnp | grep ':8000 '

# Only for a loopback runtime intentionally configured without an API key:
curl --fail --silent http://127.0.0.1:8000/v1/models
```

If the service binds to a Tailscale address instead, replace loopback only after
confirming the actual listener. If the runtime enforces an API key, use a private
client configuration or secret store rather than putting the key in a command or
URL. In either case, require a minimal inference request before declaring the
model ready. Test from the Mac last.

## Failure order

For a container that exits or never becomes ready, inspect in this order:

1. image architecture and DGX/CUDA compatibility;
2. NVIDIA runtime visibility;
3. cache ownership and model access;
4. free disk and memory pressure;
5. model configuration, parsers, and context;
6. port/name collisions;
7. kernel and container logs.

Do not respond to an out-of-memory failure by immediately maximizing GPU
utilization or reducing security controls. Change one resource parameter and
repeat the same validation.

## Alternate runtimes

MacSpark's lifecycle patterns also apply to llama.cpp,
[DwarfStar](https://github.com/antirez/ds4), and other servers, but their build,
model, authentication, and compatibility boundaries are independent. DwarfStar
and DeepSeek V4 are fast moving; current two-bit Flash weights are roughly
81 GiB before build output and disk KV cache. Review and pin the upstream source
revision, keep its endpoint private, and verify its current authentication
behavior before use.
