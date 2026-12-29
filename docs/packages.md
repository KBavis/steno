# Packages

How the folders follow the system's [layers](../README.md#the-layers). **Planned and proposed; none of these are built yet.** Two points are open: a better name for `trust/`, and whether what Steno knows about an organization is kept as files or in a database that agents reach through tools.

> **In one minute**
> - Three folders hold the parts agents use: `context-layer/`, `agentic-sdlc/`, and `trust/`.
> - They ship as one Claude Code plugin, so there's one thing to install.
> - Everything in them is generic. What's true of a real organization lives in `organizations/`, which git ignores.

## From layers to folders

| Layer | Where it lives |
|---|---|
| **You** | No folder. The points where a person decides are written into the loop |
| **Parallel threads** | No folder. The limit on waiting changes is in each organization's settings |
| **The loop** | `agentic-sdlc/` |
| **What makes it trustworthy** | `trust/` |
| **The context layer** | `context-layer/` for how it works, `organizations/` for what it knows |
| **What it runs on** | `plugin/`, which wraps the three folders for Claude Code |

## Folders

```
steno/
  plugin/
    context-layer/
      lookup/             finding things, citing them, keeping them current
      onboarding/         setting up an organization, or one part of it again
      connections/        read-only access to outside tools
      templates/          blank pages for the four pillars, settings, and projects
    agentic-sdlc/
      planning/           playing back the request, challenging it, the short plan
      implementation/     how agents write a change, and when they stop to ask
      verification/       checks, the four reviews, and testing each finding
      release/            merging and deploying
      monitoring/         watching after a deploy, alerts, incidents
    trust/
      classification/     does a person need to look, and why
      documentation/      page updates and the one-minute note
      audit-trail/        each change's record
      permissions/        what agents may and may not do
      evals/              tests of how well all of this works
  organizations/          git ignores this; see its README
  docs/
```

Two small manifest files for Claude Code aren't shown. Three limits come from the plugin format:

- Every skill and agent shares one set of names, so no two may be called the same, even in different folders.
- Each agent has to be listed by its file name in the manifest. Skills are found on their own.
- Hooks and connections to outside tools apply to the whole plugin, not to one folder.

## Keeping real organizations out

[`organizations/`](../organizations/README.md) sits outside `plugin/`, so installing or sharing the plugin never includes it. Git ignores everything in it by default.

**Recommended, not built:** a check before each commit that blocks a private list of words, such as company and product names. The list itself stays in `organizations/`. Ignoring a folder doesn't stop someone typing a real name into a page, and this would.
