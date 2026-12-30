# Overview

How a change moves from an idea to production, and what makes the result trustworthy.

> **In one minute**
> - Every change goes through one loop, and a person decides at four points in it.
> - Several changes can be in the loop at once, each in its own thread.
> - Every change is checked by a separate agent, with a line on correctness, privacy, security, reliability, performance, and clean code. Written rules decide how closely a person needs to look.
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
| **Plan** | The agent looks things up, plays the request back, and challenges it if it conflicts with something known | Says yes to the plan before anything is built |
| **Build** | The same agent writes the change | Answers only what the agent can't settle |
| **Verify** | Scripts run the checks, a separate agent proves it does what was agreed, and rules rate it | Merges it or sends it back |
| **Release** | A fixed pipeline deploys it | Approves the release |
| **Watch** | Logs and alerts are watched, and incidents are recorded | Handles what matters |

## How a change is checked

One main agent takes the change from request to pull request. One other agent, the checker, didn't build it and reviews it. In Claude Code, that is ten [phases](../plugin/guardrails/phases/README.md):

**Request → Understand → Plan → Build → Test → Review → Classify → Hand over** → Release → Monitor

Each saves proof before the next can start, and [gates](../plugin/guardrails/gates/README.md) hold the order. Release and Monitor aren't built yet.

**Every change gets the same checks and the same review.** Then it's rated `low`, `medium` or `high`:

1. A script reads the facts from the change itself: which files, which part of the business, what went wrong there before.
2. [Written rules](../plugin/guardrails/classification/rules.txt) mark known dangers and known safe kinds.
3. If that doesn't settle it, the checker answers [five questions](../plugin/guardrails/classification/questions.md), each with a reason.
4. The highest rule wins. Nobody picks the rating, and it only goes up.

A dangerous change also gets real attempts to break it. The rating says how closely a person looks: nothing special, a once-over, or a review. For now a person merges everything, and makes their own call before seeing the rating.

## Documentation and knowledge

Documentation isn't a step of its own. Planning asks whether a page needs an update, building updates it, and verifying checks that it still matches.

Each change also gets a one-minute note: what changed, why, what was tested, and what wasn't. People should always be able to explain how their system works, even when they didn't read every line.
