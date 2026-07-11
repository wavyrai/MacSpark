# Authenticated model gateway

A gateway gives Mac clients one stable, authenticated endpoint while keeping
direct model runtimes on DGX loopback. It can also route explicit model prefixes
to local or external providers.

```mermaid
flowchart LR
  client[Mac client] -->|Bearer token| proxy[LiteLLM gateway]
  proxy -->|local/*| local[vLLM on 127.0.0.1]
  proxy -->|provider/*| cloud[Optional cloud provider]
```

The gateway should not silently decide that a private prompt may go to a cloud
provider. Use explicit route names and make the client select one.

## Configuration boundary

Start from [`examples/litellm/config.yaml`](../examples/litellm/config.yaml).
It contains no credentials. Provider credentials and the gateway master key are
read from environment variables.

`LOCAL_RUNTIME_API_KEY` is the backend credential. The creation snippet writes
a non-secret placeholder that works only when the loopback runtime intentionally
has no API authentication. Replace it through a private editor when the runtime
enforces its own key. Do not confuse that backend value with the gateway master
key or a client virtual key.

Create private state before adding secrets:

```bash
# [DGX, mutating: creates gateway.env only when it does not exist]
gateway_dir="$HOME/.config/macspark/gateway"
env_file="$gateway_dir/gateway.env"
install -d -m 0700 "$gateway_dir"
(
  set -eu
  umask 077
  tmp=$(mktemp "$gateway_dir/.gateway.env.XXXXXX")
  trap 'rm -f "$tmp"' EXIT HUP INT TERM
  secret=$(openssl rand -hex 32)
  [ "${#secret}" -eq 64 ]
  {
    printf 'LITELLM_MASTER_KEY=sk-%s\n' "$secret"
    printf 'LOCAL_RUNTIME_API_KEY=local-loopback-no-auth\n'
  } > "$tmp"
  chmod 0600 "$tmp"
  ln "$tmp" "$env_file"
  rm -f "$tmp"
  trap - EXIT HUP INT TERM
)
```

The hard-link step is an atomic no-clobber install on the same filesystem: it
fails rather than following a symlink or replacing an existing environment file.
Before using the snippet, verify that `gateway_dir` is the expected private
directory and not a symlink. Add external provider credentials to an existing
file with an editor that preserves its mode; do not rerun this creation snippet.
Root and Docker administrators can inspect container environment variables, so
file permissions do not protect secrets from those principals. Run
secret-generation commands with shell tracing disabled.

`LITELLM_MASTER_KEY` is the proxy's bootstrap and administrative credential.
Do not distribute it to inference clients. Use LiteLLM's current supported
[virtual-key](https://docs.litellm.ai/docs/proxy/virtual_keys) or service-account
mechanism for client access, with its required PostgreSQL backing store and
explicit model permissions. When that machinery is not configured, document
that the proxy has only an administrative bearer boundary rather than claiming
inference-scoped client authentication.

Do not commit `gateway.env`. Avoid putting bearer tokens in URLs, process
arguments, screenshots, shell history, or issue logs.

For a client-facing gateway, provision the PostgreSQL `DATABASE_URL` required
by LiteLLM key management, generate a client key limited to the intended model
routes, and store that client key in the Mac's secret facility. Keep the master
key only with administrators. If that extra state is not acceptable, skip the
client-facing gateway and use the loopback runtime through an SSH tunnel rather
than using the master key as a general client token.

## Network layout

The simplest container layout on Linux uses host networking so a containerized
gateway can reach a runtime on DGX loopback. This reduces network isolation, so
pin and review the gateway image and expose only the intended listen address.

Before launch, decide:

- a versioned, digest-pinned LiteLLM image compatible with ARM64;
- the gateway bind address and port;
- the runtime's actual bind address, port, and served model name;
- explicit route names;
- secret and configuration file mounts;
- health endpoint and startup timeout;
- replacement and rollback commands.

The current LiteLLM documentation is the source of truth for its
[proxy configuration](https://docs.litellm.ai/). Do not copy a floating
`main-latest` tag from a quick-start into a persistent service.

## Transactional replacement

Do not delete a healthy gateway before proving its replacement:

1. Validate the new configuration and permissions.
2. Record the current container image, command, mounts, environment-file path,
   restart policy, and health.
3. Create the candidate under a temporary name or stop and rename the current
   container as a rollback candidate.
4. Start the new container with the final name.
5. Wait for process stability and make an authenticated request.
6. Remove the old container only after the request succeeds.
7. On any failure, remove the candidate, restore the prior config/environment
   files, restore the old container name, and start it.

Container liveness and `/models` are not enough: LiteLLM can list configured
models without reaching the backend. The postcondition is a minimal inference
request through the exact intended route using a scoped client key. Also prove
that a missing and an invalid key are rejected.

## Administrative key rotation

Rotation is a coordinated change:

1. Generate and stage a new master key in a private file.
2. Replace or restart the gateway transactionally.
3. Prove the new key works.
4. Update only administrative consumers; client virtual keys are separate.
5. Verify the old key fails.
6. Remove temporary copies and redact terminal output.

If a key appears in an authenticated URL, shared log, screenshot, or shell
history, treat it as disclosed.

Rotate an exposed client key independently and preserve its least-privilege
scope. Do not solve client-key disclosure by handing out the master key.
