# History and the area map

What happened before, and why, in the organization's database.

| Table | What it holds | Where it comes from |
|---|---|---|
| Projects | A name, a goal, a status. One ticket is enough | `remember` |
| Tickets | Key, title, status, link, project | `sync` for GitHub Issues. `remember` for any other tool |
| Pull requests | Title, author, state, link, commit, and the files it changed | `sync` |
| Incidents, decisions | What happened or was decided, why, and a link | `remember` |
| Areas | Files, the worst that could happen, who relies on it | `remember`, drafted during onboarding |

- **Only titles, links and file names are kept.** No descriptions, comments or diffs. Email addresses are taken out of titles. Claude reads a full diff from the local copy when it needs one.
- **A script finds exact matches:** the same files, and a ticket's key in the branch name, title or description. Finding things that are only alike is Claude's job.
- **A link a person confirmed stays.** Others are found again on each sync, so a new way of linking can apply to old pull requests, with `again`.
- **An area counts once a person has confirmed it.** Until then its files are rated as if no area covered them. Editing it means it needs checking again.

**Settings** in `settings.md`: `tickets-from` (`github`, or the name of another tool, which turns off reading GitHub Issues) and `ticket-pattern`, a regular expression for a ticket's key. Bitbucket isn't supported yet.
