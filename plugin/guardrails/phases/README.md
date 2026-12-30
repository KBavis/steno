# Phases

The ten phases of a change, each with proof saved in the organization's database. The [gates](../gates/README.md) hold a change to them.

| Phase | Proof comes from | What it must say |
|---|---|---|
| Request | the person | what they asked for, in their words |
| Understand | the builder | what it found, with sources, and what it couldn't see |
| Plan | the person's yes | goal, done when, the plan and its files, edge cases, tests, how to undo it, and a first rating |
| Build | the builder | what was built, and any files the plan didn't name |
| Test | a script | every check with its outcome, including those that couldn't run |
| Review | the reviewer | a line on each of six topics, what's untested, and how confident it is |
| Classify | a script | low, medium or high, with the reasons |
| Hand over | the person | their decision and why, and how closely they think it needed looking at |
| Release, Monitor | | not built yet |

- **No phase can be skipped.** Going back is always allowed, and everything after it is then done again.
- **From Build on, proof counts only for the exact commits it was saved for.** One new commit, and they're all needed again.
- **A failed Test or Review, or a change the person sends back, returns to Build.**
- **Saved proof is never changed or deleted.** A correction is added after it.
- It checks that proof is there and complete, not that it's right.
