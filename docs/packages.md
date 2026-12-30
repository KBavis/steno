# Packages

How the folders follow the system's [layers](../README.md#the-layers). **A first version is built, except `lookup/`, `connections/`, `release/`, `monitoring/`, and `documentation/`.** The names of the three main folders are agreed. What's inside each one is proposed.

> **In one minute**
> - Three folders hold the parts agents use: `context-layer/`, `agentic-sdlc/`, and `guardrails/`.
> - They ship as one Claude Code plugin, so there's one thing to install.
> - Everything in them is generic. What's true of a real organization lives in a private folder outside this repository.

## From layers to folders

| Layer | Where it lives |
|---|---|
| **You** | No folder. The points where a person decides are written into the loop |
| **Parallel threads** | No folder. The limit on waiting changes is in each organization's settings |
| **The loop** | `agentic-sdlc/` |
| **What makes it trustworthy** | `guardrails/` |
| **The context layer** | `context-layer/` for how it works, the private [organization folder](./organization-folder.md) for what it knows |
| **What it runs on** | `plugin/`, which wraps the three folders for Claude Code |

## Folders

```
steno/
  plugin/
    context-layer/
      lookup/             finding things, citing them, keeping them current
      onboarding/         setting up an organization, or one part of it again
      tools/              the tools that reach the organization folder
      database/           the database: changes and their proof, history, the area map
      history/            finding earlier and open work, and copying it from GitHub
      connections/        read-only access to outside tools
      templates/          blank pages for the four pillars, settings, and projects
    agentic-sdlc/
      change/             from request to checked pull request, and the checker agent
      release/            merging and deploying
      monitoring/         watching after a deploy, alerts, incidents
    guardrails/
      phases/             the ten phases, and the proof each one needs
      gates/              what a change can't get past, and the tools that move it along
      classification/     the written rules that rate a change
      documentation/      page updates and the one-minute note
      permissions/        what agents may and may not do
      evals/              tests of how well all of this works
    ui/                   the built page, which needs no Node
  ui/                     the page's source, in React
  docs/
```

Two small manifest files for Claude Code aren't shown. Three limits come from the plugin format:

- Every skill and agent shares one set of names, so no two may be called the same, even in different folders.
- Each agent has to be listed by its file name in the manifest. Skills are found on their own.
- Hooks and connections to outside tools apply to the whole plugin, not to one folder.

## Keeping real organizations out

The [organization folder](./organization-folder.md) is outside this repository, so installing or sharing Steno never includes it. If one is ever created here by mistake, git ignores top-level folders named `organizations/` and `systems/`.

**Recommended, not built:** a check before each commit that blocks a private list of words, such as company and product names. The list itself stays in the organization folder. Keeping a folder elsewhere doesn't stop someone typing a real name into a page, and this would.
