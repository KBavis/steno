# First version

One small Claude Code plugin that takes a change from request to proof. **Built, but not yet proven in real use.** The details here are proposed. To try it, see [the plugin's page](../plugin/README.md).

## What's in it

| Part | What it does |
|---|---|
| **Onboard** | Sets Steno up for an organization: its private folder, its settings, and its first context |
| **Plan** | Plays the request back, challenges it, and writes a short plan with how each goal will be proven |
| **Verify** | Runs the project's checks and tests, then the four reviews, then tests each finding |
| **Classify** | Suggests low or high risk, with reasons. Nothing merges because of it |
| **Record** | Saves the proof and the reasons, and writes the one-minute note |
| **Context** | How to look things up, cite them, and add to them |

The folders are on the [Packages](./packages.md) page. The implementation and monitoring packages come after this version.

## Working on several changes

- Every pause opens with the same short catch-up: the goal, what changed since the last look, the one decision needed, and a recommendation.
- At most three changes wait for a person at once. The number is a setting.

## What waits

Automatic merges, starting with trivial changes; a screen of its own; separate logins for agents; and agents that run overnight. Finding work, deploying, and watching production stay manual at first.
