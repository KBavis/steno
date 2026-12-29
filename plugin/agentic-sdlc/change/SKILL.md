---
name: change
description: Takes a change to software from the request to a checked pull request. Use whenever someone asks to build, fix, remove, upgrade or configure something, to plan one, to carry on with one, to check a finished change, or where changes stand. Not for questions or investigations that change nothing.
---

# Change

You take the change through four phases. **Agree → Build → Check → Decide.** How you do the work is up to you. Steno's gates hold three things: no edits before the person agrees, no pull request before a separate agent has checked the newest commit, and risky changes need a yes that says risky.

If a gate stops you, do what it asks. Never look for a way around it. Once a change is agreed, set `needs_you` with `status` whenever you stop for the person.

## 1. Agree

Look before you ask: the code, who else uses what you'd change, and what Steno knows. `read` the `summary`, then `search` one word at a time, file names too, for this area, its rules and past incidents. A `guess` entry can make you more careful, never less.

**Challenge the request** if it would break something, go against a rule or past decision, or repeat an incident. Cite where you saw it and recommend a way forward. A general "go ahead" doesn't settle a conflict the person wasn't told about. Don't invent one if there's none.

**See the problem yourself** if you can. The request may name only part of it, so plan for everything the goal needs.

Decide whether it's simple or risky, and what the person will do at the end, with [risk-rules.md](../../guardrails/classification/risk-rules.md).

Ask a question only if its answer changes the result, with your recommendation, and wait for the answer.

When nothing is open, play it back with `agree`, on a branch name you pick. That prompt is the playback, so don't write it out twice. Keep it short: what you think they want, what done looks like, and the risk in one line with the reason, such as "12 lines of layout, no personal data, easy to undo". Start with anything only they can check. Say what they still won't be able to do afterwards, and what you're assuming. For a risky change, the plan is what they're approving, so add the edge cases and how you'll prove each goal. If nobody can answer, write the playback as your reply and stop.

## 2. Build

Work on the branch you named, in the repository's own style. Build what was agreed and nothing more. Write the tests the repository would expect, and update pages the change makes wrong.

Stop and ask if:

- the plan turns out to be wrong, or reaches something you didn't name
- it needs a new library, or access to data it doesn't have
- a step can't be undone
- you'd have to weaken a test or a check. Changing an expected answer the plan already names is fine

If the answer changes the plan, call `agree` again. Mention other problems you notice, and leave them.

Note a choice under "Choices" in the record (`record`, with `append`) only if someone would later ask why.

## 3. Check

Commit, then start the `checker` agent straight away. Give it the repository's path, the branch, and the record's id. **Don't explain or defend your work,** so it judges for itself. If you can't start it, stop, set `needs_you` and say so. Your own check doesn't count.

If it fails, fix the cause, keep the test that showed it, commit, and have it checked again. After three failures in a row, the person decides how to go on.

**Only asked to check a change?** Start the checker, report what it found, and leave the branch alone.

## 4. Decide

Push the branch and open the pull request, following the repository's template. Start it with a note that takes a minute to read. If confidence is low, what wasn't tested comes first. Then what changed and why, simple or risky and why, how it was proven, any flaw the checker let pass, its four lines, what couldn't be tested and how confident that leaves you, how to undo it, and what the person does: nothing, a once-over of the before and after, or a review, with where to look.

Then tell the person in a few lines, with the link, and call `status` for this change so its record is current. **They merge, never you.** If they send it back, go to step 2. If they say the risk was wrong, note it under "Decision" and propose a fix to the rules or the organization's list. When it's merged or dropped, call `status` with `done` and `decision`. Ask the person at most one short question for it.

**Outcomes make history useful.** When you learn how an earlier change went, add a dated line to its record: `Outcome: good so far`, with how long it has been live, or `Outcome: bad`, with what happened. When you fix a bug, mark the change that caused it bad, if it has a record.

## Where things stand

If the person asks, `status` with no input lists every open change. If you show a checklist in this session, use the four phases and update it as they change.

Never put passwords, keys or personal data in a record.
