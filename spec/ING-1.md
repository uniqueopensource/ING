# ING 1 working format

A portable, explicit dependency graph for local artifacts. This is a project
specification, not an adopted industry standard.

## Manifest

The file extension is `.ing`; content is UTF-8 JSON without a BOM. The top-level
format discriminator is `ing/1`. The JSON Schema is an interchange aid.
The reference validator also rejects unknown fields, duplicate JSON keys,
unresolved references, duplicate identifiers/references, unusable paths, file
collisions, dependency cycles, invalid checks and unsupported versions.

Identifiers are ASCII, case-sensitive, starting with A-Z/a-z and limited to 80
characters (letters, digits, dot, underscore, hyphen). Requirement text is
versioned by exact content: any textual difference causes invalidation.
No semantic equivalence is inferred. A source is an explicitly named local
file. A task declares one output artifact, zero or more requirement/source/task
dependencies (at least one in total), and at least one explicit validation check.

Paths are NFC-normalized relative POSIX paths with safe components. They cannot
refer to an absolute path, parent, reserved Windows device name, alternate data
stream, symlink, nonregular file, or another declared file under a case-folded
path. Directory/file prefix collisions are invalid. The root is supplied by the
operator and is not carried in the portable document.

Limits: 4 MiB manifests, 64 MiB snapshots, 32 MiB per observed artifact, 5000
requirements/sources/tasks apiece, 100,000 aggregate edges, 50 checks per task.
Integers are restricted to ±(2^53−1); JSON floating-point literals, NaN, Infinity
and invalid Unicode scalars are rejected. Nested JSON is limited to 40 levels.
The canonical byte encoding is defined specifically for ING v1: UTF-8,
no insignificant whitespace, object keys sorted by Unicode scalar order,
JSON escapes as emitted by Python's json encoder with ensure_ascii=False,
slashes unescaped, no exponent/floating-point, lowercase true/false/null.
This is not RFC 8785/JCS. Manifest normalization sorts object arrays by IDs and
reference arrays lexically. Check array order is preserved. Display titles
default to IDs and are not operational task dependencies.

## Notes

Each requirement, source and task can include a plain text `note`. For example,
a source can record who maintains its data.

```json
{"id":"orders","path":"orders.csv","note":"Ask the billing team about refunds."}
```

Use 1 to 4096 characters with at least one non-whitespace character and no
NUL. The HTML report shows each note once, labeled by kind and ID. Notes are
visible in snapshots and reports, so keep private information out of them.
When notes are present the plan includes a `notes` array of `{kind, id, text}`
entries from the desired manifest, grouped by requirement, source and task,
then sorted by ID within each group.

Adding, editing or removing a note changes the document checksums and calls
for a fresh report. It never requires redoing a task on its own. Changing
requirement text or a source path still affects the tasks that use it.

Older validators reject unknown fields, including `note` in manifests and
embedded snapshot manifests. Omit notes for older tools and capture a fresh
baseline with that version if needed. Existing manifests and snapshots
without notes remain valid.

## Explicit checks

- `nonempty`: file contains at least one byte.
- `byte_size`: file size in bytes is between inclusive `min` and `max` (0–32 MiB).
- `text_contains`: UTF-8 text has the literal substring (case-sensitive).
- `json_equals`: resolve a JSON Pointer and compare an exact JSON scalar including
  its type. JSON files use the same strict scalar and size rules as manifests.
- `csv_rows`: a UTF-8 or UTF-8-BOM CSV has a valid unique, nonempty header,
  consistent row width, and a number of records between inclusive min/max.
- `csv_sum`: sum the named column's signed decimal integers exactly, with no
  whitespace, grouping separators or floating-point, within the safe integer
  range at every addition.

These checks are deliberately data-only. Unknown checks are rejected. A false
or unreadable check must not be treated as verified evidence.

## Snapshot

`ing-snapshot/1` is captured after an operator has produced named files using
the manifest. It contains the normalized manifest, its SHA-256, source
observations, task artifact observations, and explicit check outcomes. Each
available observation records SHA-256 and byte length. Unavailable observations
record a reason without copying artifact contents. A task is verified only when
its own checks pass, all declared sources are available, and each prerequisite
is verified. The snapshot SHA-256 covers all fields except the checksum itself.

An optional plain-text `label` (1 to 256 characters, at least one
non-whitespace character, no NUL) may be supplied with `ing snapshot --label` to
record when or from which revision a baseline was made. When omitted, `label`
is left out so identical inputs produce identical bytes, and existing unlabeled
snapshots remain valid. When a baseline carries `label`, plans include it as
`baseline_label` and text and HTML reports display it (HTML-escaped).

The receiver must trust the snapshot's origin. A checksum alone is not an
authentication mechanism, cannot prove that a file was actually generated in
accordance with natural-language requirements, and cannot distinguish a
maliciously edited-and-rehashed snapshot. No credentials, API tokens, or
absolute workspace paths belong in the format.

## Plan

Given a trusted snapshot and desired manifest of the same project, ING observes
the desired workspace and walks the DAG in Kahn topological order with lexical
tie-breaking. It outputs `ing-plan/1` and a plan checksum.

- **reuse:** unchanged operational task fields, exact requirement values, source
  definitions and SHA-256 observations, all prerequisites reusable, previously
  verified task evidence, and same existing artifact SHA-256 with all explicit
  checks passed now.
- **redo:** a changed requirement/source/task definition, missing or modified
  output, a failed check, new task, or prerequisite marked redo.
- **review:** missing/unsupported source, untrusted/incomplete baseline evidence,
  inaccessible artifact, or unresolved prerequisite. Review takes precedence.
- **removed_tasks:** task IDs present only in the baseline. No artifact is deleted.
- **requirement_changes:** each task also lists the requirements whose text
  changed since the baseline, as `{id, before, after}`. `before` is `null`
  for a requirement that was not in the baseline. The field is additive and
  the format stays `ing-plan/1`, but it is part of the plan body, so a plan
  saved by an older version will not match a recomputed one: `check-plan`
  reports it as different and asks for a fresh plan.

Result ordering is deterministic for identical manifest and file bytes. The
planner does not run anything. Under complete declared dependencies, the
dependency-propagation component is minimal with respect to the declared roots
of detected change: a node outside their descendant closure is not invalidated
merely because unrelated work changed. Conservative evidence decisions can
invalidate additional nodes. Actual semantic minimality and completeness of a
user-authored graph are not claimed.

## Output and trust

CLI exit codes: 0 valid/all reusable, 2 malformed input or I/O failure,
3 redo or removed tasks, 4 unresolved review or unverified snapshot.
No automatic external side effects or arbitrary code execution.
See SECURITY.md for assumptions. No claim of universal workflow portability,
cryptographic identity, or general natural-language reasoning.
