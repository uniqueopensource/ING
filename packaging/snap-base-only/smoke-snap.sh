#!/bin/sh
# Run only inside a newly provisioned, disposable Ubuntu test VM after installing
# the REVIEWED candidate via the standard development test process. No sudo here.
set -eu
test "$(id -u)" != 0
test "$(snap run uniqueoss-ing --version)" = 'ING 0.1.2'
# An absolute path located in the ordinary non-hidden user home is intentional.
work=$(mktemp -d "$HOME/ing-snap-test.XXXXXX")
hidden=$(mktemp -d "$HOME/.ing-snap-test.XXXXXX")
trap 'rm -rf -- "$work" "$hidden"' EXIT HUP INT TERM
mkdir "$work/Other working dir" "$work/My files – 数据"
cd "$work/Other working dir"
manifest="$work/My files – 数据/work.ing"
snap run uniqueoss-ing doctor --root "$work/My files – 数据"
snap run uniqueoss-ing init --out "$manifest"
printf '%s\n' 'Local work' > "$work/My files – 数据/report.txt"
snap run uniqueoss-ing validate "$manifest"
snap run uniqueoss-ing snapshot "$manifest" --out "$work/baseline.json"
snap run uniqueoss-ing verify "$work/baseline.json"
snap run uniqueoss-ing plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
python3 - "$work/plan.json" <<'PY'
import sys, json
assert json.load(open(sys.argv[1]))['counts']=={'redo':0,'reuse':1,'review':0}
PY
snap run uniqueoss-ing check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
cp "$work/plan.json" "$work/original.json"
set +e
snap run uniqueoss-ing plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
result=$?
set -e
test "$result" = 2
python3 - "$work/plan.json" "$work/original.json" <<'PY'
from pathlib import Path
import sys
assert Path(sys.argv[1]).read_bytes()==Path(sys.argv[2]).read_bytes()
PY
printf '%s\n' 'Updated work' > "$work/My files – 数据/report.txt"
set +e
snap run uniqueoss-ing check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
result=$?
set -e
test "$result" = 5
# A synthetic hidden manifest must not be accessible through the home plug.
# The fixture is not placed in the application's own permitted snap data directory.
cp "$manifest" "$hidden/work.ing"
set +e
snap run uniqueoss-ing validate "$hidden/work.ing"
hidden_result=$?
set -e
test "$hidden_result" != 0
printf '%s\n' 'PASS: unprivileged CLI, synthetic non-hidden home files and expected hidden fixture denial (check active confinement separately).'

