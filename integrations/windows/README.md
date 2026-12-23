# ING Windows packaging candidates (0.1.2)

The candidate packages use the published portable ING application and do not redistribute Python, change its version, or claim production readiness.

- **Chocolatey**: exact ZIP URL and SHA-256, standard Chocolatey helpers, Python 3.13 dependency and reversible command shim. The manual workflow builds a local nupkg, installs it on a disposable Windows runner, tests the installed command, and removes the package.
- **MSI**: a per-user WiX 3 x64 MSI for the exact ZIPapp and Windows launchers, with user-level PATH registration and standard uninstall. Python 3.10+ must already be available separately; the workflow tests using Python 3.13. No Python binaries, runtime licenses or self-contained runtime are included.
- **WinGet**: generated three-file manifest for the actual MSI hash, with Python 3.13 dependency. Manifest URL is not usable until the exact MSI has been separately qualified and published. Manifest validation is attempted only when WinGet already exists; no LocalManifestFiles security setting is changed. Catalog submission and actual WinGet install are separate.
- **Scoop**: a separate manual disposable VM candidate uses a real standard local test account, existing RemoteSigned policy only and normal official installer. The installer SHA-256 is pinned and official Scoop/Main Git branch heads are checked immediately before and after installation. The installer itself follows upstream tips (not a commit argument); drift causes the test to stop, and the pinned installer/source need re-review. No user device, external account, unsupported override or public bucket is involved. The workflow is unqualified until an actual supported standard-account run passes.

The qualification jobs are manual and artifact-only. No community-feed registration, package-manager policy changes, signing, production claims or external releases are performed.
