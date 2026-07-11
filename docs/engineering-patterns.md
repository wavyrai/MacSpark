# Engineering patterns from the operational scripts

The original private tooling accumulated useful safeguards while coordinating
SSH, Docker, model runtimes, gateways, Samba, VNC, dashboards, and systemd. This
chapter makes those patterns reusable without publishing the production CLI.

## 1. Validate at every trust boundary

Validate user-controlled hostnames, ports, model references, image references,
paths, and structured configuration before constructing a command. Validation
must match the downstream grammar; a value safe for JSON is not automatically
safe for a shell, YAML, URL, systemd unit, or Samba file.

Prefer argument arrays or structured serializers. When a remote root command is
unavoidable, send one intentionally quoted command to a known shell instead of
concatenating untrusted fragments.

Postconditions need validation too. A downloaded executable should report the
expected version and a generated token should match the intended format.
Security-sensitive destinations should be regular non-symlink files. Model
caches are different: Hugging Face snapshots legitimately use links, so resolve
them within the expected cache root and verify that the final target is readable
and regular.

## 2. Resolve one network boundary centrally

Derive the service address once:

1. Use the explicitly configured address when present.
2. Otherwise use the DGX Tailscale IPv4 when Tailscale is connected.
3. Otherwise fall back to `127.0.0.1`.
4. Treat `0.0.0.0` as a separate explicit high-risk mode.

Every service should consume that decision, but its status command must inspect
the actual running listener. Configuration describes intent; the process owns
reality. After an address change, report every service that still needs restart
or replacement.

## 3. Finish the plan before the first mutation

Parse flags, resolve the model, load and validate the profile, choose the image,
build argument arrays, and check collisions before touching a container or
cache. A dry run should exit before directory creation, permission repair,
download, stop, or removal.

```text
parse -> resolve -> validate -> build plan -> dry-run exit
                                      |
                                      v
                            mutate -> verify postcondition
```

This makes previews trustworthy and prevents a late validation error from
destroying a working service.

## 4. Write private files atomically

For secrets, generated code, PID files, and service configuration:

1. reject an unexpected symlink or non-regular destination;
2. create a temporary file on the destination filesystem;
3. set a restrictive umask and final mode;
4. write complete content and validate it;
5. rename it atomically into place;
6. remove the temporary file on interruption.

Create parent secret directories mode `0700` and secret files mode `0600`.
Perform user-owned writes as that user rather than writing as root and repairing
ownership afterward.

## 5. Replace services transactionally

A gateway update can fail after the old container has stopped. Preserve enough
state to reverse every step:

```text
validate candidate
  -> capture old runtime/config
  -> stage old container
  -> install candidate config
  -> start replacement
  -> authenticated health request
       success: remove staged old container
       failure: remove candidate, restore files/name, restart old container
```

Handle interruption as a first-class case. On the next run, detect a staged old
container and reconcile it rather than blindly deleting it.

The same idea applies to package-free binaries: download to a private temporary
file, validate checksum and reported version, then atomically replace the final
path. Refuse silent downgrades.

## 6. Own only a managed configuration fragment

Replacing a shared file such as `/etc/samba/smb.conf` discards local policy and
makes rollback dangerous. Instead:

1. render a clearly marked managed include;
2. add one idempotent include line to the current main file;
3. validate the complete candidate with the service parser;
4. install both changes only after validation;
5. roll back the managed include if final installation or restart fails.

An include preserves file ownership boundaries, not semantic isolation. A
`[global]` section can change every existing share. Review daemon-wide effects
or use a separate service instance when global settings are incompatible.

Removal should delete only that include and its marker. A one-time full-file
backup is useful evidence, not a file to restore over later administrator edits.

## 7. Treat PID files as claims, not identities

A PID can be stale or reused. Before status, stop, or handoff:

- parse a strictly numeric PID;
- use `kill -0` only as an existence check;
- inspect the executable or full command for the expected script/binary;
- for systemd, prefer its current `MainPID`;
- refuse to signal a process that does not match.

Write logs and PID files with private permissions, and remove a stale PID file
only after proving it does not identify the expected live process.

## 8. Harden SSH in a lockout-resistant order

The safe sequence is asymmetric:

1. establish a verified multiplexed administration session;
2. install the intended public key idempotently;
3. open a separate, fresh, key-only connection;
4. evaluate the candidate SSH policy in the live connection context;
5. write a small drop-in and run `sshd -t`;
6. reload rather than terminate the active session;
7. prove another connection before closing the recovery session.

Check-only mode must require an already known host key. An audit that prompts to
trust a new key changes the security state it claims only to inspect.

## 9. Separate control and inference credentials

A dashboard or client bridge should not give a Shortcut the same authority as an
administrator. Use independent tokens:

- an admin token for status and mutating actions;
- an inference-only token for prompt submission;
- an independent gateway key for the OpenAI-compatible API.

Apply constant-time token comparison, request-size limits, bounded concurrency,
generic external errors, private logs, restrictive security headers, and a
specific CORS policy. Invoke subprocesses with fixed argument arrays, never a
shell string. An unauthenticated page shell or health bit must not leak runtime
state. Rotation must update the running service and all clients, and must
invalidate the old token.

## 10. Hand off lifecycle ownership explicitly

Manual launch, container restart policy, and systemd are different owners. Do
not let two owners compete:

1. detect whether systemd already manages the service;
2. refresh generated code/unit files;
3. identify and stop only the matching manual process;
4. wait for exit and fail if it cannot be stopped;
5. enable and explicitly restart the unit;
6. verify active state, `MainPID`, listener, and request;
7. explain linger requirements separately.

`enable --now` does not necessarily restart an already active unit after its
definition changes, so reconciliation should explicitly restart when applying a
new definition.

## 11. Discover the runtime clients actually reach

A dashboard or status tool should inspect the active container command, port,
bind address, and service manager rather than assuming defaults. Only expose a
control button when the corresponding runtime is locally controllable. Report
configured and observed state separately when they disagree.

This prevents a UI from showing a healthy default port while the real service
runs elsewhere, or from offering an action that controls the wrong process.

## 12. Make failure visible to automation

Health checks and setup audits must return nonzero when required checks fail or
when remote checks were skipped. Update commands must propagate download,
validation, and replacement failures. A friendly warning followed by exit zero
makes CI and agents claim success on an unsafe partial setup.

The final success condition should be the user's real path: a request from the
Mac through the selected network and authentication boundary to the intended
model.

## 13. Cache model metadata, not executable behavior

Model profiling can improve defaults without importing repository code:

1. locate the exact local snapshot;
2. parse known JSON metadata fields;
3. calculate a conservative context and memory proposal;
4. identify multimodal architecture and known parser candidates;
5. store a structured profile keyed to the snapshot/runtime;
6. validate every cached value again before launch;
7. allow explicit operator overrides and regeneration.

Never source configuration as code. Do not let a profile silently enable remote
code, unbounded context, or a parser unsupported by the installed runtime.

## 14. Advertise only an intentional reachable service

Bonjour records are an exposure decision, not harmless decoration. Advertise a
service through Avahi only when it is intentionally LAN-bound. Do not advertise
loopback or Tailscale-only endpoints to LAN clients; use SSH configuration or
MagicDNS for those paths.

Generate discovery records from observed service ports, validate their XML, and
remove stale records when the exposure boundary changes.

## 15. Stage third-party downloads before execution

Do not pipe an installer directly from the network into a shell. Download it to
a private temporary file, inspect or checksum it, then execute the complete
artifact deliberately. For archives:

- use a versioned HTTPS source;
- verify a digest or signature when the publisher provides one;
- reject absolute paths, parent traversal, symlinks, and unexpected top-level
  layouts before extraction;
- extract to staging and atomically move the expected directory into place;
- retain the current version until the replacement passes its postcondition.

For source builds, fetch and check out an explicit reviewed commit in detached
state so the same guide revision does not silently build different upstream code.
