# The loop

One skill, `change`, takes a change through four phases: Agree, Build, Check, Decide. One main agent does the work, and one separate agent, the checker, tests it.

A problem the checker finds sends the change back to Build. The change record shows its phase, so a new session can carry on from it. The [gates](../guardrails/gates/README.md) hold the order.
