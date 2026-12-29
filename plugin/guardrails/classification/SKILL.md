---
name: classification
description: Suggest whether a finished change is low or high risk, and how deep a look it needs. Use last, after checks, tests and reviews. The suggestion stays hidden until the person has made their own call.
---

# Classification

One question: does a person need to look at this change, and how deep?

This is a suggestion only. **It never merges anything, and a person merges every change in this version.**

| Result | What the person does |
|---|---|
| Low risk | Nothing, once this is trusted to merge. For now they still merge it |
| High risk, quick look | Read the short note and the proof, and make sure it looks right |
| High risk, deep look | Skim the change, then check the tests, the proof, and missing edge cases. Not every line |

## Steps

1. Check that sections 1 to 6 of the change record are filled in, and that the last round in section 4 passed on the newest commit. If not, go back to the skill for the missing step: `planning`, `implementation`, or `verification`.
2. Start the `classifier` agent with the path of the record and the full commit id. It saves its suggestion without telling you what it is. **Don't open the hidden file, and don't guess the result aloud.**
3. Give the person a short catch-up: the goal, what changed, the proof, and any open risks. If a risk is waiting for sign-off, ask about it here. Then ask for their own call, low, quick look, or deep look, and a one-line reason. **Stop and wait for the answer.**
4. Save their call, which also shows the suggestion:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/guardrails/classification/decide.py" reveal --record <record> --commit <commit> --call low|quick|deep --by "<name>" --why "<reason>"
   ```

5. Show both. If they disagree, neither is right by default: what the change actually affects settles it. Ask the person to mark the suggestion right or wrong, and add that under "Later events" with the reason.
6. If the suggestion was wrong, propose a fix to the area's entry or to these rules. A person approves it.

Never make the call for the person.

The change ends here for now, and the person merges it. If they want something fixed instead, save their call on this commit first (step 4), then go to the `implementation` skill. Any new commit is verified again from the start, then judged again from step 2. The script keeps the earlier answers and adds the new ones below them.

## The rules

`decide.py` holds the rules, so the same facts always give the same answer. The first match wins for each part of the change, and the deepest part decides.

1. On the low-risk list and proven to be that kind: low.
2. Database, stored data, or anything outsiders rely on: deep, and a person signs off.
3. Area not on the map: deep.
4. Serious worst case, serious impact, or a mistake that could go unnoticed: deep.
5. Area a person confirmed as limited harm, noticed quickly, with a fallback: quick.
6. Anything else: deep.

Fixed answers, ahead of rules 3 to 6: infrastructure, deploy settings, alerts, logging, and new libraries are deep. A version update is quick only if the release was read, its impact worked out, and the main flow run in a test environment. A change to the classifier or the map of areas is always deep, and so is a test edit that may loosen a check.

A wide or unclear impact, or one beyond the plan, means deep even in a safe area. An open risk is never low.

**The low-risk list** starts small: comments and formatting, new tests, test edits that loosen nothing, and refactors proven identical. Only a person adds to it or takes from it.
