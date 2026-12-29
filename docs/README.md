# Overview

How a change moves from an idea to production, and what makes the result trustworthy.

> **In one minute**
> - Every change goes through one loop, and a person decides at four points in it.
> - Several changes can be in the loop at once, each in its own thread.
> - Four checks run on every change: bugs, privacy, security, and reliability.
> - Every step looks things up in the same [context layer](./context-layer.md).

```mermaid
flowchart LR
    F["<b>Find</b>"] --> P["<b>Plan</b>"] --> B["<b>Build</b>"] --> V["<b>Verify</b>"] --> R["<b>Release</b>"] --> W["<b>Watch</b>"]
    V -- "a real problem" --> B
    W -- "new suggestions" --> F
    C[("<b>Context layer</b>")] -.-> F & P & B & V & R & W
```

## Onboarding

A first pass sets an organization up before the loop starts. After that, any single part can be run again, such as adding a connection, a rule, or a past project. **The phase is planned. These four steps are proposed, not agreed.**

1. **Connect** the organization's repositories, documents, and tools, with read-only access.
2. **Draft.** Agents fill in the four pillars from the code and documents, and mark what they guessed or couldn't find.
3. **Confirm.** A person fills the gaps and confirms the risky areas.
4. **Test** the context with real questions whose answers are already known, before relying on it.

**Open gaps are kept in one list:** what's missing, which part it belongs to, and who could fill it. A gap comes off once it's filled and confirmed. Onboarding doesn't have to be complete before the loop starts, as long as the gaps are written down.

The blank templates are in this repository. Everything onboarding produces goes in [`organizations/`](../organizations/README.md), which git ignores.

## The loop

| Step | What happens | A person |
|---|---|---|
| **Find** | Work comes from the backlog, an alert, or a new idea that is explored first | Chooses the work |
| **Plan** | The agent plays the request back, challenges it if it conflicts with something known, looks things up, and decides how to prove the result | Confirms the intent. Approves the full plan only when it's risky, ambiguous, or bigger than expected |
| **Build** | An agent writes the change | Answers only what the agent can't settle |
| **Verify** | The change is checked, then classified as low or high risk | Reviews high-risk changes |
| **Release** | The change merges, its record is saved, and a fixed pipeline deploys it | Approves the release |
| **Watch** | Logs and alerts are watched, and incidents are recorded | Handles what matters |

## How a change is checked

1. **The project's own checks and tests run.**
2. **Four reviews run every time:** bugs, privacy, security, and reliability. Each reports what it found, or "no concerns" with the reason.
3. **A separate agent tries to prove or disprove each finding.** What can't be proven goes to a person as a risk to accept or not.
4. **Classification runs last.** It decides whether a person needs to look, and says why. It doesn't search for problems itself.
5. **The record saves all of it.**

These are always high risk:

- any database or schema change
- removing or changing anything that outsiders or stored data rely on
- infrastructure and deploy settings
- anything that changes alerts or logging
- new outside libraries. A routine version update gets a quick look

## Documentation and knowledge

Documentation isn't a step of its own. Planning asks whether a page needs an update, building updates it, and verifying checks that it still matches.

Each change also gets a one-minute note: what changed, why, what was tested, and what wasn't. People should always be able to explain how their system works, even when they didn't read every line.
