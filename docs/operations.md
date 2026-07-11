# Operations and recovery

Operational quality comes from explicit state, postcondition checks, and a
rollback that was prepared before the change.

## Keep a private service record

For every enabled service, record:

| Field | Why it matters |
|---|---|
| Owner and runtime UID/GID | Determines file access and privilege |
| Exact image or source revision | Makes rebuilds reproducible |
| Command and arguments | Configuration files rarely tell the whole story |
| Bind address and port | Defines the exposure boundary |
| Authentication | Identifies token/password rotation work |
| State, config, secret, and log paths | Enables backup and removal |
| Start mechanism | Distinguishes a shell process, container restart, and systemd |
| Health request | Defines the real postcondition |
| Rollback | Avoids improvisation during an outage |

Do not store live credentials in this record.

## Manual first, persistence second

Start a new runtime manually and prove:

1. the expected process remains alive;
2. the actual listener matches the intended boundary;
3. a local authenticated request succeeds;
4. the Mac-to-service request succeeds;
5. stop and restart behavior is understood.

Only then add a restart policy or systemd unit. The example
[`examples/systemd/vllm.service`](../examples/systemd/vllm.service) calls an
operator-owned launcher rather than embedding a long mutable Docker command in a
unit.

For systemd user services:

- use `Type=simple` when the process stays in the foreground;
- set `UMask=0077` for private generated files;
- use an absolute `ExecStart` and explicit environment-file path;
- use `Restart=on-failure` with a delay, not a tight loop;
- inspect `MainPID`, exit status, and journal after each change;
- enable linger only when services must run without a login session.

## Handoff from a manual process

Avoid two managers controlling one port:

1. Inspect the manual PID and confirm its executable or complete command line.
2. Write and validate the new unit.
3. Stop the confirmed manual process and wait for exit.
4. Refuse handoff if the PID now belongs to another process.
5. Start the unit and verify `MainPID`.
6. Query the real service endpoint.
7. Remove the old PID file only after ownership is clear.

## Configuration changes

Use this sequence for SSH, Samba, gateway, and service configuration:

1. Read the current file and ownership.
2. Reject symlinks or unexpected file types for sensitive destinations.
3. Create a same-filesystem temporary candidate with restrictive permissions.
4. Render structured formats with a real serializer where available.
5. Run the service's validation command against the candidate.
6. Save only the prior managed file or block needed for rollback.
7. Atomically rename the candidate into place.
8. Reload or restart the smallest affected service.
9. Test the external postcondition.
10. Restore the prior managed state if validation or startup fails.

For existing shared configuration such as Samba, prefer a clearly marked include
owned by MacSpark's procedure. Never restore an old whole-file backup over
unrelated changes made later.

## Updating

Updates are deliberate maintenance:

- read upstream release notes and known issues;
- record current versions and health;
- pull or build a versioned candidate without deleting the working version;
- inspect architecture and image digest;
- stop or replace one workload at a time;
- rerun local and Mac-side health requests;
- keep the prior image/source/config until the observation window passes.

A changed bind address, environment file, generated script, or systemd unit does
not alter a running process automatically. Reconcile each active service.

## Credential rotation

Inventory every consumer before rotation. Generate the new secret into a mode
`0600` file, restart transactionally, prove the new credential works, update
clients, and prove the old credential fails. Avoid printing either credential.

Rotate after suspected disclosure, including a token in a URL, shell trace,
terminal capture, screenshot, log, Shortcut export, or issue.

## Backups and removal

Back up operator-owned configuration and small state, not replaceable container
layers. Encrypt backups containing credentials.

Removal should be component-specific:

- stop and disable the specific user unit or container;
- remove only the managed include or unit, then validate remaining configuration;
- preserve user data and model caches unless deletion is separately approved;
- revoke or rotate credentials;
- remove firewall or Tailscale grants no longer needed;
- test that the port is closed and unrelated services still work.

Package installation, OS upgrades, Docker-group membership, Tailscale enrollment,
and external account changes are not automatically reversed by removing a
service. Review them individually.
