# Mac integration

Add Mac integrations only after SSH and the target service work independently.
Every client should use the narrowest network path and its own appropriate
credential scope.

## Terminal and API clients

For a loopback-only model runtime, create the SSH tunnel from
[Networking and SSH](networking-and-ssh.md), then test from the Mac:

```bash
# [Mac, read-only request through an existing tunnel]
curl --fail --silent http://127.0.0.1:8000/v1/models
```

Point an OpenAI-compatible client at `http://127.0.0.1:8000/v1`, or at the
authenticated gateway URL when it needs a stable route. Protocol compatibility
is not automatic: an OpenAI-compatible endpoint is not necessarily an
Anthropic-compatible endpoint, and model support for tools or reasoning varies.

Store API keys in the client's keychain or secret facility. Environment
variables are preferable to committed settings, but they are still visible to
processes with sufficient local privilege.

## Zed remote development

Zed connects over SSH and can forward selected ports to Mac loopback. Review
[`examples/zed/settings.jsonc`](../examples/zed/settings.jsonc), then merge the
object into `~/.zed/settings.json`; do not replace unrelated settings.

Zed's [remote development documentation](https://zed.dev/docs/remote-development)
is authoritative for the current JSONC schema. Keep `local_host` at
`127.0.0.1`. Use `remote_host` to select a DGX loopback service explicitly.

## Finder file exchange

Use a dedicated directory such as `~/MacSparkShare`, mode `0700`, rather than
sharing the home directory or a model cache. A conservative Samba share should:

- bind only to loopback and the selected private address;
- use TCP 445 and SMB3 only;
- require encryption and signing;
- disable guest mapping and symlink traversal;
- authenticate one intended local user;
- use private file and directory creation masks;
- add a managed include instead of replacing the existing `smb.conf`.

The template in [`examples/samba/macspark.conf`](../examples/samba/macspark.conf)
uses an example username and path. Its `[global]` directives apply to every
share served by that Samba daemon. An include preserves the existing file's
text, but does not isolate those global semantics. On a host with existing
shares, review compatibility or use a separately configured Samba instance.
Adapt the template in a temporary file, then validate the complete candidate
with `testparm -s` before installing or restarting Samba. Preserve the current
configuration and define the exact rollback first.

Connect from Finder with **Go > Connect to Server** and a URL such as
`smb://<private-dgx-address>/MacSparkShare`. The Samba password is independent
of the network boundary and should be unique.

## Remote desktop

Treat VNC as an optional service, not a prerequisite for model serving. Prefer a
server configuration that binds to DGX loopback, requires a password, and is
reached through SSH:

```bash
# [Mac, read-only] this should show no existing listener before the tunnel
lsof -nP -iTCP:5901 -sTCP:LISTEN

# [Mac] example VNC tunnel; display :1 conventionally uses TCP 5901
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:5901:127.0.0.1:5901 dgx-spark
```

Before persistence, confirm the actual TigerVNC version, session startup file,
desktop environment, listener, and authentication files. VNC process discovery
must validate the process identity behind a PID file; a live numeric PID alone
can belong to an unrelated process after reuse.

## Bonjour discovery

Bonjour/mDNS is useful only when a service is intentionally reachable on the
local LAN. Do not advertise loopback-only or Tailscale-only services through
Avahi; discovery would imply a path that other LAN clients cannot or should not
use. Prefer Tailscale MagicDNS for tailnet services and create Avahi records only
after an explicit LAN exposure decision.

## Shortcuts and agent clients

Apple Shortcuts can call an authenticated inference endpoint, but the Shortcut
contains whatever URL or token you configure. Use an inference-only token, avoid
query-string credentials when the client supports an Authorization header, and
do not publish a personalized or signed export.

For coding agents, start with read-only repository tasks and a constrained model
route. A gateway can normalize some API differences, but it cannot create tool
calling, structured output, or protocol semantics the underlying model/runtime
does not implement.
