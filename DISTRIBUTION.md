# ING 0.1.2 distribution status

Status as checked on 23 December 2026. ING is a local, offline planner. This ledger distinguishes public releases from candidates, tests, archives and future integrations. A test result is not independent security certification.

## Confirmed public downloads

- [GitHub Releases](https://github.com/uniqueopensource/ING/releases/tag/v0.1.2): tested public beta, portable zipapp and source artifacts.
- [PyPI](https://pypi.org/project/uniqueoss-ing/0.1.2/): public wheel and source distribution; install `uniqueoss-ing` via pip, pipx or uv tool (one registry).
- [GHCR](https://github.com/uniqueopensource/ING/pkgs/container/ing): `ghcr.io/uniqueopensource/ing:0.1.2`, Linux amd64 CLI. [Actual container qualification](https://github.com/uniqueopensource/ING/actions/runs/51338042652) passed; anonymous manifest retrieval verified digest `sha256:78eecb492f8a063da7d3180a13c40753ff3b41642426e1a40b0ba9c3c57988bf`.
- [Zenodo](https://doi.org/10.5281/zenodo.25567222): published software archive, DOI, not a package manager.
- [Debian/Ubuntu package](https://github.com/uniqueopensource/ING/releases/download/v0.1.2/uniqueoss-ing_0.1.2-1_all.deb): verified direct-download CLI package, apt install/smoke/remove passed on Ubuntu 22.04/24.04 x64 and Ubuntu 24.04 ARM64. [Successful run](https://github.com/uniqueopensource/ING/actions/runs/51340835553); SHA-256 `693c6a5b10d39d9c4298e647229a0bc1335e7887f434a8b6c6a901f32d326f6a`. Not admitted to official distro repositories.
- [Arch Linux direct download](https://github.com/uniqueopensource/ING/releases/download/v0.1.2/uniqueoss-ing-0.1.2-1-any.pkg.tar.zst): unsigned CLI package, clean installed workflow passed on Arch x86-64/Python 3.14.10 ([qualification](https://github.com/uniqueopensource/ING/actions/runs/51343325835), [publication](https://github.com/uniqueopensource/ING/actions/runs/51344333916)); SHA-256 `653ba1a818e046bbb2566f07629d97a8c725e09e368209f8c22cee8a508aedc1`. Not submitted to AUR.

## Distribution roadmap (34 channels)

| # | Channel | Status / remaining gate |
|---|---|---|
| 1 | Docker Hub | Not published; single-repository OIDC or organization-scoped publishing permission required. Do not reuse another product's token. |
| 2 | GitHub Container Registry | Public verified image, Linux amd64 CLI only; no GUI or ARM image claim. |
| 3 | Homebrew tap | [Public tap](https://github.com/uniqueopensource/homebrew-ing); `brew install uniqueopensource/ing/ing` qualified on Apple Silicon. [Intel job](https://github.com/uniqueopensource/ING/actions/runs/51339077173/job/158605418896) cancelled while rebuilding dependencies; actual ING smoke test did not run. Linux remains unqualified; new manual qualification workflow prepared. |
| 4 | Scoop bucket | Recipe prepared; runner qualification blocked; bucket not live. |
| 5 | Conda-forge | [Original qualification](https://github.com/uniqueopensource/ING/actions/runs/51341368252) built the noarch package and passed four installed CLI jobs on Ubuntu/macOS with micromamba (Python 3.10/3.13); two Windows micromamba launcher Unicode failures remain unresolved. [Supplemental official Conda 26.10.0](https://github.com/uniqueopensource/ING/actions/runs/51342588251) passed both Windows AMD64 jobs (Python 3.10/3.13) for the same exact artifact and unchanged Unicode test. All six intended installer jobs now passed using those specified installers; GUI not tested. Direct-download workflow prepared, not admitted to conda-forge; maintainer review pending. |
| 6 | Zenodo | Published archive, DOI [10.5281/zenodo.25567222](https://doi.org/10.5281/zenodo.25567222). |
| 7 | Software Heritage | Archive request accepted; completion and permanent identifier pending. |
| 8 | UniqueOSS website | Project page change merged and full Windows build passed; Firebase Hosting access returned 403. Live homepage has no ing card and `/docs/ing` returned 404; not deployed. |
| 9 | SourceForge | No mirror published; project ownership/setup and artifact hash verification needed. |
| 10 | Anaconda.org | Same verified Conda noarch CLI artifact: four Linux/macOS micromamba jobs and two official Conda Windows jobs passed; Windows micromamba Unicode issue remains unresolved. SHA256 `9b8720425e5c707848e6363483425646a84cc60f61aecf16827641d2e81d7984`. No Anaconda channel published; scoped publisher authorization pending. |
| 11 | WinGet | No listing; supported Windows installer, clean install/uninstall and package manifest review required. |
| 12 | Chocolatey | No listing; package, clean installation, validation and moderation required. |
| 13 | Microsoft Store | No ING app listing; packaged Windows app, signing and Store certification required. |
| 14 | Standalone EXE/MSIX | Native Windows CLI rerun [passed](https://github.com/uniqueopensource/ING/actions/runs/51340038154); native archive withheld for missing runtime redistribution notices. Installer signing and clean installation remain separate. |
| 15 | Snap Store | No snap; confined build, explicit folder access, amd64/arm64 qualification and store review needed. |
| 16 | Flathub | No Flatpak listing; app identity, manifest, AppStream, sandboxed desktop testing and maintainer review needed. |
| 17 | AppImage | No released AppImage; self-contained Python/Tk bundling, FUSE/clean-host test needed. |
| 18 | Arch Linux AUR | [Corrected Arch makepkg/install qualification](https://github.com/uniqueopensource/ING/actions/runs/51343325835) and [direct download](https://github.com/uniqueopensource/ING/releases/download/v0.1.2/uniqueoss-ing-0.1.2-1-any.pkg.tar.zst) passed. Unsigned package qualified on clean Arch x86-64/Python 3.14.10; no GUI/AUR admission claim. Publisher/maintainer review pending. |
| 19 | Nixpkgs | Local derivation candidate and CLI smoke test prepared; actual Nix build/install, native platform qualification and maintainer review remain pending. |
| 20 | Debian/Ubuntu .deb | [Direct-download .deb is live](https://github.com/uniqueopensource/ING/releases/download/v0.1.2/uniqueoss-ing_0.1.2-1_all.deb), all three clean apt test jobs and attachment completed in [qualification run](https://github.com/uniqueopensource/ING/actions/runs/51340835553). Official Debian archive review remains separate. |
| 21 | Fedora/RHEL RPM / COPR | [RPM candidate](https://github.com/uniqueopensource/ING/actions/runs/51344043175) build passed but Fedora 43 and openSUSE Leap 16 installed qualification jobs failed. Investigate and rerun; no RPM publication or RHEL compatibility claim. |
| 22 | openSUSE Build Service | No package; distribution-specific build, native install tests and project authorization needed. |
| 23 | GNU Guix | Local Guix recipe candidate and CLI smoke test prepared; actual Guix build/install and maintainer review remain pending. |
| 24 | Native macOS .app/.dmg | Functional CLI archives passed but withheld for incomplete runtime redistribution notices. App bundle signing, notarization and installer testing remain pending; no DMG release. |
| 25 | Mac App Store | No listing; developer membership, signing, sandbox compliance, packaging and review required. |
| 26 | MacPorts | Local Portfile candidate and CLI smoke test prepared; actual MacPorts lint/build/install and maintainer review remain pending. |
| 27 | Homebrew Core | No formula accepted; separate Core eligibility, stable qualification and review pending. |
| 28 | VS Code Marketplace | No ING extension; real extension implementation, testing and publisher review are prerequisites. |
| 29 | Open VSX | No extension; implemented and qualified extension required. |
| 30 | JetBrains Marketplace | No plugin; actual IDE integration, platform tests and review required. |
| 31 | GitHub Marketplace | No Marketplace action; real workflow-specific action, tests and listing review needed. |
| 32 | MCP Registry | No ING MCP server; an actual bounded server, protocol conformance and registration required. |
| 33 | Docker MCP Catalog | No catalog listing; real MCP server, packaging, tests and catalog review required. |
| 34 | Cursor / other MCP clients | No integration claim; real tested MCP server/client compatibility and user-selected setup required. |

Original qualification evidence remains in [QUALIFICATION.md](QUALIFICATION.md). Self-contained native CLI candidate archives passed on Linux x64/ARM64 and macOS x64/ARM64 in [the original run](https://github.com/uniqueopensource/ING/actions/runs/51339012341), and the [Windows x64 rerun](https://github.com/uniqueopensource/ING/actions/runs/51340038154) passed. These unsigned archives are withheld: exact archive inspection found missing third-party runtime notices and unverified redistribution provenance. See [native redistribution prerequisites and exact hashes](packaging/NATIVE-REDISTRIBUTION.md). They are not MSI/MSIX or DMG installers. Native installer, manual file picker and registry-specific qualification do not follow automatically from these tests. This ledger records evidence, not a promise of availability. No new ING application version was created for these distribution checks.
