# The loop

One skill, `change`, takes a change through its ten [phases](../guardrails/phases/README.md). One main agent does the work, and one separate agent, the checker, reviews it.

A failed test or review sends the change back to Build. The phase is worked out from the saved proof, so a new session can carry on from it. The [gates](../guardrails/gates/README.md) hold the order.
