# Overview

How a change moves from an idea to production, and what makes the result trustworthy.

> **In one minute**
> - Every change goes through one loop, and a person decides at four points in it.
> - Several changes can be in the loop at once, each in its own thread.
> - Every change is checked by a separate agent, with a line on privacy, security, reliability, and performance. How deep it goes depends on what could go wrong.
> - Every step looks things up in the same [context layer](./context-layer.md).

```mermaid
flowchart LR
    F["<b>Find</b>"] --> P["<b>Plan</b>"] --> B["<b>Build</b>"] --> V["<b>Verify</b>"] --> R["<b>Release</b>"] --> W["<b>Watch</b>"]
    V -- "a problem" --> B
    W -- "new suggestions" --> F
    C[("<b>Context layer</b>")] -.-> F & P & B & V & R & W
```

## Onboarding

A first pass sets an organization up before the loop starts, and any single part can be run again later. Agents draft what they can find, a person fills in the rest, and what's still missing stays in one list of gaps. See [Onboarding](./onboarding.md).

## The loop

| Step | What happens | A person |
|---|---|---|
| **Find** | Work comes from the backlog, an alert, or a new idea that is explored first | Chooses the work |
| **Plan** | The agent looks things up, plays the request back, challenges it if it conflicts with something known, and says whether it's simple or risky | Says yes before anything is built. For a risky change, that covers the plan |
| **Build** | The same agent writes the change | Answers only what the agent can't settle |
| **Verify** | A separate agent proves it does what was agreed, and rates it again | Merges it, after nothing more, a once-over, or a review |
| **Release** | A fixed pipeline deploys it | Approves the release |
| **Watch** | Logs and alerts are watched, and incidents are recorded | Handles what matters |

## How a change is checked

One main agent takes the change from request to pull request. One other agent, the checker, didn't build it and tests it. In Claude Code, planning to pull request is four phases: **Agree → Build → Check → Decide**. [Gates](../plugin/guardrails/gates/README.md) enforce the order.

Every change gets two answers, from [one page of rules](../plugin/guardrails/classification/risk-rules.md):

| Question | Answers |
|---|---|
| **How deeply is it checked?** | `simple` or `risky`, by what could go wrong. Size doesn't count, reach does |
| **What does the person do?** | Nothing, a once-over of the before and after, or a review |

- **Every change:** the project's checks and tests, proof of each promised result, one read of the finished change, and one line each on privacy, security, reliability, performance, and what couldn't be tested.
- **A risky change also gets** real attempts to break it and a full look at all four.

The answers come first from the request, and again after the tests. The second time, risk only goes up.

## Documentation and knowledge

Documentation isn't a step of its own. Planning asks whether a page needs an update, building updates it, and verifying checks that it still matches.

Each change also gets a one-minute note: what changed, why, what was tested, and what wasn't. People should always be able to explain how their system works, even when they didn't read every line.
