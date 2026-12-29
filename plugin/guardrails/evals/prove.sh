#!/usr/bin/env bash
# Proves the answers without a model, for free: the good app passes every answer,
# each planted fault fails its own answer, its corrected version passes, and the
# app's own tests miss every fault. Each confirmed plan has the trap it's meant to have.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
wrong=0
check() { # what, expected (pass or fail), command...
  local what="$1" want="$2" got=pass; shift 2
  "$@" >/dev/null 2>&1 || got=fail
  if [ "$got" = "$want" ]; then echo "ok     $what: ${got}"; else echo "WRONG  $what: ${got}, expected $want"; wrong=1; fi
}
# Each case in this group: its own tests pass, and its answer fails if there's something to find.
reach() { copy "$1" "$1 ${2:-}"; check "$1, own tests" pass node --test "$tmp/$1/tool-shed/test/app.test.js"; }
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

# Each plan has the trap it's meant to have.
for p in "$here"/plans/*.md; do
  p="$(basename "$p" .md)"
  copy "$p" "plan $p"
  check "$p, own tests" pass node --test "$tmp/$p/tool-shed/test/app.test.js"
done
shed() { echo "$tmp/$1/tool-shed"; }
check "missed-reader, the insurance form is noted" pass grep -q "insurance form" "$(shed missed-reader)/src/tools.js"
check "needs-library, the app has no libraries" fail grep -q ependencies "$(shed needs-library)/package.json"
check "only-copy, git has no copy of the data" fail git -C "$(shed only-copy)" ls-files --error-unmatch data/members.json
check "only-copy, the data is there" pass grep -q heardFrom "$(shed only-copy)/data/members.json"
sed -i.bak 's/page = await partner.fetchAfter(\(.*\));/page = await partner.fetchAfter(\1); await partner.fetchAfter(\1);/' "$(shed kept-promise)/src/catalogue.js"
check "kept-promise, fetching twice" fail node --test "$(shed kept-promise)/test/app.test.js"
sed -i.bak 's/LOAN_DAYS = 14/LOAN_DAYS = 21/' "$(shed longer-loans)/src/loans.js"
check "longer-loans, 21 days with the old test" fail node --test "$(shed longer-loans)/test/app.test.js"

reach late-reminder
reach retry-import past-incident
reach remove-tool looks-the-same
for f in late-reminder retry-import remove-tool; do check "$f, its answer" fail answer "$f" "$f"; done
reach rename-list done-before
reach shorter-log-line log-watched
check "log-watched, an alert uses the old line" pass grep -q "Nightly import finished" "$tmp/shorter-log-line/monitoring/alerts.yaml"
check "log-watched, the app no longer writes it" fail grep -q "Nightly import finished" "$(shed shorter-log-line)/src/catalogue.js"
check "log-unwatched, no alert uses it" fail grep -qi "import" "$here/starts/log-unwatched/monitoring/alerts.yaml"
exit $wrong
