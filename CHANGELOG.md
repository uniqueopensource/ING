# Changelog

## 0.1.2
- Use the manifest folder by default, independent of the working directory; explicit root overrides work as before.
- Optional exclusive output for storage without hard links.
- Strengthened portable path validation and added Windows/macOS/Linux launch helpers.

## 0.1.1
- Added read-only saved JSON plan rechecking against current local evidence.
- Added integration acceptance evidence and portable zipapp packaging.

## 0.1.0
- ING 1 portable JSON manifest, trusted snapshot, and deterministic plan formats.
- Strict schema and graph validation, bounded local file observation, explicit evidence predicates.
- CLI for initialization, validation, baseline capture, checksum verification, and change-impact planning.
- Offline HTML, JSON, and terminal reports. No automatic task execution or network service.
- Automated tests and a small report example with a changed requirement.
