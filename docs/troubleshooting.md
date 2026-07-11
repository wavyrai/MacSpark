# Troubleshooting

Diagnose from the Mac toward the failing DGX service. Gather the smallest
read-only evidence that separates one layer from the next.

## Record the symptom

Capture privately:

- exact client action and sanitized error;
- expected endpoint and model route;
- last-known-good time;
- recent configuration, update, reboot, or credential changes;
- whether SSH and other DGX services still work.

Do not collect full environment dumps or paste tokens, authenticated URLs,
tailnet names, hostnames, usernames, or model credentials.

## Layered checks

| Layer | Read-only checks | Interpretation |
|---|---|---|
| Mac route | `tailscale status`, `tailscale ping <host>` | Separates private-network reachability from the app |
| SSH | `ssh -vv -o ControlMaster=no -o ControlPath=none dgx-spark true` | Shows host identity and auth negotiation |
| DGX capacity | `df -h`, `free -h`, `nvidia-smi` | Finds storage, memory, or GPU pressure |
| Docker | `docker ps -a`, scoped `docker inspect --format`, scoped logs | Finds image, exit, mount, and runtime problems |
| Listener | `ss -ltnp` | Confirms the bind; process details may require the owning user or root |
| Local API | `curl` from DGX loopback | Separates service health from network policy |
| Remote API | Same request through the Mac path | Confirms route, policy, and client URL |
| Persistence | `systemctl --user status`, `journalctl --user -u <unit>` | Finds unit, environment, and restart failures |

Use `ssh -vv` output carefully; sanitize user and host information before
sharing it. A full `docker inspect` can expose environment credentials; request
only the exact state fields needed for the diagnosis.

## Common branches

### Local API works; Mac request fails

Inspect the service bind address, SSH forward, Tailscale grant, host firewall,
and Mac client URL. Do not broaden the listener or disable the firewall as a
diagnostic shortcut.

### Process exists; no listener

Confirm the complete command line and logs. A stale PID file or container name is
not proof that the expected service owns the port.

### Container exits during model load

Check image architecture, CUDA/DGX compatibility, NVIDIA runtime access, cache
ownership, gated-model authentication, disk space, context length, and memory
pressure. Preserve the exit code and last scoped logs before replacing anything.

### HTTP 401 or 403

Check which endpoint the client reached, which token scope it used, whether a
gateway route was explicit, and whether rotation left a stale client. Do not
remove authentication to prove the network works.

### SSH host key changed

Stop. Verify the new fingerprint from the DGX console and understand why it
changed. Do not use `StrictHostKeyChecking=no` or delete unrelated
`known_hosts` entries.

### Failure after reboot or logout

Inspect unit enablement, user linger, absolute paths, environment files,
filesystem mounts, Docker availability, and `MainPID`. Compare the unit's
runtime identity with the ownership of caches and secrets.

### SMB failure

Run `testparm -s`, inspect `smbd` status and TCP 445, confirm the dedicated
share path and Samba user, and compare the configured interfaces with the current
private address. Do not replace the whole Samba configuration or change share
permissions to `777`.

### VNC failure

Confirm the server/version, display-to-port mapping, actual process identity,
listener, password file ownership, and session log. Test DGX loopback before the
SSH tunnel and viewer.

## Before a fix

State:

1. the failing layer and evidence;
2. the leading hypothesis and confidence;
3. one discriminating test;
4. the smallest proposed change;
5. affected workload and downtime;
6. rollback;
7. the original request that will prove recovery.

Never delete containers, model caches, configuration, PID files, or user data as
an exploratory fix.
