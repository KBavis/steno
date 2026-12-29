---
name: verification
description: Checks a finished code change before anyone decides on it. Runs the project's checks and tests, compares the change with its plan, runs four reviews (bugs, privacy, security, reliability), and proves or drops every finding. Use after building a change and before classification, or when asked to verify a change.
---

# Verification

Find out whether a change does what its plan says without breaking anything, and leave proof. You don't decide how risky the change is. Classification does that afterwards.

## Building it, or only checking it?

- **Building:** you wrote this change, or were asked to finish it. Commit and fix as described below.
- **Only checking:** someone asked you to check a change. Leave their branch exactly as it is: no commits, no fixes, no new files. Work in a separate checkout of the commit they gave you, keep new tests in the evidence folder, and offer them at the end. A new commit would mean the person judged one version and the record covers another.

If you can't tell, only check.

## Before you start

1. **Find the change record**, `history/changes/<date>-<slug>.md` or `history/projects/<project>/changes/<date>-<slug>.md`, in the folder named by `STENO_ORG_DIR`. If the variable is missing, ask where the record is. Never write records into the code repository. If the change has no record, copy the template from `${CLAUDE_PLUGIN_ROOT}/guardrails/audit-trail/change-record.md`.
2. **Read the plan** in it: the outcomes, how each will be verified, the likely impact, and how to undo it. If there is no plan, write the request as a short list of outcomes and have the person confirm it. Don't work the plan out from the code.
3. **Read `settings.md`** in the same folder for this repository's check and test commands, risky areas, limits, and `failed rounds` if set. If the commands aren't there, find them in the repository's own docs and CI files, and note that.
4. **Find the branch and its base** in the `Implementation` line under "Context used". If the change isn't committed on a branch, do that now, and note the base. When only checking, ask the person to commit it instead.
5. **For new behavior, get tests written from the plan.** Start the `plan-tester` agent with the plan, the public names it needs to call, and a separate checkout of the base version (`git worktree add --detach <temporary folder> <base>`), so it can't see the new code. When building, copy its tests into the project and commit them now, before round 1, because proof belongs to one exact commit. When only checking, save them in the evidence folder and run them from there against your separate checkout. If they only run from inside the project, copy them into that checkout. Where it says the plan is unclear, pick the safest behavior and record the choice. Stop and ask only in a risky area, or where the choice is hard to undo.
6. **Make the evidence folder** beside the record, named `<date>-<slug>.evidence/`, with a folder for each round: `round-1/`, `round-2/`.

Use only made-up data. Never use production logins or data.

## Save proof, not summaries

Run every check and test through this script:

```
bash "${CLAUDE_PLUGIN_ROOT}/agentic-sdlc/verification/scripts/run-check.sh" <evidence>/round-<n> <step-name> -- <command>
```

It saves the command, commit, time, full output, and exit code. Never edit or delete those files, including the ones from failed rounds. A check that crashes, can't run, or is skipped without a reason counts as failed.

## One round

Steps 2 and 3 can run at the same time. Finish both before deciding, so one round finds as much as it can.

**Step 1. Automatic checks.** Format, lint, types, compile, and a scan for leaked secrets: whichever the project has. List the ones it lacks. If any fail, the round fails here. Don't spend reviews on code that doesn't pass.

**Step 2. Tests and the plan.**

- Run all the existing tests. A test that fails and then passes on a second try is recorded as unreliable, not as passed. Never change or weaken an existing test to get a pass. If the plan means a test must change, record which one and why, for the person to look at.
- Run the tests written from the plan, on the base and on the change. They should fail on the base and pass on the change.
- Where a test doesn't fit, such as a setting or a version update, run the system, use it, and save what happened.
- Match every outcome in the plan to its proof. An outcome with no proof is a gap: look for another proof, and if there is none, treat it as an unproven concern (below).
- Compare what the change really touches with the plan's likely impact. Find everything that depends on the changed code. Look up the architecture entries for it, and check every consumer they name, even ones outside this repository. One the plan missed is a finding. Classification needs the answer.

**Step 3. Four reviews, on every change.** Save the diff to `round-<n>/change.diff`, then start all four at the same time:

`bugs-reviewer`, `privacy-reviewer`, `security-reviewer`, `reliability-reviewer`

Give each one only the plan, the diff's path, the repository's path, and the relevant rules, architecture entries, and past incidents from History. If you found no incidents, say you looked. Don't pass on the builder's explanation or your own opinion, so they judge for themselves. Each must return its reasoning, even for "no concerns". Send back an answer that has none.

**Step 4. Prove each finding.** Merge duplicates. A finding that a failing plan test already shows is proven, so point to that test. For each of the others, start one `finding-prover` agent. Run them one at a time, or together if each has its own checkout that can run the tests. Afterwards, check that `git status` is clean and remove the extra checkouts. Each returns one of:

| Verdict | What you do |
|---|---|
| **Proven** | The round fails |
| **Disproven** | Drop it, and keep it in the record with the reason |
| **Unproven** | Treat it as an unproven concern (below) |

A proven problem that was there before this change doesn't fail the round. Record it as existing, and tell the person so it can become separate work.

## When a round fails

1. Record the round: what failed, and the proof. **When only checking, stop here** and report it. The fix is theirs to make or ask for.
2. Go back to the `implementation` skill, which fixes it. Fix the code, not the test. Keep the prover's failing test as a permanent test in the project.
3. Commit, then start a new round **from step 1**. A fix can break something else, so nothing carries over from the last round.

**After three failed rounds, stop and ask the person** (or the number in `settings.md`). Say what keeps failing, what you tried, and what you recommend. Don't start another round until they answer. Any new commit, for any reason, also needs a new round.

## Unproven concerns

1. Try to test it first, in the test environment if there is one.
2. If that can't settle it, record it as a risk: what could go wrong, how bad, how we would notice, how to undo it, and **a plan for checking it**.
3. The person signs off on it or overrides it as not a concern. Leave their part as `waiting`. Never fill it in for them, and never count silence as a yes.

## Fill in the record

Only sections 4, 5, and 6 are yours, plus new lines in section 3. Replace each `_Not filled in yet._` line. Keep the headings exactly as they are, because a script finds the sections by them. Use `###` for headings of your own. If the `steno` tools are available, write with `record`: the change's `id`, `section` (such as `Checks run`), and `body`. For section 3, also set `append` to true. Otherwise edit the file.

- **Context used:** a line for each decision that relied on something you looked up: `- **Verification:** <the decision, and why>. Source: <entry>, last confirmed <date, or never>. Not found: <what you looked for>.` No source means it's a guess.
- **Checks run:** for each round, the commit and a table: `Step | Expected, from the plan | Observed | Evidence | Result`. Keep failed rounds, gaps, and anything not run.
  End with the impact found: `contained`, `wide`, or `unclear`, what depends on the change, and whether it goes beyond the plan.
- **Reviews:** for each of the four, the result, the reasoning, what it couldn't check, and each finding with its verdict and evidence.
- **Accepted risks:** each unproven concern as above, plus `Signed off by: waiting`. If there are none, say so.

Write the result as you go, so a stopped session loses nothing.

## Finish

Tell the person, in a few plain lines: the result, how many rounds it took, what was found and fixed, and any risk waiting for them with its checking plan. The result is one of:

- **Passed**
- **Passed, with risks waiting for sign-off**
- **Failed**, when only checking
- **Stopped, needs a person**

When only checking, say which new tests you wrote and where they are, and offer to add them.

If it passed, **start the `classification` skill straight away,** even with risks waiting: the person signs off on those in the same look. If it stopped, wait for them. Don't suggest a risk level, and don't merge.
