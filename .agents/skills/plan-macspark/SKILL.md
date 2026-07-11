---
name: plan-macspark
description: Assess, design, and guide a secure Mac-to-NVIDIA DGX Spark setup using the MacSpark operator guide. Use when a user asks what can be configured, wants prerequisite or architecture advice, or needs help setting up private networking, SSH, NVIDIA Docker and model serving, an authenticated gateway, file sharing, remote desktop, service persistence, or Mac clients.
---

# Plan MacSpark

Use this repository as an operator guide and collection of reviewed examples.
Do not assume a private `spark` CLI or unattended installer exists.

## Workflow

1. Read the repository README, security guidance, architecture, and only the
   chapters relevant to the requested services. Verify version-sensitive details
   against current official vendor or upstream documentation.

2. Establish the requested outcome and discover only decisions that affect it:
   - Mac and DGX OS versions;
   - DGX architecture, memory, free disk, and NVIDIA runtime state;
   - private-network availability and Tailscale policy;
   - desired runtime, model, and client protocol;
   - optional gateway, file sharing, desktop, or persistence;
   - acceptable downtime and system-level changes.

3. Start with read-only inventory. Label every command `[Mac]` or `[DGX]` and
   identify it as read-only or mutating. Separate observed facts, user-provided
   facts, assumptions, and recommendations.

4. Explain the applicable capabilities:
   - private Mac-to-DGX reachability with verified SSH;
   - NVIDIA Docker and an OpenAI-compatible local model endpoint;
   - optional authenticated LiteLLM routing;
   - optional dedicated SMB share and private VNC desktop;
   - optional Finder, Zed, Shortcut, and command-line client integration;
   - optional systemd user-service persistence.

5. Recommend the least-exposed topology. Prefer loopback plus SSH forwarding or
   an explicit Tailscale address. Identify which endpoints authenticate callers
   and which depend on the network boundary. For LiteLLM, keep the proxy admin
   master key separate from scoped client virtual or service-account keys.

6. Produce a phased plan before changing anything:
   - prerequisites and backups;
   - private network and SSH;
   - GPU and container runtime;
   - one inference runtime;
   - optional services, added individually;
   - Mac client integration;
   - persistence and final verification.

7. For each phase, state commands, expected output, files or services changed,
   privilege required, downtime, rollback, and validation.

8. Execute only when requested. Apply and verify one phase at a time. Stop on an
   unexpected result instead of continuing.

## Safety

- Never expose model, gateway, SMB, VNC, or status ports to the public internet.
  Treat `0.0.0.0` as an explicit high-risk choice, not a troubleshooting step.
- Never request credentials in chat or print them in commands, URLs, logs, or
  reports. Use protected files or stdin and redact collected output.
- Never distribute a gateway's administrative master key to inference clients.
- Require TLS or equivalent transport encryption for HTTP on a trusted LAN; a
  firewall supplies reachability control, not confidentiality.
- Verify an SSH host-key fingerprint out of band. Before disabling password
  login, keep the current session open and prove a fresh key-only connection.
- Obtain explicit approval before package upgrades, privilege changes, SSH
  policy changes, service restarts, model deletion, or third-party installers.
- Treat Docker-group membership as root-equivalent.
- Download and inspect external installer scripts before execution. Pin source
  revisions and container images where reviewed versions are available.
- Leave remote model code disabled unless the specific repository was reviewed.
- Check architecture, image compatibility, licenses, gated-model access, and
  disk capacity before downloads.
- Back up existing configuration and validate candidates before restarting SSH,
  Samba, VNC, Docker, or systemd services.
- For SMB, use a dedicated share, SMB3 encryption and signing, and disabled
  symlink traversal. Keep VNC private and password-protected.

## Result

Return a capability selection, recommended topology, phased change plan,
validation checklist, rollback notes, and unresolved decisions. Do not claim the
setup is complete until the Mac-to-service path has been tested.
