# Architecture and capability map

MacSpark treats the Mac as a trusted control and client device and the DGX Spark
as a private compute appliance. Optional services are added around one model
runtime; they are not prerequisites for each other.

```mermaid
flowchart TB
  subgraph M[Mac]
    terminal[Terminal and SSH]
    editor[Remote editor]
    client[Model client]
    finder[Finder or VNC viewer]
  end

  subgraph P[Private network boundary]
    ssh[SSH]
    api[Authenticated gateway]
    share[SMB or VNC]
  end

  subgraph D[DGX Spark]
    runtime[vLLM or alternate runtime]
    router[LiteLLM, optional]
    files[Dedicated share, optional]
    desktop[Remote desktop, optional]
    userunits[systemd user services, optional]
  end

  terminal --> ssh --> D
  editor --> ssh
  client --> api --> router --> runtime
  finder --> share --> files
  share --> desktop
  userunits --- runtime
  userunits --- router
```

## What an operator or agent can set up

| Layer | Outcome | Main changes | Risk gate |
|---|---|---|---|
| Baseline | Known OS, driver, storage, and container state | None for inventory | Stop on unsupported architecture or unhealthy storage/GPU |
| Private network | Stable Mac-to-DGX route | Tailscale enrollment and policy, or SSH config | Verify device identity and least-privilege policy |
| SSH | Key-based administration | `authorized_keys`, optional SSH policy | Prove a fresh key-only session before changing passwords |
| Model runtime | OpenAI-compatible local endpoint | Model cache and a pinned container | Review model/image license, architecture, disk, and remote code |
| Gateway | Authenticated routing and stable client URL | LiteLLM config and protected secrets | Keep direct runtimes private; test rollback before replacement |
| Mac clients | Terminal, Zed, or another API client | Local SSH/JSONC/client settings | Do not embed tokens in committed files or shared URLs |
| File exchange | Dedicated Finder share | Samba package, user, include file, share directory | Validate candidate config; never share the entire home directory |
| Desktop | Private graphical session | VNC packages, password, user service | Restrict listener; treat VNC password as an additional control |
| Persistence | Services survive logout or reboot | systemd user units and optional linger | Validate ownership, environment, and handoff from manual processes |

## Trust boundaries

Network reachability and application authentication solve different problems.
A Tailscale grant decides which devices can reach a port. A gateway token decides
which caller can use the API after reaching it. Use both when practical.

For LiteLLM, the proxy master key is an administrative credential, not a normal
client token. Inference clients should receive separately managed virtual or
service-account keys when the required key-management backing store is enabled.

Direct runtimes and VNC implementations do not always provide the same
authentication guarantees across versions. Do not infer safety from a process
name or a default. Inspect the actual launch command, listener, and current
upstream documentation.

Docker access is an administrative boundary: Docker documents that members of
the `docker` group have root-level privileges. Do not treat containers launched
by an untrusted Docker user as isolated from the host.

## State ownership

Keep operator-owned state outside containers:

- model and Hugging Face caches under the DGX user's home;
- gateway configuration and secrets in a mode `0700` directory;
- service environment files mode `0600`;
- systemd user units under `~/.config/systemd/user`;
- a dedicated file-share directory instead of the entire home directory;
- logs with private permissions and explicit rotation.

Containers should be replaceable. Configuration, credentials, models, and user
data should survive replacement and have independent backup and removal plans.
