---
name: diagnose-macspark
description: Diagnose Mac-to-NVIDIA DGX Spark connectivity, runtime, and service failures using read-only evidence first. Use for SSH or Tailscale problems, unavailable GPU or Docker runtimes, model startup failures, API or authentication errors, port and bind issues, and LiteLLM, alternate runtime, SMB, VNC, or systemd troubleshooting.
---

# Diagnose MacSpark

Diagnose from the client toward the failing service. Do not assume the private
`spark` CLI is installed, and do not change state merely to gather evidence.

## Workflow

1. Record the exact symptom, affected client and endpoint, expected behavior,
   last-known-good time, recent changes, and whether other services still work.
   Redact hostnames, tailnet names, usernames, tokens, and model credentials.

2. Read the relevant guide and security notes. Build a short layer-by-layer path:
   - Mac name resolution, route, and Tailscale reachability;
   - SSH host identity and authentication;
   - DGX OS, disk, memory, GPU, NVIDIA driver, and Docker;
   - process or container state and listening address;
   - local API health and authentication;
   - Mac integration such as SMB, VNC, Finder, or Zed.

3. Run the smallest read-only checks needed at each layer. Label commands
   `[Mac]` and `[DGX]`. Useful evidence includes:
   - `tailscale status` and `tailscale ping`;
   - a scoped verbose SSH attempt;
   - `nvidia-smi`, `docker info`, `docker ps`, and scoped container logs;
   - `df -h`, cache ownership, and recent kernel or service errors;
   - `ss -ltnp` and `systemctl --user status`;
   - a local API request before the same route from the Mac.

4. Compare the configured bind address, observed listener, requested port,
   firewall or grant path, authentication method, and client URL. Check for port
   collisions and stale processes.

5. State the leading hypothesis and supporting evidence. If evidence is
   insufficient, propose one discriminating test rather than several fixes.

6. Before mutation, present the proposed change, affected workload, risk,
   rollback, and exact post-change check. Apply only the approved minimal fix.

7. Repeat the original failing request and the layer check that exposed the
   fault. Report what remains unverified.

## Diagnostic heuristics

- Works locally but not from the Mac: inspect bind address, Tailscale policy,
  routing, and firewall before touching the service.
- No listener: inspect lifecycle state, configuration, and logs.
- Container exits: inspect image architecture, GPU runtime, memory, model
  compatibility, cache ownership, and disk space.
- `401` or `403`: distinguish an admin master key from a scoped client key,
  then verify token scope and selected route; do not weaken network controls.
- SSH host key changed: stop and verify the new fingerprint from the DGX console.
  Never bypass checking or remove unrelated `known_hosts` entries.
- Failure after reboot: inspect user-service enablement, linger, environment,
  paths, and `MainPID`.
- SMB or VNC failure: validate server configuration, bind boundary,
  authentication files, and process identity before restarting.

## Safety

- Do not restart GPU workloads, rotate keys, broaden grants, disable firewalls,
  change SSH policy, or bind to all interfaces without explicit approval.
- Never delete containers, model caches, configuration, PID files, or user data
  as an exploratory fix. Never recommend `chmod -R 777`.
- Do not paste bearer tokens into command lines or reports. Avoid full
  environment dumps and redact logs before sharing them.
- Preserve the active SSH session during authentication work.
- Validate SSH and Samba configuration before reload or restart.
- Treat GPU hardware errors, filesystem corruption, unexpected host-key changes,
  and repeated service crashes as stop conditions requiring preserved evidence.

## Result

Return the failing layer, evidence, confidence-ranked cause, next test or minimal
fix, rollback, verification result, and remaining unknowns.
