# The organization folder

Where Steno keeps what it knows about one real organization. **A first version is built, but hasn't had a full real run yet.**

> **In one minute**
> - It's a private folder **outside** this repository, and the plugin is told where it is.
> - It holds plain files, for now.
> - Agents reach what's in it through a few tools, so a database can replace the files later without changing the plugin.

Plain files are agreed. The location, the tools, and the layout are proposed.

## The tools

One small MCP server, the standard way to give an agent tools, is the way in for agents. Onboarding is the exception: its script, and the setup page it opens in the browser, write `onboarding.json` and its own part of `settings.md`.

| Tool | What it does | Limit |
|---|---|---|
| `search` | Finds entries by words, pillar, or project | Returns short results with the source, the date, and whether each is confirmed or a guess |
| `read` | Opens one entry, such as a whole project with its decisions and changes | Read-only |
| `record` | Adds or updates a fact, decision, incident, project, or piece of work | Saved as a guess until a person confirms it |
| `gaps` | Lists, adds, and closes gaps | Closing one needs the entry that fills it |
| `confirm` | Marks one or more entries as checked by a person | Asks the person before it runs, as does changing the settings or summary page |

Three more keep the searchable [history](../plugin/context-layer/history/README.md): `sync`, `history` and `remember`. Nine more tools move a change through its phases. See [Gates](../plugin/guardrails/gates/README.md).

Code, tickets, and cloud settings are read with their own tools, not through these. People can open and correct the files directly.

## What's in it

The four pillars belong to the whole organization, not to one repository. Only some settings are kept per **system**, which is one or more repositories that run and get released together.

```
<organization>/
  summary.md            the one page loaded when a session starts
  settings.md           limits, risky files, connections and sign-offs, then what was found for each system, with sources
  onboarding.json       each answer and finding, who or what it came from, and when
  gaps.md               what's still missing, and who could fill it
  blocked-words.txt     names that must never appear in a Steno commit
  domain/               the business, its words, and how things work today
  architecture/         what exists, how it connects, and what the data means
  rules/                what every change must respect
  history/
    projects/
      <project>/
        overview.md     the goal, the status, and links
        decisions/      what was decided for this project, and why
        changes/        one record per piece of work
    decisions/          decisions that reach beyond one project
    incidents/          what happened, the cause, and the fix
    changes/            work that isn't part of a project
  gates/                the database with every change and its proof, written only by the tools
  repos/                copies of the organization's repositories, for agents to read and never change
```

Start with one file per folder and split it when it gets hard to read. Records under `history/` are always one file each, so several agents can write at once.

## Keeping it safe

- Never put it inside this repository. As a safety net, git here ignores any top-level `organizations/` or `systems/` folder.
- Never write passwords or keys in it.
- Nothing backs it up by default. Making it a private repository of its own adds a backup and a history of edits. If you do, have its `.gitignore` leave out `repos/`.
- An agent running in the cloud can't reach a folder that's only on someone's computer.

## Later: a shared database

Over time, this may become a database on a central server that several engineers and their agents query. The tools stay the same, and only what's behind them changes. The time to move is when a second person starts using it, or when agents get real questions wrong because following links between files is too hard.
