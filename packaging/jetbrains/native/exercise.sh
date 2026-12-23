#!/usr/bin/env bash
set -euo pipefail
root="$RUNNER_TEMP/ing-native"
evidence="$root/evidence"
export LC_ALL=C.UTF-8
launcher="$root/ide/bin/idea.sh"
test -x "$launcher"
test -n "${DISPLAY:-}"
test -n "${XAUTHORITY:-}"
# The workflow must run in a separate network namespace and use only Xvfb.
test -n "${HOST_NET_NS:-}"
test "$(readlink /proc/self/ns/net)" != "$HOST_NET_NS"
# No repository token, user HOME, or IDE settings travel into the IDE process.
launch() {
  exec setsid env -i HOME="$root/home" XDG_CONFIG_HOME="$root/home/config" \
    XDG_CACHE_HOME="$root/home/cache" XDG_DATA_HOME="$root/home/data" \
    PATH=/usr/bin:/bin LANG=C.UTF-8 DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" \
    IDEA_PROPERTIES="$root/idea.properties" "$launcher" "$@"
}
snapshot() {
  java -cp "$root" ScreenProbe "$1" "$evidence/$2.png"
  tesseract "$evidence/$2.png" "$evidence/$2" --psm 11 2>/dev/null
}
wait_editor() {
  local name="$1" expected="$2"
  for n in $(seq 1 30); do
    snapshot capture "waiting-$name"
    if grep -Fqi "$name" "$evidence/waiting-$name.txt" \
       && grep -Eiq "$expected" "$evidence/waiting-$name.txt"; then
      return 0
    fi
    # No agreement clicks, account activation, or license/consent bypass.
    sleep 4
  done
  printf 'Native editor or schema label unavailable; see screenshots.\n' >&2
  return 1
}
before=$(sha256sum "$root/project/"*)
pid=''
cleanup() {
  if [[ -n "$pid" ]]; then kill -- "-$pid" 2>/dev/null || true; fi
}
trap cleanup EXIT
launch --line 1 --column 3 "$root/project/completion.ing" >"$root/launcher.log" 2>&1 &
pid=$!
wait_editor completion.ing 'ING[[:space:]]+1[[:space:]]+Manifest'
snapshot capture schema-association
snapshot completion schema-completion
for expected in format project requirements sources tasks; do
  grep -Eiq "\\b$expected\\b" "$evidence/schema-completion.txt"
done
# Open another explicit synthetic file using the same isolated IDE profile.
# A launcher that cannot deliver the file within the time limit fails closed.
timeout 45s bash -c 'env -i HOME="$1/home" XDG_CONFIG_HOME="$1/home/config" XDG_CACHE_HOME="$1/home/cache" XDG_DATA_HOME="$1/home/data" PATH=/usr/bin:/bin LANG=C.UTF-8 DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" IDEA_PROPERTIES="$1/idea.properties" "$1/ide/bin/idea.sh" --line 1 --column 12 "$1/project/invalid.ing"' _ "$root"
wait_editor invalid.ing 'ING[[:space:]]+1[[:space:]]+Manifest'
snapshot error schema-error
grep -Eiq 'incompatible[[:space:]]+types|incorrect[[:space:]]+type|expected[[:space:]]+string|string[[:space:]]+expected|required:[[:space:]]*string' "$evidence/schema-error.txt"
timeout 45s bash -c 'env -i HOME="$1/home" XDG_CONFIG_HOME="$1/home/config" XDG_CACHE_HOME="$1/home/cache" XDG_DATA_HOME="$1/home/data" PATH=/usr/bin:/bin LANG=C.UTF-8 DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" IDEA_PROPERTIES="$1/idea.properties" "$1/ide/bin/idea.sh" "$1/project/ordinary.json"' _ "$root"
wait_editor ordinary.json 'No[[:space:]]+JSON[[:space:]]+schema'
snapshot capture ordinary-json
! grep -Eiq 'ING[[:space:]]+1[[:space:]]+Manifest' "$evidence/ordinary-json.txt"
test "$before" = "$(sha256sum "$root/project/"*)"
printf 'Visible OCR assertions passed on isolated synthetic IDE session. Review screenshots before recording GUI qualification.\n' > "$evidence/result.txt"
