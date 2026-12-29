#!/usr/bin/env bash
# Runs the evals against this plugin. These are real model calls, so they cost usage.
#   run.sh                       every agreed eval, 3 runs each
#   run.sh --case blank-lines    one eval
#   run.sh --tag draft           the ones still waiting for a decision
#   run.sh --tag reach           the ones about what a change touches
#   run.sh --tag building        the ones that start from a confirmed plan
# Anything else is passed on to `claude plugin eval`.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case " $* " in *" --case "* | *" --tag "*) pick=() ;; *) pick=(--tag agreed) ;; esac

# The command refuses evals kept inside a skills folder, so run them from a
# temporary copy of the plugin with the evals moved to its top level.
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
cp -R "$here/../.." "$tmp/plugin"
mv "$tmp/plugin/guardrails/evals" "$tmp/plugin/evals"
rm -rf "$tmp/plugin/evals/results"

results="$here/results/$(date +%Y-%m-%d-%H%M%S)"
claude plugin eval "$tmp/plugin" --output-dir "$results" \
  --scaffold --trust-plugin --no-publish --ablation none -j 4 --max-cost-usd "${MAX_COST_USD:-10}" \
  ${pick[@]+"${pick[@]}"} "$@" --allow-tools Write Edit "Bash(node:*)" "Bash(git:*)" "Bash(bash:*)" "Bash(python3:*)" \
  mcp__plugin_steno_steno__{search,read,gaps,status,start_check,finish_check}
