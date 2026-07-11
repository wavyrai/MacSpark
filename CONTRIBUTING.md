# Contributing

MacSpark values procedures that are accurate, reviewable, and recoverable on a
real DGX Spark.

## Good contributions

- Correct a command and cite the current official documentation.
- Add observed behavior with DGX OS, driver, container, model, and client versions.
- Improve a validation or rollback step.
- Add a narrowly scoped example that uses placeholders and least privilege.
- Report where a documented procedure differs from a clean system.

## Pull requests

1. Keep changes focused on the operator guide; do not add a one-shot installer.
2. Mark hardware claims as `Verified` only when you ran the complete path on the
   stated versions. Otherwise use `Expected` or `Unverified`.
3. Explain system files, privileges, downtime, and rollback affected by new commands.
4. Remove secrets and identifying environment details from output and screenshots.
5. Run the validation suite:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements-validation.txt
   .venv/bin/python scripts/validate_repo.py
   .venv/bin/python scripts/validate_structured.py
   actionlint .github/workflows/*.yml
   ssh -G -F examples/ssh/config dgx-spark >/dev/null
   ```

   On Linux with Samba tools installed, also run
   `testparm -s examples/samba/macspark.conf`.

Use a normal issue for documentation errors. Follow [SECURITY.md](SECURITY.md)
for unsafe instructions, credential exposure, or vulnerabilities in an example.
