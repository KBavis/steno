# Private evals

Evals about your own systems, one folder for each. Git ignores everything here except this page, so cloning Steno never brings them along.

```
private/
  words.txt          words that must never be committed, one on each line
  <system>/
    <name>/          the same layout as ../cases: prompt.md, case.yaml, setup.sh, graders/
```

- **Turn on the check once in each clone:** `../check-private.sh --install`. From then on git refuses a commit that has a file from here, or uses one of your words in a file or the message. It's a safety net, not a lock: `--no-verify` skips it.
- **Run a set:** `../run.sh --private <system>`. Add `--case <name>` for one.
- **Keep a copy somewhere else.** Nothing here is backed up, and `git clean -x` deletes it.
- Use no production data or logins, not even here.
