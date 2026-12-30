---
name: change
description: Takes a change to software from the request to a checked pull request. Use whenever someone asks to build, fix, remove, upgrade or configure something, to plan one, to carry on with one, to check a finished change, or where changes stand. Not for questions or investigations that change nothing.
---

# Change

A change goes through ten phases, and each saves proof before the next can start:

**Request → Understand → Plan → Build → Test → Review → Classify → Hand over** → Release → Monitor. The last two aren't built yet.

Each phase has a Steno tool. How you do the work is up to you. If a gate or a tool stops you, do what it asks. Never look for a way around it. Whenever you stop for the person, set `needs_you` with `status`.

## 1. Request: `request`

Save what they asked, in their own words, before you look into it. Tell them in a line what you understood, so a misunderstanding shows early. If the tool lists changes that already wait for them, say so first.

## 2. Understand: `understand`

Look before you ask: the code, who else uses what you'd change, and what Steno knows. `read` the `summary`, then `search` the notes and `history` one word at a time for this area, its rules, past incidents and decisions, and earlier work like this. If the repository was never copied into the history, or not lately, `sync` it. A `guess` entry can make you more careful, never less. The tool lists earlier and open work on exactly the same files. Anything that's only alike is yours to find.

- **See the problem yourself** if you can. The request may name only part of it.
- **Challenge the request** if it would break something, go against a rule or past decision, or repeat an incident. Cite where you saw it and recommend a way forward. A general "go ahead" doesn't settle a conflict the person wasn't told about. Don't invent one if there's none.
- **Ask a question only if its answer changes the result,** with your recommendation, and wait for the answer.
- **If it's big, talk it through first.** Suggest pieces that can each be tested and undone alone, and make each its own change.

## 3. Plan: `agree`

When nothing is open, ask for their yes. That prompt is the playback, so don't write it out twice. Keep it short, and fit it to the change. Start with anything only they can check. Say what they still won't be able to do afterwards, and what you're assuming. Name every file you'll change. If nobody can answer, write the plan as your reply and stop.

## 4. Build: `built`

Work on the change's branch, in the repository's own style. Build what was agreed and nothing more. Write the tests the repository would expect, and update pages the change makes wrong. Note which of Steno's own notes it makes wrong too, and correct them at hand over. Then commit and call `built`.

Stop and ask if:

- the plan turns out to be wrong, or reaches something you didn't name
- it needs a new library, or access to data it doesn't have
- a step can't be undone
- you'd have to weaken a test or a check. Changing an expected answer the plan already names is fine

If the answer changes the plan, call `agree` again. Mention other problems you notice, and leave them.

## 5. Test: `tested`

Run every check that `built` named, the way it says, with nothing uncommitted. When it asks for a step that starts with `break`, really try: bad input, limits, the same thing twice, a failure halfway, the wrong person. If a check can't run, say why. It's shown to the person, never skipped quietly.

## 6. Review and 7. Classify: the `checker` agent

Start it straight away. Give it the repository's path and the branch. **Don't explain or defend your work,** so it judges for itself. If you can't start it, stop, set `needs_you` and say so. Your own review doesn't count. When it passes, the rules rate the change.

If a test or the review fails, fix the cause, keep the test that showed it, commit, and start again from `built`. After three failures, the person decides how to go on.

**Only asked to check a change?** Start the checker, report what it found, and leave the branch alone.

## 8. Hand over: `hand_over`

Push the branch and open the pull request, following the repository's template. Start it with a note that takes a minute to read: what changed and why, how it was proven, any check that couldn't run, flaws the checker let pass, what's untested and how confident that leaves you, how to undo it, and where to look. If confidence is low, what's untested comes first.

Then tell the person in a few lines, with the link. **They merge, never you.** Ask one question: what did they decide, and did it need a low, medium or high look? Don't mention Steno's rating before they answer. Save it with `hand_over`, then show them how it compares.

If they send it back, go to step 4. When something went wrong because of an earlier change, `remember` the incident, with its area. Do the same with a decision someone would later ask about. Correct every note the change made wrong with `record`, and the area map with `remember`. They're guesses again until the person confirms them. If the change isn't merged, leave the notes alone.

## Where things stand

If the person asks, `status` lists every open change. If you show a checklist in this session, use the phases and update it as they change.

Never put passwords, keys or personal data in anything you save.
