# Gates

What a change can't get past, and the tools that move it along. The [phases](../phases/README.md) say what each one must prove.

**Held by code, before each tool call:**

1. No edits or commits on a branch until the person has agreed to its plan.
2. No pull request, and no push to an open one, until every phase before Hand over has proof for the newest commit.
3. A dangerous file the plan didn't name needs a new agreement: sign-in and access, the database, how it's released, or the organization's own list.
4. Only the `checker` agent can review, and it can't edit what it reviews.
5. After three failures, no more edits until the person agrees how to go on.

**Held by the tools:** every changed file outside the plan is explained, checks count only when `run-check.sh` saved them for the exact commit, a likely key in the code fails, and a change that needs extra testing isn't rated until someone has tried to break it.

| File | What it does |
|---|---|
| `change.py` | Reads one change, and says why it can't move on |
| `gate.py` | The gates, run by the [guard](../permissions/README.md) |
| `tools.py` | The nine tools |

Changes and their proof are in `gates/steno.db` in the organization's folder, or in the repository's `.git/steno` if there's none. Agents can read the saved checks but not change them.

**The rating is hidden at first.** The person makes their own call with `hand_over`, and then sees how Steno rated it. Once they trust it, `- **show-rating:** yes` in `settings.md` shows it right away.

**Settings:** `required-checks` under a system lists commands that must run on every change there, separated by `;`.

**It isn't a security boundary.** An agent that really tried could fake a yes or a saved check. Locks that hold belong outside the agent's reach: required checks on the repository, a separate login for agents, and no production logins.
