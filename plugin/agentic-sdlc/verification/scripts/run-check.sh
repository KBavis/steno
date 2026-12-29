#!/usr/bin/env bash
# Runs one check and saves exactly what happened, so the proof isn't an agent's summary.
# Usage: run-check.sh <evidence-folder> <step-name> -- <command> [args...]
# Run it from the repository being checked. Exits with the command's own exit code.
set -uo pipefail

if [ $# -lt 4 ] || [ "$3" != "--" ]; then
  echo "usage: run-check.sh <evidence-folder> <step-name> -- <command> [args...]" >&2
  exit 64
fi
folder=$1 step=$2
shift 3
case $step in *[!A-Za-z0-9._-]* | .*) echo "step name: letters, digits, . _ - only" >&2; exit 64 ;; esac

mkdir -p "$folder" || exit 73
# A repeat gets a new file, so an earlier result is never overwritten.
file=$folder/$step.log n=2
while ! (set -o noclobber; : >"$file") 2>/dev/null; do
  [ -e "$file" ] || { echo "can't write to $folder" >&2; exit 73; }
  file=$folder/$step.$n.log
  n=$((n + 1))
done

if ! commit=$(git rev-parse HEAD 2>/dev/null); then
  commit="not a git repository"
elif [ -n "$(git status --porcelain)" ]; then
  commit="$commit, plus uncommitted changes"
fi

{
  printf 'command:'; printf ' %q' "$@"; echo
  echo "commit:  $commit"
  echo "started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "--- output"
} >>"$file"

"$@" 2>&1 | tee -a "$file"
code=${PIPESTATUS[0]}

{
  echo "--- end"
  echo "finished: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "exit code: $code"
} >>"$file"
chmod a-w "$file"
echo "saved: $file (exit code $code)"
exit "$code"
