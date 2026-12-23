#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
case "${1:-}" in
  --installed)
    ing=/usr/bin/ing
    pyz=/usr/share/uniqueoss-ing/ing.pyz
    test "$(dpkg-query -W -f='${Version}' uniqueoss-ing)" = '0.1.2-1'
    ;;
  "")
    dpkg-deb -x "$here/uniqueoss-ing_0.1.2-1_all.deb" "$work/extract"
    ing="$work/extract/usr/bin/ing"
    pyz="$work/extract/usr/share/uniqueoss-ing/ing.pyz"
    ;;
  *) echo "Usage: $0 [--installed]" >&2; exit 2 ;;
esac
printf '%s  %s\n' d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c "$here/ING-Portable.zip" | sha256sum -c -
unzip -p "$here/ING-Portable.zip" ing.pyz | cmp - "$pyz"
mkdir "$work/Other working dir" "$work/My files – 数据"
cd "$work/Other working dir"
test "$("$ing" --version)" = 'ING 0.1.2'
"$ing" doctor --root "$work/My files – 数据"
manifest="$work/My files – 数据/work.ing"
"$ing" init --out "$manifest"
printf '%s\n' 'Local work' > "$work/My files – 数据/report.txt"
"$ing" validate "$manifest"
"$ing" snapshot "$manifest" --out "$work/baseline.json"
"$ing" verify "$work/baseline.json"
"$ing" plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
python3 - "$work/plan.json" <<'PY'
import sys, json
assert json.load(open(sys.argv[1]))['counts']=={'redo':0,'reuse':1,'review':0}
PY
"$ing" check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
cp "$work/plan.json" "$work/original.json"
set +e
"$ing" plan "$work/baseline.json" "$manifest" --out "$work/plan.json" --format json
result=$?
set -e
test "$result" = 2
cmp "$work/plan.json" "$work/original.json"
printf '%s\n' 'Updated work' > "$work/My files – 数据/report.txt"
set +e
"$ing" check-plan "$work/baseline.json" "$manifest" "$work/plan.json"
result=$?
set -e
test "$result" = 5
echo 'PASS: Debian package runtime, matching zipapp, version, health, Unicode/spaced folder, manifest validation, snapshot verification, exact reuse counts, plan verification, refusal to replace, stale evidence detection'
