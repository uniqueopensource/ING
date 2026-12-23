# ING 0.1.2 distribution status

Status as checked on 23 December 2026. ING is a local, offline planner. This ledger distinguishes public releases from candidates, tests, archives and future integrations. A test result is not independent security certification.

## Confirmed public downloads

- [GitHub Releases](https://github.com/uniqueopensource/ING/releases/tag/v0.1.2): tested public beta, portable zipapp and source artifacts.
- [PyPI](https://pypi.org/project/uniqueoss-ing/0.1.2/): public wheel and source distribution; install `uniqueoss-ing` via pip, pipx or uv tool (one registry).
- [GHCR](https://github.com/uniqueopensource/ING/pkgs/container/ing): `ghcr.io/uniqueopensource/ing:0.1.2`, Linux amd64 CLI. [Actual container qualification](https://github.com/uniqueopensource/ING/actions/runs/51338042652) passed; anonymous manifest retrieval verified digest `sha256:78eecb492f8a063da7d3180a13c40753ff3b41642426e1a40b0ba9c3c57988bf`.
- [Zenodo](https://doi.org/10.5281/zenodo.25567222): published software archive, DOI, not a package manager.

## Distribution roadmap (34 channels)

| # | Channel | Status / remaining gate |
|---|---|---|
| 1 | Docker Hub | Not published; single-repository OIDC or organization-scoped publishing permission required. Do not reuse another product's token. |
| 2 | GitHub Container Registry | Public verified image, Linux amd64 CLI only; no GUI or ARM image claim. |
| 3 | Homebrew tap | [Public tap](https://github.com/uniqueopensource/homebrew-ing); `brew install uniqueopensource/ing/ing` qualified on Apple Silicon. Intel macOS qualification in progress; Linux unqualified. |
| 4 | Scoop bucket | Recipe prepared; runner qualification blocked; bucket not live. |
| 5 | Conda-forge | Source candidate tested; native Conda installation and maintainer review pending. |
| 6 | Zenodo | Published archive, DOI [10.5281/zenodo.25567222](https://doi.org/10.5281/zenodo.25567222). |
| 7 | Software Heritage | Archive request accepted; completion and permanent identifier pending. |
| 8 | UniqueOSS website | Project page change merged and full Windows build passed; Firebase deployment returned 403. Not verified live. |
| 9 | SourceForge | No mirror published; project ownership/setup and artifact hash verification needed. |
| 10 | Anaconda.org | Conda recipe candidate; native build/install and publisher/channel authorization pending. |
| 11 | WinGet | No listing; supported Windows installer, clean install/uninstall and package manifest review required. |
| 12 | Chocolatey | No listing; package, clean installation, validation and moderation required. |
| 13 | Microsoft Store | No ING app listing; packaged Windows app, signing and Store certification required. |
| 14 | Standalone EXE/MSIX | Native Windows CLI rerun [passed](https://github.com/uniqueopensource/ING/actions/runs/51340038154); standalone installer signing and clean install/uninstall qualification remain separate. |
| 15 | Snap Store | No snap; confined build, explicit folder access, amd64/arm64 qualification and store review needed. |
| 16 | Flathub | No Flatpak listing; app identity, manifest, AppStream, sandboxed desktop testing and maintainer review needed. |
| 17 | AppImage | No released AppImage; self-contained Python/Tk bundling, FUSE/clean-host test needed. |
| 18 | Arch Linux AUR | Source candidate tested; native PKGBUILD/makepkg install and publisher review pending. |
| 19 | Nixpkgs | No package; reproducible derivation, native checks and maintainer review needed. |
| 20 | Debian/Ubuntu .deb | Candidate build/extraction passed. [Qualification run](https://github.com/uniqueopensource/ING/actions/runs/51340180466) installed via apt but failed installed smoke invocation on three hosts; the invocation has been corrected, and a new qualification result is pending. No release attachment yet. Official Debian archive review is separate. |
| 21 | Fedora/RHEL RPM / COPR | RPM spec candidate; isolated rpm build, DNF install/remove, maintainer or COPR publishing pending. |
| 22 | openSUSE Build Service | No package; distribution-specific build, native install tests and project authorization needed. |
| 23 | GNU Guix | No package; reproducible recipe, dependency verification, native tests and maintainer review needed. |
| 24 | Native macOS .app/.dmg | Native qualification does not establish app bundle signing, notarization, compatibility or installer testing; no DMG release yet. |
| 25 | Mac App Store | No listing; developer membership, signing, sandbox compliance, packaging and review required. |
| 26 | MacPorts | No port; validated Portfile, native installation and maintainer review required. |
| 27 | Homebrew Core | No formula accepted; separate Core eligibility, stable qualification and review pending. |
| 28 | VS Code Marketplace | No ING extension; real extension implementation, testing and publisher review are prerequisites. |
| 29 | Open VSX | No extension; implemented and qualified extension required. |
| 30 | JetBrains Marketplace | No plugin; actual IDE integration, platform tests and review required. |
| 31 | GitHub Marketplace | No Marketplace action; real workflow-specific action, tests and listing review needed. |
| 32 | MCP Registry | No ING MCP server; an actual bounded server, protocol conformance and registration required. |
| 33 | Docker MCP Catalog | No catalog listing; real MCP server, packaging, tests and catalog review required. |
| 34 | Cursor / other MCP clients | No integration claim; real tested MCP server/client compatibility and user-selected setup required. |

Original qualification evidence remains in [QUALIFICATION.md](QUALIFICATION.md). Self-contained native CLI candidate archives passed on Linux x64/ARM64 and macOS x64/ARM64 in [the original run](https://github.com/uniqueopensource/ING/actions/runs/51339012341), and the [Windows x64 rerun](https://github.com/uniqueopensource/ING/actions/runs/51340038154) passed. These archives are unsigned, not MSI/MSIX or DMG installers, and require bundled dependency redistribution and notice review before publication. Native installer, manual file picker and registry-specific qualification do not follow automatically from these tests. This ledger records evidence, not a promise of availability. No new ING application version was created for these distribution checks.
