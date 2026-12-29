# Packages

One package for each part of the work. **Planned; none of these are built yet.**

> **In one minute**
> - Each package keeps its own skills, agents, and templates together.
> - They ship as one Claude Code plugin, so there's one thing to install.
> - Packages are generic. What's true of one real system lives in `systems/`, which git ignores.

## The packages

| Package | Covers |
|---|---|
| **onboarding** | Setting Steno up on a new system |
| **context** | Looking things up, citing them, keeping them current. Holds blank templates for the four pillars |
| **planning** | Playing back the request, challenging it, and the short plan |
| **implementation** | How agents write a change, and when they stop to ask |
| **verification** | The project's checks, the four reviews, the agent that tests findings, and classification |
| **release** | The change's record and its one-minute note, then deployment later |
| **monitoring** | Watching after a deploy, alerts, and incidents |
| **evals** | Tests of how well the packages do their job |

## Folders

```
steno/
  .claude-plugin/marketplace.json     points Claude Code at plugin/
  plugin/
    .claude-plugin/plugin.json        lists where each package's skills and agents are
    onboarding/
    context/          templates/
    planning/
    implementation/
    verification/     verify/  classify/  agents/
    release/
    monitoring/
    evals/
  systems/                            git ignores this; see its README
  docs/
```

A plugin normally keeps all its skills in one folder and all its agents in another. Its manifest can point elsewhere, which is what makes one folder per package possible. Two limits come with that:

- Each agent has to be listed by its file name, so adding one means adding a line to the manifest.
- Hooks and connections to outside tools are shared by the whole plugin, not switched on per package.

## Keeping real systems out

[`systems/`](../systems/README.md) sits outside `plugin/`, so installing or sharing the plugin never includes it. Git ignores everything in it by default.

**Recommended, not built:** a check before each commit that blocks a private list of words, such as company and product names. The list itself stays in `systems/`. Ignoring a folder doesn't stop someone typing a real name into a page, and this would.
