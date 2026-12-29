---
name: audit-trail
description: Start or update the change record, the one file that shows what a change was for, how it was proven, and who decided. Use when a change starts and after each step.
---

# Audit trail

Every change has one record, so anyone can see later what was done and why.

## Start one

Copy [change-record.md](change-record.md) into the organization folder, at `$STENO_ORG_DIR/history/changes/<date>-<slug>.md`. If the change belongs to a project, use `history/projects/<project>/changes/` instead. If `STENO_ORG_DIR` isn't set, stop and say so. Never save a record in this repository.

## Fill it in

| Section | Filled by |
|---|---|
| 1. Request, 2. Plan | Planning |
| 3. Context used | Every step |
| 4. Checks run, 5. Reviews, 6. Accepted risks | Verification |
| 7. Classification, 8. Person's decision | Classification |

- **Fill only your own sections.** Replace the "Not filled in yet" line and keep the headings as they are.
- **Write what was run and seen,** not that it worked.
- **Cite the context behind a decision:** the entry, when a person last confirmed it, and what you looked for but couldn't find.
- **Never rewrite a filled section.** Add a dated line under "Later events".
- **Record key decisions only when they matter,** such as a big feature or fix. A small refactor needs none.
- **Link the agent conversation, don't copy it.** Point to files and lines instead of pasting code.
- **No personal data, passwords, or keys.**

These are plain files, so nothing stops someone from editing one. Locked storage comes later.
