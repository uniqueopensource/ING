# ING 0.1.2 core24 base-only Snap (candidate; no public release)

This separate candidate leaves the prior successful staged-Python AMD64
candidate untouched. The previous candidate bundled two Ubuntu Python
packages 3.12.3-1ubuntu0.19 but the tested core24 rev 2322 supplied Python
3.12.3-1ubuntu0.17. It also shipped ELF extensions linked to Readline and DB
requiring redistribution review. This new candidate avoids both staged
runtime files and the patch mixture by explicitly using only Python 3.12
provided in the core24 base namespace.

Canonical confirms Python is available in core24 and earlier bases and that
core26 removes the bundled interpreter. Canonical generally recommends
bundling Python; this base-only variant deliberately trades independent
runtime portability for reduced package duplication and clearer redistribution
scope. Core24 is a supported base for amd64 and arm64. Record actual tested
base package versions and repeat qualification after material base changes.
References:
https://documentation.ubuntu.com/core/reference/release-notes/
https://documentation.ubuntu.com/core/reference/support-duration/
https://documentation.ubuntu.com/craft-parts/latest/common/craft-parts/reference/plugins/python_plugin/

Same official ING archive and zipapp SHA256; same Apache-2.0 license, version,
strict confinement, grade devel and home / opt-in removable-media interfaces.
No stage-packages, executable runtime or ELF payload is included. The mount
namespace supplies /usr/bin/python3.12: the launcher fails closed if this is
absent, never finds an arbitrary user PATH executable. No network interface,
background service, graphical runtime or hidden personal-files privileges.
The official zipapp contains 14 entries and no ELF native binaries; the
overridden build hook was executed locally and stages exactly six files.
These static hook checks are not snap runtime qualification.

Manual proposed workflow: snap-base-only-qualification.yml. It uses the
previously verified Canonical pinned build action on Ubuntu 24.04 amd64 and
arm64, with separate clean strict test VMs. Each build must prove no primed
stage packages and no ELF payload, pin exact app and license hashes, retain
actual tool revisions and packaging metadata. Each test verifies the same-run
arch-specific artifact checksum, requires a strict runner and an enforcing
AppArmor profile, records the installed core24 revision and base dpkg
inventory, confirms home connected/removable disconnected, runs non-root
CLI operations on synthetic ordinary and hidden fixtures, verifies overwrite
and stale-evidence behavior, and removes the test snap.

This is a local snap try test, not a Store-asserted installation test. All
artifact bytes remain retained in the workflow only, with no publish job or
publisher credentials. Review exact base dependency and application notices.
ARM64, USB scope, any future GUI and release eligibility are pending until
actual test evidence exists. No Store submission/account or release.
