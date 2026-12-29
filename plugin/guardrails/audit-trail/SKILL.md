---
name: audit-trail
description: Start or update the change record, the one file that shows what a change was for, how it was proven, and who decided. Use when a change starts and after each step.
---

# Audit trail

Every change has one record, so anyone can see later what was done and why.

## Start one

Use Steno's `record` tool with `pillar: history`, `kind: change`, a short title, and a link to the request as the source. The body is everything below the header in [change-record.md](change-record.md). If the change belongs to a project, name the project too. The tool saves the record in the organization folder and returns its id and file.

If the tool isn't available, write the file as the `planning` skill describes. Never save a record in this repository.

## Fill it in

| Section | Filled by |
|---|---|
| 1. Request, 2. Plan | Planning |
| 3. Context used | Every step. Building writes here, and adds a late approval to section 2 |
| 4. Checks run, 5. Reviews, 6. Accepted risks | Verification |
| 7. Classification, 8. Person's decision | Classification |

- **Fill only your own sections,** with `record`, the id, and the section's name. Keep the headings as they are, because a script finds them.
- **Add to section 3 and "Later events"** with `append: true`, so nobody's lines are lost.
- **Write what was run and seen,** not that it worked.
- **Cite the context behind a decision:** the entry, when a person last confirmed it, and what you looked for but couldn't find.
- **Never rewrite a settled section.** A changed plan, a new round of checks, or a call on a newer commit goes below what's there. Anything else is a dated line under "Later events".
- **Record key decisions only when they matter,** such as a big feature or fix. A small refactor needs none.
- **Link the agent conversation, don't copy it.** Point to files and lines instead of pasting code.
- **No personal data, passwords, or keys.**

These are plain files, so nothing stops someone from editing one. Locked storage comes later.
