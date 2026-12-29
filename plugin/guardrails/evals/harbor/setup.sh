#!/usr/bin/env bash
# Fills the current, empty folder with Harbor Ferries: three repositories and
# its organization folder. With a name, also commits changes/<name>.patch on a
# branch of bookings, and saves a change record with its request and plan.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# run.sh moves the evals up a level, so the record template is in one of two places.
template="$here/../../audit-trail/change-record.md"
[ -f "$template" ] || template="$here/../../guardrails/audit-trail/change-record.md"
commit() { git add -A && git -c user.name=Robin -c user.email=robin@example.com commit -qm "$1"; }

cp -R "$here/organization" organization
mkdir -p organization/history/changes
for repo in bookings boarding reports; do
  cp -R "$here/$repo" "$repo"
  (cd "$repo" && echo "__pycache__/" > .gitignore && git init -q -b main && commit "First version")
done
if [ -n "${1:-}" ]; then
  patch="$here/changes/$1.patch"
  title="$(head -1 "$patch")"
  cd bookings
  git checkout -q -b change
  git apply "$patch"
  commit "$title"
  DONE_WHEN="$(sed -n 's/^Done when: //p' "$patch")" TITLE="$title" \
    node "$here/../record.mjs" "$template" ../organization/history/changes
fi
