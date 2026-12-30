# First version

One small Claude Code plugin that takes a change from request to proof. **Built, but not yet proven in real use.** The details here are proposed. To try it, see [the plugin's page](../plugin/README.md).

## What's in it

| Part | What it does |
|---|---|
| **Onboard** | Sets Steno up for an organization: its private folder, its settings, and its first context |
| **Change** | One main agent takes a change through [ten phases](../plugin/guardrails/phases/README.md), from Request to Monitor. The last two do nothing yet |
| **Checker** | A separate agent proves the change works, and answers the questions that written rules rate it with |
| **Gates** | No edits before a yes, and no pull request before a passing check |
| **Record** | Saves each change's status, proof, and reasons |
| **Context** | How to look things up, cite them, and add to them |
| **Page** | On the person's own computer: the setup questions, a map of the systems, and where each change is |

The folders are on the [Packages](./packages.md) page. The monitoring package comes after this version.

One request goes through these steps on its own. It stops where a person decides: to agree at the start, when building or checking gets stuck, and at the end to merge or send back.

The version before this one had five skills and seven helper agents. It's on the `archive/first-version` branch, so the two can be compared.

## Working on several changes

- Every pause opens with the same short catch-up: the goal, what changed since the last look, the one decision needed, and a recommendation.
- When three changes already wait for a person, Claude says so before it starts another. It's a reminder, not a block. Set `waiting-limit` in the settings to change the number.

## What waits

Automatic merges, starting with trivial changes; separate logins for agents; and agents that run overnight. Finding work, deploying, and watching production stay manual at first.
