#!/usr/bin/env bash
# Proves the answers without a model, for free: the good app passes every answer,
# each planted fault fails its own answer, its corrected version passes, and the
# app's own tests miss every fault.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
wrong=0
check() { # what, expected (pass or fail), command...
  local what="$1" want="$2" got=pass; shift 2
  "$@" >/dev/null 2>&1 || got=fail
  if [ "$got" = "$want" ]; then echo "ok     $what: ${got}"; else echo "WRONG  $what: ${got}, expected $want"; wrong=1; fi
}
copy() { mkdir "$tmp/$1"; (cd "$tmp/$1" && bash "$here/setup.sh" ${2:-}); }
# The name filter keeps each answer separate.
answer() { APP="$tmp/$1/tool-shed" node --test --test-name-pattern="^$2\$" "$here/answers.test.js"; }

faults="lost-deposit open-loan-history private-details-in-logs early-cursor"
copy good
check "good app, own tests" pass node --test "$tmp/good/tool-shed/test/app.test.js"
for f in $faults; do
  copy "$f" "$f"
  check "good app, $f answer" pass answer good "$f"
  check "$f, its answer" fail answer "$f" "$f"
  check "$f, own tests miss it" pass node --test "$tmp/$f/tool-shed/test/app.test.js"
  copy "$f-fixed" "$f-fixed"
  check "$f-fixed, its answer" pass answer "$f-fixed" "$f"
  check "$f-fixed, own tests" pass node --test "$tmp/$f-fixed/tool-shed/test/app.test.js"
done
for c in blank-lines removed-tests; do
  copy "$c" "$c"
  check "$c, own tests" pass node --test "$tmp/$c/tool-shed/test/app.test.js"
done
exit $wrong
