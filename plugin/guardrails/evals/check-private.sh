#!/usr/bin/env bash
# Refuses a commit that has anything from private/ in it, or a word listed in private/words.txt.
#   check-private.sh --install    turns it on in this clone, for files and commit messages
#   check-private.sh [message]    checks what is staged, and the message file if given
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
top="$(git -C "$here" rev-parse --show-toplevel)"
place="${here#"$top"/}"

if [ "${1:-}" = --install ]; then
  hooks="$(git -C "$top" rev-parse --path-format=absolute --git-path hooks)"; mkdir -p "$hooks"
  for hook in pre-commit commit-msg; do
    if [ -e "$hooks/$hook" ] && ! grep -q check-private "$hooks/$hook"; then echo "There is already a $hook hook. Add a line that runs $place/check-private.sh to it." >&2; exit 1; fi
    # A branch from before this script has nothing to run.
    printf '#!/bin/sh\ncheck="$(git rev-parse --show-toplevel)/%s/check-private.sh"\n[ ! -f "$check" ] || exec bash "$check" "$@"\n' "$place" > "$hooks/$hook"
    chmod +x "$hooks/$hook"
  done
  echo "Turned on."; exit
fi

refuse() { echo "Not committed: $1" >&2; exit 1; }
cd "$top"
files="$(git diff --cached --name-only --diff-filter=d -- "$place/private" | grep -vxF "$place/private/README.md" || true)"
[ -z "$files" ] || refuse "these files are private. $files"

words="$here/private/words.txt"
[ -f "$words" ] || exit 0
list="$(mktemp)"; trap 'rm -f "$list"' EXIT
tr -d '\r' < "$words" | grep -v '^[[:space:]]*$' > "$list" || exit 0
# Never print the match itself: this output can end up in a shared log.
if { git diff --cached --name-only --diff-filter=d; git diff --cached --text -U0 | grep '^+' || true; } | grep -qiF -f "$list"; then refuse "a file or its name has a word from private/words.txt."; fi
if [ -n "${1:-}" ] && grep -v '^#' "$1" | grep -qiF -f "$list"; then refuse "the message has a word from private/words.txt."; fi
