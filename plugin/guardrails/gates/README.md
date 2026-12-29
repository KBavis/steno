# Gates

Checks that run before each tool call and hold a change to its order, in every permission mode. **They stop ordinary mistakes, not an agent that works around them.**

| Gate | What it holds |
|---|---|
| **Agree** | No edits or commits on a branch until the person says yes to that change. Claude Code asks them, even when other prompts are turned off. If nobody can answer, the answer is no |
| **Pull request** | None until the checker agent has passed the newest commit, with a saved test run of exactly that commit. New commits need a new check before they're pushed to an open pull request |
| **Always covered** | Every check has a line on privacy, security, reliability, performance, and what couldn't be tested. If one is missing, there's no pull request |
| **Risky** | If a change turns out to be risky, the person has to agree to it as risky. It never goes back to simple |
| **Stuck** | After three failed checks in a row, work stops until the person decides |

A gate can tell that a line is there, not that it's good. [Evals](../evals/SKILL.md) test that.

## Risky files

List file patterns in `settings.md`, such as `- **risky-files:** auth/*; *.sql`. Changing one always needs a risky yes. Without the line, only the [rules](../classification/risk-rules.md) decide.

## Where it's kept

Each change has a small file in `gates/` in the organization folder, or in the repository's `.git/steno/` if there's no such folder. The tools write it, and agents can't edit it with their normal tools. The record a person reads is in `history/changes/`.

## What they can't stop

- A script or a disguised command that edits files, changes that small file, or opens a pull request.
- Files changed by a command. The change is only stopped when it's committed.
- Anyone who turns the plugin off.

For real locks, use the code host: branch protection, required checks, and a separate login for agents. [Permissions](../permissions/README.md) lists them.

## Tests

`python3 -m unittest discover plugin/guardrails/gates`
