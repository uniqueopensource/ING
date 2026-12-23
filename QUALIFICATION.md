# Qualification

## Automated cross-platform results (23 December 2026)

Source commit: [818902d](https://github.com/uniqueopensource/ING/commit/818902d07aff7fbe985256756bbc6fc86d1001d5).

| Host | Architecture | Python | Core tests | Portable workflow | Desktop widget workflow |
| --- | --- | --- | --- | --- | --- |
| Linux | x86-64 | 3.10, 3.11, 3.12, 3.13 | 4/4 jobs passed | Passed | Passed (isolated X display) |
| Windows | AMD64 | 3.10, 3.11, 3.12, 3.13 | 4/4 jobs passed | Passed | Passed |
| macOS | ARM64 | 3.10, 3.11, 3.12, 3.13 | 4/4 jobs passed | Passed | Passed |

[Core matrix run](https://github.com/uniqueopensource/ING/actions/runs/51333793168) — 12/12 jobs passed, 79 tests in each, zero reported skips. [Desktop qualification run](https://github.com/uniqueopensource/ING/actions/runs/51333793213) — 3/3 jobs passed; verified job logs for the actual Tk widget flow (capture, compare and export) on each host. Each desktop job also ran all 79 tests on Python 3.13.

The portable workflow selects a project folder with spaces and Unicode,
captures and compares local evidence, checks that output replacement is refused
and detects changed evidence. The desktop smoke test drives real widgets
with scripted file chooser selections and synthetic inputs.

## Scope and remaining checks

These are verified automated hosted-runner tests, not independent certification
or a guarantee for every OS release, filesystem, CPU architecture or display.
Native file-dialog interactions are stubbed in the automation; manual product
UX, actual USB/exFAT media, additional CPU architectures, and independent
review remain separate checks. The tested package is available on [GitHub Releases](https://github.com/uniqueopensource/ING/releases/tag/v0.1.2) and [PyPI](https://pypi.org/project/uniqueoss-ing/0.1.2/).

ING performs local, declared-dependency observation only. It does not
execute tasks, contact services or modify artifacts. Do not represent
a reusable result as proof of correctness, security, or authorization.
