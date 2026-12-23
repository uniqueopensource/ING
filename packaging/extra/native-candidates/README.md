# Additional ing 0.1.2 package candidates

These are local, unsubmitted candidates, not published packages. Each uses the exact public PyPI source archive (53,677 bytes, SHA256 cf9c0accb93506fc122d903e9dd2fefe9fd3b1626bad0cd43ef634c77634615b). The recipes do not imply GUI qualification or registry approval.

Use disposable approved hosts with the corresponding package manager already installed; keep the source checkout and installed package separate. Record actual platform, architecture, tool version, output, source hash, test results, and any skips.

## Nix

On a Nix-equipped Unix host, use a pinned official Nixpkgs revision (nixos-26.11 commit 1fbe61b5b2777efca71359c92e61e1a638760997, observed on 23 December 2026):

    nix-build nix/default.nix -I nixpkgs=https://github.com/NixOS/nixpkgs/archive/1fbe61b5b2777efca71359c92e61e1a638760997.tar.gz
    python3 smoke.py ./result/bin/ing

Run on Linux x86-64/ARM64 and macOS ARM64/x86-64 before claiming those systems. Nix build/install tests and Nixpkgs review are separate; a private nix store result is not an upstream release.

## MacPorts

On a dedicated macOS test host with approved MacPorts configuration, use the MacPorts guide for a local test ports tree, create its index with `portindex`, and run `port lint --nitpick uniqueoss-ing`, `port test uniqueoss-ing`, then `port install uniqueoss-ing`. Do not alter an existing personal machine's sources or install into its /opt/local without separate approval. After actual installation:

    python3 smoke.py /opt/local/bin/ing

The candidate's maintainer is deliberately nomaintainer; obtain maintenance consent before proposing any upstream listing, and verify available setuptools >=77, Python 3.13, port ownership and conflict policy.

## GNU Guix

On a dedicated GNU Guix host with a configured daemon and a pinned/current channel that provides a compatible PEP 517 builder and setuptools >=77:

    guix describe
    guix build -f guix/uniqueoss-ing.scm
    guix shell --pure -f guix/uniqueoss-ing.scm python bash -- sh -c 'python3 smoke.py "$(command -v ing)"'

The last command resolves the packaged executable within the dedicated Guix environment. Run `guix lint -f guix/uniqueoss-ing.scm` where supported and retain its version and diagnostics. Separate Guix review and maintenance consent are required before any submission.

The shared smoke script tests real installed executables against a temporary workspace including Unicode absolute paths, no-overwrite behavior and stale evidence. Do not label Nix, MacPorts, or Guix as tested until their actual package-manager build and install succeeds.
