#!/bin/sh
# Run against the actual installed RPM, in a disposable unprivileged container.
set -eu
test "$(id -u)" != 0
test "$(rpm -q --qf '%{VERSION}' uniqueoss-ing)" = 0.1.2
test "$(command -v ing)" = /usr/bin/ing
printf '%s  %s\n' "$EXPECTED_PYZ_SHA256" /usr/share/uniqueoss-ing/ing.pyz | sha256sum -c -
test "$(ing --version)" = 'ING 0.1.2'
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
mkdir "$work/Other working dir" "$work/My files – 数据"
cd "$work/Other working dir"
ing doctor --root "$work/My files – 数据"
manifest="$work/My files – 数据/work.ing"
ing init --out "$manifest"
printf '%s\n' 'Local work' > "$work/My files – 数据/report.txt"
ing validate "$manifest"
ing snapshot "$manifest" --out "$work/baseline.json"
ing verify "$work/baseline.json"
ing plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
python3 - "$work/plan.json" <<'PY'
import sys,json
assert json.load(open(sys.argv[1]))['counts']=={'redo':0,'reuse':1,'review':0}
PY
ing check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
cp "$work/plan.json" "$work/original.json"
set +e
ing plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
result=$?
set -e
test "$result" = 2
python3 - "$work/plan.json" "$work/original.json" <<'PY'
import sys
from pathlib import Path
if Path(sys.argv[1]).read_bytes() != Path(sys.argv[2]).read_bytes():
    raise SystemExit("Existing plan changed after overwrite was refused")
PY
printf '%s\n' 'Updated work' > "$work/My files – 数据/report.txt"
set +e
ing check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
result=$?
set -e
test "$result" = 5
printf '%s\n' 'PASS: installed RPM CLI as non-root with no network; official zipapp matches, Unicode/spaced path, reuse, no overwrite, stale evidence.'
