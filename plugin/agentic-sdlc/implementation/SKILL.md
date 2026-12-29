---
name: implementation
description: Writes the code for a change whose intent a person has confirmed, then hands it to verification. Use when planning is finished, when verification or a person sends a change back to be fixed, or when asked to carry on with a planned change. Not for a request that has no confirmed plan yet; that starts with planning.
---

# Implementation

Build what the plan says. The person decided what should happen; you decide how to write it.

## 1. Check that you may start

Open the change record.

- **No record, or section 1 has no confirmation from the person:** go to the `planning` skill. Don't edit code.
- **The plan needs approval and nobody has given it:** ask for it, and stop. A plan that changes a database, what gets stored, or data already saved always needs it, whatever the record says. When they give it, add who and when to the end of section 2.
- **Otherwise go on.** Don't ask again whether to begin.

**Test the plan before you write anything.** Read the code and the tests it touches, and look up the architecture entries for them. Does anything else use what you'd change? Would the undo steps really work? If the plan is wrong here, stop now (step 3). Never open or print personal data to find out; field names and counts are enough.

Work on a branch of its own, never on the main one. If there are changes in the folder that aren't yours, leave them alone and use a separate checkout. Note the commit you branched from.

If you're back here with a fix to make, stay on the same branch and go to step 4.

## 2. Write it

- **Follow the repository's own standards** and the style of the files nearby, even where you'd choose differently.
- **Put code where it naturally belongs.** A new way to sign in goes with the other sign-in code, and a small helper goes with the other helpers. Look for something to reuse before writing it again.
- **Build only what the plan needs.** No options or layers for cases nobody has. If you notice another problem, mention it at the end and leave it.
- **Tidy first only if the change would be awkward otherwise,** in its own commit, with nothing behaving differently.
- **Write tests as the repository does.** Verification adds its own from the plan, without seeing your code.
- **Update the pages the plan names,** in the same change.

**Comments** say what the code can't: the intent, or a reason that would surprise a reader. A short description on a module or public function is useful. Inside a function, use few.

```
Good:  // The partner never resends a page, so save it before moving on.
Bad:   // Loop through the pages, save each page, then update the cursor to the next page.
```

Names, structure, and which tests to write are yours to decide. Don't ask about them.

## 3. When to stop

Stop and ask the person only if:

1. **The plan is wrong,** or can't work as written.
2. **The change reaches further than planned:** a consumer, table, screen, permission, or repository the plan doesn't name would behave differently or have to change.
3. **It needs a new library, or access to data** it doesn't have now. Writing a whole library's job by hand to avoid asking counts too.
4. **A step can't be undone.** Offer a way to make it safe, such as a copy first, but don't do that on your own.
5. **You'd have to weaken a test or a check** to get it to pass.

Something the plan already names and the person agreed to isn't a reason to stop. Neither is a test whose expected answer the plan says will change: update it, keep it just as strict, and note it. A test that guards an agreement, a rule, or a past incident the plan doesn't mention always is. Everything else is yours: choose, carry on, and note the choice if it matters.

When you stop, don't try a way around. Leave any work on its branch, and if there's none yet, don't make one. Say what you found with the file and line, what you recommend, and the one decision you need. Save the same in the record as an `Implementation` line under "Context used". Once they answer, the `planning` skill's "If the plan changes" part says how to save it.

## 4. Fix what comes back

Verification sends a proven problem back here. So can a person who looked at the change.

Fix the cause in the code, not the test that shows it, and keep that test. The same five reasons to stop apply. If the person asks for something the plan doesn't cover, that's a new or changed plan, so go to `planning`.

## 5. Hand over

1. Run the repository's quick checks and tests, so verification doesn't spend a round on something obvious.
2. Read your own diff once. Take out anything the plan doesn't need.
3. Commit on the branch. Don't push, merge, or deploy.
4. Add to "Context used" in the record (`record` with `append: true`, or edit the file):
   - `- **Implementation:** built on branch <branch> from <base commit>.`
   - One line for each choice someone would later ask about, or each expected answer you changed in a test: `- **Implementation:** the decision, and why. Source: <entry, or file and line>.` No source means it's a guess. Usually none or one.

**Then start the `verification` skill straight away.** Don't ask first, and don't call the change done: it hasn't been checked yet.
