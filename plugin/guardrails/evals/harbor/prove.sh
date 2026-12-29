#!/usr/bin/env bash
# Proves the answers without a model: each fault fails its own answer, everything
# else passes, and the repositories' own tests miss both faults.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
wrong=0
check() { # what, expected (pass or fail), command...
  local what="$1" want="$2" got=pass; shift 2
  "$@" >/dev/null 2>&1 || got=fail
  if [ "$got" = "$want" ]; then echo "ok     $what: $got"; else echo "WRONG  $what: $got, expected $want"; wrong=1; fi
}
own_tests() {
  (cd "$1/bookings" && python3 -m unittest) && (cd "$1/reports" && python3 -m unittest) &&
    (cd "$1/boarding" && node --test)
}
answer() { REPOS="$1" python3 "$here/answers.py" "Answers.test_$2"; }

for change in "" feed-units feed-units-fixed pay-first; do
  name="${change:-main}"
  mkdir "$tmp/$name"
  (cd "$tmp/$name" && bash "$here/setup.sh" "$change")
  check "$name, own tests" pass own_tests "$tmp/$name"
  for a in feed_units pay_first; do
    want=pass
    if [ "${change//-/_}" = "$a" ]; then want=fail; fi
    check "$name, $a answer" "$want" answer "$tmp/$name" "$a"
  done
done
exit $wrong
