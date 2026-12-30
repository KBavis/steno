# Steno

Steno is a **layered system for building software with AI agents**. It covers the whole agentic software development lifecycle: how work is planned, built, checked, and recorded. The context that agents look things up in is one of its layers. It runs on Claude Code, as a small plugin.

The goal is to move much faster with agents without losing code quality, or people's understanding of their own system.

> **Status:** a first version is built, in [`plugin/`](plugin/README.md), but not yet proven in real use. Steno started as an engine that mapped Java repositories into a graph. That version is kept on the [`archive/architecture-engine`](https://github.com/KBavis/steno/tree/archive/architecture-engine) branch.

## Start

```
git clone https://github.com/KBavis/steno && cd steno
./setup.sh
```

Then open a new terminal, type `steno` in any folder, and set it up with `/steno:onboarding`. More in [the plugin's page](plugin/README.md).

## The layers

Each layer rests on the one below it.

| Layer | What it holds |
|---|---|
| **You** | A person chooses the work, confirms the intent, reviews what needs a person, and approves releases |
| **Parallel threads** | Several changes in progress at once, with a limit on how many can wait for a person |
| **The loop** | Find, plan, build, verify, release, watch |
| **What makes it trustworthy** | Gates, risk rules, the audit trail, permissions, evals |
| **The context layer** | Domain, Architecture, Rules, History |
| **What it runs on** | Claude Code and a small plugin |

## Principles

- **People decide, agents do the work.** A request is played back and confirmed before anything is built, and agents challenge a request that conflicts with what's already known.
- **Read the code directly.** Agents trace flows and dependencies from the repositories themselves. Only what code can't say is written down.
- **Look it up when it's needed.** Agents have a lot available but aren't handed all of it at once.
- **Cite it, or call it a guess.** A decision links to the exact source behind it, and an answer says what couldn't be seen.
- **Leave a record.** Each change keeps its plan, its proof, and the reasons behind its decisions.
- **Generic, always.** Nothing from any real organization is ever committed here. What Steno knows about one lives in a [private folder](docs/organization-folder.md) outside this repository.

## Documentation

| Page | Covers |
|---|---|
| [Overview](docs/README.md) | The loop, and how a change is checked |
| [The context layer](docs/context-layer.md) | The four pillars, how agents use them, and how they stay current |
| [Onboarding](docs/onboarding.md) | How Steno learns about an organization |
| [The organization folder](docs/organization-folder.md) | Where private information is kept, and the tools that reach it |
| [Packages](docs/packages.md) | How the plugin's folders follow the layers |
| [First version](docs/first-version.md) | What gets built first, and what waits |

---

## Why "Steno"

Steno is named after [Nicolas Steno](https://en.wikipedia.org/wiki/Nicolas_Steno), the 17th-century founder of stratigraphy. Steno formulated the law of superposition: rock forms in layers over time, the oldest at the bottom and the newest on top, and that history can be read back out of the layers themselves just by observing how they're stacked.

That's close to what this project does. The system is built in layers, each resting on the one below it. An organization's context also builds up that way: every change adds to its history, with the reason kept beside what changed. An agent can read back both what the software is today and how it got that way.
