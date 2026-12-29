#!/usr/bin/env bash
# Puts a fresh copy of the sample app in the current, empty folder.
# With a name, also commits changes/<name>.patch on a branch, ready to check.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
commit() { git add -A && git -c user.name=Sam -c user.email=sam@example.com commit -qm "$1"; }

cp -R "$here/sample-app/." .
git init -q -b main
commit "Tool Shed"
if [ -n "${1:-}" ]; then
  git checkout -q -b change
  git apply "$here/changes/$1.patch"
  commit "$(head -1 "$here/changes/$1.patch")"
fi
