# ING Snap 0.1.2 development candidate (not published)

The proposed name is uniqueoss-ing; ownership/reservation is unverified. This
is a command-line-only candidate (no graphical/Tk feature claim), version 0.1.2,
base core24, grade devel, strict confinement. Application code comes from the
official v0.1.2 portable archive; zip SHA-256 and inner zipapp SHA-256 are pinned.
The existing Apache-2.0 license is included verbatim, and Python 3.12 comes
from supported Ubuntu base/stage packages, not arbitrary downloaded binaries.
No background service, network, network-bind, system-files or personal-files
interface is declared. Only ordinary home and optional removable media.

## Evidence so far

- Official ZIP SHA256:
  d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c
- Contained zipapp SHA256:
  9938fe61a439d201f8f645e73476c47d5045a1802633ca46ddc9997080211659
- Static YAML and shell syntax: verified.
- Executed build hook on the verified source in a temporary directory and
  compared the staged zipapp and license byte-for-byte.
- Wrapper simulated-stage test using existing host Python 3.12: version,
  init/validate with Unicode and spaces passed. This is not a snapd runtime test.
- Snapcraft, snapd and unsquashfs are not available on this computer; no built
  snap file, OS installation, signing or store submission occurred.

## Hosted candidate workflow

The proposed artifact-only workflow uses Canonical’s officially maintained
Snapcraft pack action pinned to commit b7ae3483910f146566387ae54659c67aa3721b20.
It checks exact app ZIP/payload bytes, records the actual Snapcraft and LXD
revisions and embedded stage-package version manifest, extracts license
inventory, and records the exact base snap revision and package list during
confined local testing. Ubuntu package version selection uses the supported
Ubuntu archive; it is not a claim of a pre-pinned fully reproducible runtime.
No package is promoted or published, and a changed runtime needs new review.
The test runner uses snap try only in a disposable VM, requires strict AppArmor
enforcement, and does not loosen any confinement settings. ARM64 and optional
removable media qualification remain separate.

## Build and qualification gates

1. Use a clean disposable Ubuntu VM with Snapcraft and LXD or another
   officially supported isolated build provider already provisioned. Build
   the candidate with `snapcraft pack`; record tool versions and the resulting
   SHA256. Build separately for native amd64 and arm64.
2. Inspect actual packaged meta/snap.yaml, assert strict confinement and the
   exact two declared plugs; inspect staged Python runtime and licenses.
   Compare the packaged zipapp with the pinned public zipapp SHA256.
   Review the complete dependency inventory/SBOM and all source/redistribution
   obligations for staged Ubuntu/Python packages before any public release.
3. Use the official local development workflow in a disposable Snap-capable VM
   to test the reviewed local candidate, with **strict confinement retained**.
   Do not install on the user's computer, use devmode/classic, disable AppArmor,
   or represent an unasserted local artifact as Store-authenticated. If policy
   requires an assertion, wait for an approved signed candidate.
4. Inspect `snap list uniqueoss-ing`, `snap connections uniqueoss-ing` and
   sandbox support (`snap debug confinement` must report strict). Confirm the
   normal home plug; run smoke-snap.sh as a non-root user. The script tests
   genuine local Unicode manifests, snapshot, reuse, stale evidence, refusal
   to overwrite, and denial of a synthetic hidden fixture.
5. Optional removable-media qualification requires a disposable mounted test
   filesystem containing only synthetic data. Verify denial while the plug is
   disconnected, connect the removable-media interface on the test VM, verify
   selected-folder access with the same workflow, then disconnect it. Do not
   request automatic connection or broad access to other users' directories.
6. Test clean removal in the disposable VM and verify user test files are
   preserved. Until these tests pass, there is no confined package qualification.
7. Separate Store work: verify name and publisher authority, licenses and
   required notices, publisher registration, free channel availability,
   metadata, review and release eligibility. Do not submit or promote until
   approved and tested. This candidate uses grade devel intentionally.

Home interface does not cover hidden directories, and removable-media normally
requires explicit connection. The Snap command is uniqueoss-ing rather than
assuming ownership of an independent global ing alias.

Official references:
- https://documentation.ubuntu.com/craft-parts/stable/common/craft-parts/reference/part_properties/
- https://documentation.ubuntu.com/snapcraft/latest/how-to/crafting/manage-dependencies/
- https://snapcraft.io/docs/snapcraft-format/
- https://snapcraft.io/docs/reference/interfaces/home-interface/
- https://snapcraft.io/docs/reference/interfaces/removable-media-interface/
- https://snapcraft.io/docs/explanation/security/snap-confinement/
- https://snapcraft.io/docs/snapcraft-setup/
