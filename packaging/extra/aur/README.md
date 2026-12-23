# ING for Arch Linux

Proposed local PKGBUILD for the unchanged v0.1.2 testing release, not an AUR listing.
Package name follows the PyPI distribution name and application identity. The build uses the verified source archive, builds a wheel without isolated dependency fetching, and installs via python-installer.

From a clean Arch build environment with base-devel and devtools already installed:

```sh
cd uniqueoss-ing
makepkg --verifysource
makepkg --syncdeps
namcap PKGBUILD
namcap uniqueoss-ing-0.1.2-1-any.pkg.tar.zst
makepkg --printsrcinfo > .SRCINFO
```

Install the built package in a disposable Arch test VM using normal pacman tools; run `ing --version`, `ing doctor`, `ing init --project arch-test --out example.ing`, and `ing validate example.ing`. The optional desktop UI requires Tk and native GUI verification. Ensure all unit tests pass on Arch's current Python, including any runtime changes beyond the Python 3.10–3.13 upstream qualification.

Before any AUR submission: verify that neither Arch official repositories nor the AUR have an existing equivalent package, use a consenting maintainer account, run makepkg and namcap, and generate .SRCINFO using makepkg itself. No submission or account registration was performed.
