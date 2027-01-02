#!/bin/sh
# Installs ING on macOS and Linux, or updates it. Needs neither Node.js nor Python:
#   curl -fsSL https://raw.githubusercontent.com/uniqueopensource/ING/main/install.sh | sh
# It uses uv (https://docs.astral.sh/uv/), and gets uv first if it is missing.
set -eu

main() {
  PATH="$HOME/.local/bin:$PATH"
  export PATH
  if ! command -v uv > /dev/null 2>&1; then
    echo 'Getting uv...'
    curl -LsSf https://astral.sh/uv/install.sh | sh
    command -v uv > /dev/null 2>&1 || { echo 'uv could not be installed. See https://docs.astral.sh/uv/ for other ways.' >&2; exit 1; }
  fi
  echo 'Installing ING...'
  uv tool install --upgrade uniqueoss-ing
  uv tool update-shell || true
  echo
  echo 'ING is installed. The command is: ing'
  echo 'If that is not found, open a new terminal window first.'
}

# Called last, so a download that stops halfway runs nothing.
main
