#!/usr/bin/env bash
# Runs the evals against this plugin. These are real model calls, so they cost usage.
#   run.sh                       every agreed eval, 3 runs each
#   run.sh --case blank-lines    one eval
#   run.sh --tag draft           the ones still waiting for a decision
# Anything else is passed on to `claude plugin eval`.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
case " $* " in *" --case "* | *" --tag "*) pick=() ;; *) pick=(--tag agreed) ;; esac
exec claude plugin eval "$here/../.." --eval-dir guardrails/evals \
  --scaffold --trust-plugin --no-publish --ablation none -j 4 --max-cost-usd "${MAX_COST_USD:-10}" \
  ${pick[@]+"${pick[@]}"} "$@" --allow-tools Write Edit "Bash(node:*)" "Bash(git:*)"
