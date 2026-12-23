# Security and trust boundary

ING is a local, read-only planner, apart from an explicitly requested new output file.
It never runs task commands, loads arbitrary plugins, connects to services, or deletes artifacts.
Use it on a trusted local workspace with operator-controlled documents and files.

- A snapshot is an operator-trusted baseline, not a signature or proof of who produced a file.
  SHA-256 checksums catch accidental changes, not a malicious author who can rewrite all hashes.
- All dependencies must be declared. Missing declarations can lead to incorrect reuse.
- Existing evidence checks are necessary constraints, not a proof that an output satisfies every
  natural-language requirement. Do not treat a reuse result as authorization to deploy or perform an external action.
- Paths are relative, normalized, and constrained to regular files under an explicit root.
  Existing symlinks, Windows junctions, and other reparse points are refused. Do not use a workspace concurrently writable by an untrusted user.
- Artifacts and documents have size and input bounds. Large CSV files can still require substantial RAM.
- Explicit portable output mode uses exclusive new-file creation, never replacement. It is not crash-atomic; reject incomplete output after interruption.
- The HTML report escapes user-provided text; it contains no script, external resource, or form.
- Do not include secrets in requirement text, file names, or shareable manifests/reports.

There is no independent security audit. Report possible issues privately to the maintainer rather
than posting sensitive reproduction material. Do not use ING to inspect a third party's files without permission.
