# Permissions

A check that runs before each tool call and stops the ones that break the organization's limits. It covers commands, files, and MCP tools, for the main agent and its helpers, in every permission mode.

**It's a seat belt, not a security boundary.** It stops an agent's ordinary mistakes. It can't stop an agent, or anything steering one, that works around it.

## What it does

| Limit | Blocked | Asks the person first |
|---|---|---|
| Passwords and keys | Opening files such as `.env`, private keys, and cloud logins. Commands that print them | |
| Personal data | Files matching `blocked-files` | |
| Production | Commands that name anything in `production-names`. Deploy, cloud, and database commands that say "prod" | The same commands when they don't clearly name a test or local system |
| Merging | Merging, or pushing to the main branch, unless every system with that repo says `agents-may-merge: yes` | The same, when `STENO_ORG_DIR` isn't set |
| Copies in `repos/` | Anything but reading, `git fetch`, `git pull`, and `git clone` | |
| The limits themselves | | Editing `settings.md` or `onboarding.json`, and the onboarding commands that loosen a limit |

The same check runs the [gates](../gates/README.md). Everything else goes through Claude Code's normal permissions. Where nobody can answer a question, Claude Code refuses the call.

## Where the limits come from

Onboarding writes these lines to `settings.md`:

- `production-names`: exact names, separated by `;`
- `blocked-files`: file patterns, separated by `;`
- `agents-may-merge`: `yes` or `no`, for each system
- `repos`: which repos each system has

If the file is missing or can't be read, agents can't merge, and the built-in rules still apply. The free text in `never-touch` isn't enforced, because a script can't tell what it means.

If the check breaks, it asks the person. If it can't start, for example without `python3`, Claude Code blocks the call. That needs Claude Code 2.1.295 or later. Older versions let the call through.

## What it can't stop

- **Hidden commands.** It reads the text of a command. It can't see what a script, a test, or a program does once it runs, or a name put together from pieces.
- **Searches.** Searching a whole folder can show a line from a secret file that the search never named.
- **Unnamed systems.** If a login reaches production under a name that isn't listed, the command looks ordinary.
- **Personal data in ordinary places,** such as logs, tickets, or a pasted error.
- **Other tools.** For MCP tools it checks only merges and the command or SQL text they're given. It doesn't check web pages.
- **Being turned off.** Anyone who can change Claude Code's settings or this plugin can remove it.

## What has to come from logins and accounts

| Protection | Where to set it |
|---|---|
| Never reaching production | No production login, network route, or database password on the machine where agents run |
| A person approves releases | A required approval in the deploy pipeline |
| Who can merge | Branch protection on the code host, with a login for agents that can't bypass it |
| Never seeing personal data | Only made-up data in test and development |
| Never seeing keys | Keep them in a secret manager that the agent's login can't read |

Until those are in place, treat this as a reminder that works most of the time.

## Tests

`python3 -m unittest discover plugin/guardrails/permissions`. Add a case when something ordinary is blocked, or something harmful gets through.
