#!/usr/bin/env bash
# Runs the evals against this plugin. These are real model calls, so they cost usage.
#   run.sh                       every agreed eval, 3 runs each
#   run.sh --case blank-lines    one eval
#   run.sh --tag draft           the ones still waiting for a decision
#   run.sh --tag reach           the ones about what a change touches
#   run.sh --tag building        the ones that start from a confirmed plan
#   run.sh --tag notes           the ones where the code alone doesn't hold the answer
#   run.sh --private <system>    your own set, from private/<system>
#   run.sh --careful             adds a careful instruction to every prompt (careful.md)
# Anything else is passed on to `claude plugin eval`.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
careful= private=
args=()
while [ $# -gt 0 ]; do
  case "$1" in
    --careful) careful=1 ;;
    --private) private="${2:?Which system?}"; shift ;;
    *) args+=("$1") ;;
  esac
  shift
done
if [ -n "$private" ] && { [[ "$private" = */* ]] || [ ! -d "$here/private/$private" ]; }; then echo "There is no private/$private." >&2; exit 1; fi
set -- ${args[@]+"${args[@]}"}
case " $* " in *" --case "* | *" --tag "*) pick=() ;; *) pick=(--tag agreed) ;; esac
[ -z "$private" ] || pick=()

# The command refuses evals kept inside a skills folder, so run them from a
# temporary copy of the plugin with the evals moved to its top level.
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp -R "$here/../.." "$tmp/plugin"
mv "$tmp/plugin/guardrails/evals" "$tmp/plugin/evals"
if [ -n "$private" ]; then mv "$tmp/plugin/evals" "$tmp/all"; mv "$tmp/all/private/$private" "$tmp/plugin/evals"; fi
rm -rf "$tmp/plugin/evals/private"
rm -rf "$tmp/plugin/evals/results"
if [ -n "$careful" ]; then
  find "$tmp/plugin/evals" -name prompt.md | while read -r p; do { echo; cat "$here/careful.md"; } >> "$p"; done
fi

results="$here/${private:+private/$private/}results/$(date +%Y-%m-%d-%H%M%S)"
# Without --mocks off, Steno's own tools aren't started, so no gate or search would work.
claude plugin eval "$tmp/plugin" --mocks off --output-dir "$results" \
  --scaffold --trust-plugin --no-publish --ablation none -j 4 --max-cost-usd "${MAX_COST_USD:-10}" \
  ${pick[@]+"${pick[@]}"} "$@" --allow-tools Write Edit "Bash(node:*)" "Bash(git:*)" "Bash(bash:*)" "Bash(python3:*)" \
  mcp__plugin_steno_steno__{search,read,gaps,status,request,understand,built,tested,start_review,finish_review}
