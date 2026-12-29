# The loop

The steps a change goes through. Each folder here is a skill.

Each one starts the next, so you only make the request:

`planning` → `implementation` → `verification` → `classification` (in `guardrails/`)

A real problem found in verification goes back to `implementation`, and then every check runs again. The change record shows how far a change has got, so a new session can carry on from it.
