# Qualification

The source code is available to run cross-platform tests. Packaged release is
pending. 79 automated tests passed on Linux, with Python 3.10, 3.11, 3.12
and 3.13. The installed local tool also passed a SheetReview integration
experiment using fictional inputs.

The hosted workflows run the core tests and portable archive on Linux,
Windows and macOS, and the separate desktop widget smoke test on actual
hosted displays where available. Native file picker behavior and independent
review are separate qualification steps. A workflow definition or pending
run is not a passing test.

ING performs local, declared-dependency observation only. It does not
execute tasks, contact services or modify artifacts. Do not represent
a reusable result as proof of correctness, security, or authorization.
