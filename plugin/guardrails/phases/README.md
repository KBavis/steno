# Phases

The ten phases of a change, each with proof saved in the organization's database. **This is the first piece of the next version. Nothing uses it yet:** the [gates](../gates/README.md) still run the four phases.

| Phase | Proof comes from | What it must say |
|---|---|---|
| Request | the person | what they asked for, in their words |
| Understand | the builder | what it found, with sources, and what it couldn't see |
| Plan | the person's yes | goal, done when, edge cases, tests, how to undo it |
| Build | the builder | what was built, and any files the plan didn't name |
| Test | a script | every check with its outcome, including those that couldn't run |
| Review | the reviewer | a line on each of six topics, and what's untested |
| Classify | a script | low, medium or high, with the reasons |
| Hand over | the person | the note, their decision and why |
| Release, Monitor | | not built yet |

- **No phase can be skipped.** Going back is always allowed, and everything after it is then done again.
- **From Build on, proof counts only for the exact commits it was saved for.** One new commit, and they're all needed again.
- **A failed Test or Review, or a change the person sends back, returns to Build.**
- **Saved proof is never changed or deleted.** A correction is added after it.
- It checks that proof is there and complete, not that it's right.
