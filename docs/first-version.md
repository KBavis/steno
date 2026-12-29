# First version

One small Claude Code plugin that takes a change from request to proof. **Not built yet.** The details here are proposed.

## What's in it

| Part | What it does |
|---|---|
| **Plan** | Plays the request back, challenges it, and writes a short plan with how each goal will be proven |
| **Verify** | Runs the project's checks and tests, then the four reviews, then tests each finding |
| **Classify** | Suggests low or high risk, with reasons. Nothing merges because of it |
| **Record** | Saves the proof and the reasons, and writes the one-minute note |
| **Context** | How to look things up, cite them, and add to them |

## Planned folders

```
steno/
  .claude-plugin/marketplace.json   points Claude Code at plugin/
  plugin/
    .claude-plugin/plugin.json
    skills/       plan, verify, classify, record, context
    agents/       bugs, privacy, security, reliability, challenger
    templates/    blank settings file and the four pillars
  evals/          tests of how well the skills and agents work
  docs/
```

An organization's own context is a separate private repository, created from the templates. It holds the settings (how to run checks, risky areas, what agents must not touch), the filled-in pillars, and one record per change.

## Working on several changes

- Every pause opens with the same short catch-up: the goal, what changed since the last look, the one decision needed, and a recommendation.
- At most three changes wait for a person at once. The number is a setting.

## What waits

Automatic merges, starting with trivial changes; a screen of its own; separate logins for agents; and agents that run overnight. Find, Release, and Watch stay manual at first.
