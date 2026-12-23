# ING 0.1.2 Linux package candidates

These are independent binary packaging candidates. They use
the exact public ING 0.1.2 portable zipapp asset. No change to ING source or
application version, no system install, no third-party publication.

## Inputs and evidence

- Official release asset: https://github.com/uniqueopensource/ING/releases/download/v0.1.2/ING-Portable.zip
- Verified downloaded SHA-256: d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c
- Debian package: uniqueoss-ing_0.1.2-1_all.deb
- Generated package SHA-256 is recorded per qualification workflow run.
- Python >= 3.10. Tkinter optional (GUI); no GUI claim or desktop entry.
- Debian 13 x86_64 / Python 3.13.5 archive-extraction smoke test: PASS.
  The standalone local smoke test passed. Package metadata and ownership verified with dpkg-deb -I
  and -c. Extracted zipapp equals upstream official zipapp byte-for-byte.
  CLI tests: version, doctor, Unicode/spaced path, init, validate, snapshot,
  verify, plan/reuse counts, check-plan, overwrite refusal, stale detection.
- No actual OS package manager installation, GUI test, dependency-resolution
  test on a clean host, upgrade/uninstall test, signing, repository publishing,
  or distribution maintainer review.

## Debian/Ubuntu

On a clean supported packaging host, place ING-Portable.zip alongside the
scripts. Run ./build-deb.sh and ./smoke-deb.sh. This is a direct-download
binary package candidate (not an official Debian archive submission).
The manual Debian qualification workflow builds and tests the package through apt on fresh GitHub-hosted runners. It does not publish unless explicitly requested, and does not test a GUI.
Before recommending system installation, verify command-name conflicts, test
with apt in clean disposable Debian and Ubuntu targets and both architectures,
verify dependency resolution, upgrade/uninstall, and test the optional Tk GUI.
Debian/Ubuntu archive admission separately needs source package metadata,
packaging-policy compliance, source-built artifacts, and maintainer review.
Official packaging reference: https://www.debian.org/doc/debian-policy/

## Fedora/RPM

uniqueoss-ing.spec and ing-launcher are ready for isolated qualification; no
RPM binary was built (rpmbuild/rpm not installed on this host).
On a clean Fedora build host, place the zip and launcher under SOURCES and
uniqueoss-ing.spec under SPECS in an isolated rpmbuild tree. Build with
rpmbuild --define "_topdir /path/to/temporary/tree" -bb SPECS/uniqueoss-ing.spec.
Inspect with rpm -qip and rpm -qlp, extract into a disposable location,
then run the smoke tests and test install/remove with dnf on clean VMs.
Do not claim Fedora repository eligibility from this zipapp wrapper: official
Fedora inclusion requires appropriate source-based packaging and review.
Reference: https://docs.fedoraproject.org/en-US/packaging-guidelines/

## Snap Store

Pending: Snapcraft on Ubuntu build infrastructure, target base with Python
3.10+, bundled Tk/Tcl if desktop claimed, strict-confinement manifest, source
checksum, icon/desktop metadata, test under confinement and clean amd64/arm64
hosts, publisher Ubuntu One login and unique name ownership/registration,
store metadata, rights review and channel qualification.
For this local-file planner, validate selected normal user folders and mounted
volumes under the restricted home/removable-media interfaces; do not attempt
classic confinement or assume hidden folders/USB access. Report actual access
limits. No network interface is needed for the core application.
References:
https://documentation.ubuntu.com/snapcraft/latest/how-to/crafting/manage-dependencies/
https://documentation.ubuntu.com/security/security-features/privilege-restriction/snap-confinement/
https://documentation.ubuntu.com/snapcraft/9.0/how-to/publishing/manage-revisions-and-releases/

## Flathub

Pending: verified unique reverse-DNS app ID (proposed com.uniqueoss.ING,
subject to domain authorization and naming), AppStream MetaInfo, desktop
entry and icon, truthful UI screenshots and support/license metadata,
offline reproducible source build with all dependencies pinned and available,
Tk/Tcl against a compatible supported runtime, manifest lint, sandboxed GUI
qualification on x86_64 and aarch64. Tk file dialogs should not be represented
as portal-safe without integration/testing; minimize file permissions and
validate explicit file access. No network needed. Submit only after Flathub
requirements and actual desktop behavior are met; maintainer review required.
References:
https://docs.flathub.org/docs/for-app-authors/requirements
https://docs.flathub.org/docs/for-app-authors/metainfo-guidelines
https://docs.flathub.org/docs/for-app-authors/submission

## AppImage

Pending: Linux native standalone bundles with Python/Tcl/Tk for x86_64 and
aarch64 (do not simply call an arbitrary system Python and claim standalone);
build on compatible baseline Linux with redistributable dependencies, audit
their licenses, AppDir with AppRun, valid desktop entry/icon, appimagetool and
checksums. Test extracted filesystem and normal FUSE execution on clean
hosts without Python installed, test desktop interaction, and check package
signing/release provenance before attaching an AppImage to the official release.
Reference: https://docs.appimage.org/packaging-guide/manual.html
