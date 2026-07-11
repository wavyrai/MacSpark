# Agent instructions

MacSpark is an operator guide, not an automation product. Preserve that boundary.

## Before proposing changes

1. Read `README.md`, `SECURITY.md`, and only the chapters relevant to the task.
2. Verify version-sensitive claims against current official upstream sources.
3. Separate observed facts, user-provided facts, assumptions, and recommendations.
4. Label commands `[Mac]` or `[DGX]` and say whether they are read-only or mutating.

## Safety contract

- Start with read-only discovery. Do not mutate a machine merely to learn its state.
- Never request, print, commit, or paste credentials, authenticated URLs, tailnet
  names, private hostnames, device identifiers, or full environment dumps.
- Prefer loopback, SSH forwarding, or an explicit Tailscale address. Never use
  `0.0.0.0` as a troubleshooting shortcut.
- Obtain explicit approval before package operations, privilege changes, SSH
  policy changes, service restarts, model deletion, credential rotation, or
  executing downloaded scripts.
- Keep the current SSH session open while changing authentication. Prove a new
  key-only connection before disabling password authentication.
- Treat membership in the Docker group as root-equivalent.
- Pin reviewed source revisions and container images. Do not turn on remote model
  code without a repository-specific review.
- Back up current configuration, validate a candidate, and define rollback before
  restarting SSH, Samba, VNC, Docker, or systemd services.
- Stop on unexpected output. Do not continue later setup phases after a failed check.

## Documentation quality

- Use placeholders from the reserved example ranges and names: `example.com`,
  `192.0.2.0/24`, `<dgx-host>`, and `<reviewed-image>`.
- Link to primary sources rather than copying vendor documentation.
- State exact tested versions when claiming hardware verification.
- Keep snippets small, reviewable, reversible, and independent of the private
  `spark` CLI.
- Run `python3 scripts/validate_repo.py` and
  `python3 scripts/validate_structured.py` before committing. Install the
  pinned parser dependencies from `requirements-validation.txt` into a local
  virtual environment when needed.
