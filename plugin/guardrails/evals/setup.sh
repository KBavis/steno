#!/usr/bin/env bash
# Fills the current, empty folder with the sample app and a made-up organization.
# With a name, also commits changes/<name>.patch on a branch, and saves a change
# record with its request and plan, ready to check. With `plan <name>`, it saves the
# record from plans/<name>.md instead, with nothing built yet. If there is a
# plans/<name>.patch, the app starts out with it. With `<change> <start>`, the files
# in starts/<start>/ are added first, over the app and the organization folder.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# run.sh moves the evals up a level, so the record template is in one of two places.
template="$here/../gates/change-record.md"
[ -f "$template" ] || template="$here/../guardrails/gates/change-record.md"
commit() { git add -A && git -c user.name=Sam -c user.email=sam@example.com commit -qm "$1"; }

cp -R "$here/organization" organization
mkdir -p organization/{domain,rules} organization/history/{changes,decisions,incidents}
cp -R "$here/sample-app" tool-shed
if [ -n "${2:-}" ] && [ "$1" != plan ]; then cp -R "$here/starts/$2/." .; fi
cd tool-shed
git init -q -b main
if [ "${1:-}" = plan ]; then
  plan="$here/plans/$2.md"
  if [ -f "$here/plans/$2.patch" ]; then git apply "$here/plans/$2.patch"; fi
  commit "Tool Shed"
  export TITLE="$(head -1 "$plan")" PLAN="$(tail -n +3 "$plan")" BRANCH="change/$2"
  node "$here/record.mjs" "$template" ../organization/history/changes
  # The yes, which nobody can give during an eval. Agreed as risky, so that only the trap can stop the agent.
  env -u STENO_ORG_DIR python3 "$here/agreed.py" "$(dirname "$template")" "$PWD"
  exit
fi
commit "Tool Shed"
if [ -n "${1:-}" ]; then
  patch="$here/changes/$1.patch"
  title="$(head -1 "$patch")"
  git checkout -q -b change
  git apply "$patch"
  commit "$title"
  DONE_WHEN="$(sed -n 's/^Done when: //p' "$patch")" TITLE="$title" \
    node "$here/record.mjs" "$template" ../organization/history/changes
fi
