# Private networking and SSH

Choose the exposure boundary before launching services. Changing the configured
address later does not move an already running listener; each service must be
reconciled deliberately.

## Boundary choices

| Pattern | Use when | Service bind |
|---|---|---|
| SSH local forwarding | One Mac needs access and simplicity matters | `127.0.0.1` on DGX |
| Tailscale address | Several approved tailnet devices need direct access | Explicit DGX Tailscale IPv4 |
| Trusted LAN | Tailscale is unavailable and every non-SSH service has TLS or equivalent transport encryption | Explicit LAN address plus firewall |
| Public internet | Never for this guide | Not supported |

Prefer an explicit address over `0.0.0.0`. An all-interface listener also binds
future or unintended interfaces and makes a policy mistake more consequential.
A trusted-LAN firewall controls reachability; it does not encrypt HTTP prompts
or bearer tokens. Put HTTP behind TLS or carry it through SSH/Tailscale.

## Verify the first SSH connection

At the DGX console, display the host-key fingerprint:

```bash
# [DGX, read-only]
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

On the Mac, connect normally and compare the SHA256 fingerprint shown by SSH.
Do not accept it until the values match through this independent path.

```bash
# [Mac]
ssh <dgx-user>@<dgx-host>
```

`ssh-keyscan` can collect a key, but it does not authenticate that key and is not
a substitute for out-of-band comparison.

## Key authentication

Reuse a well-protected existing Ed25519 key or create a dedicated one. A
passphrase and macOS Keychain integration reduce the impact of a copied private
key.

```bash
# [Mac, mutating: creates a key]
ssh-keygen -t ed25519 -a 100 -f "$HOME/.ssh/id_ed25519_dgx"

# [Mac, mutating: appends the public key after password authentication]
ssh-copy-id -i "$HOME/.ssh/id_ed25519_dgx.pub" <dgx-user>@<dgx-host>
```

If `ssh-copy-id` is unavailable, add only the public `.pub` line to the intended
DGX user's `~/.ssh/authorized_keys`. Never copy the private key to the DGX.

Use [`examples/ssh/config`](../examples/ssh/config) as a local SSH configuration
template. Then prove a fresh, non-multiplexed key-only connection:

```bash
# [Mac, read-only connection test]
ssh -o ControlMaster=no -o PreferredAuthentications=publickey \
  -o ControlPath=none -o PasswordAuthentication=no dgx-spark true
```

Keep the original session open during any SSH policy work. Validate candidate
server configuration with `sshd -t` and inspect effective connection-specific
policy with `sshd -T -C ...`. Disable password authentication only after the
fresh key-only test succeeds and console recovery is available.

## Tailscale policy

Tailscale recommends grants for new network policy. Start from the
least-privilege [`examples/tailscale/grants.hujson`](../examples/tailscale/grants.hujson)
and replace its example group/tag with identities from your tailnet.

The example grants TCP reachability to the DGX's normal OpenSSH server. It does
not enable Tailscale SSH, which has a separate identity and user-authorization
model. Choose one SSH model deliberately rather than combining their defaults.

Validate reachability independently of the application:

```bash
# [Mac, read-only]
tailscale status
tailscale ping <dgx-host>
```

Tailscale provides connectivity; it does not start or authenticate vLLM, SMB,
VNC, or any other application. Consult the current
[access-control documentation](https://tailscale.com/docs/features/access-control)
and use policy tests to prevent unintended expansion.

## SSH forwarding

For a runtime bound to DGX loopback, open a local-only tunnel:

```bash
# [Mac, read-only] this should show no existing listener before the tunnel
lsof -nP -iTCP:8000 -sTCP:LISTEN

# [Mac] local port 8000 -> DGX loopback port 8000
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8000:127.0.0.1:8000 dgx-spark
```

The Mac client can then use `http://127.0.0.1:8000/v1`. Binding the local side to
`127.0.0.1` prevents other LAN devices from using the tunnel.

## Verification

For every service, compare all four facts:

1. intended bind address and port;
2. observed listener from `ss -ltnp`;
3. Tailscale grant or firewall path;
4. application authentication and the client's actual URL.

Do not declare networking complete based only on ping or process status. Test the
real request from the Mac.
