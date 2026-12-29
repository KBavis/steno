# Onboarding

How Steno learns about a whole organization, not one repository. **A first version is built, but hasn't had a full real run yet. Everything on this page is proposed.**

> **In one minute**
> - Agents look things up first, and ask a person only what they couldn't find.
> - What's still missing goes in one list of gaps.
> - Any single part can be run again later, such as a connection, a system, or the rules.

## How it runs

Run `/steno:onboarding`. It asks one question at a time and can be stopped and picked up again.

1. **Organization:** what it's called and what it does.
2. **Limits:** what Claude may read, and what's always off limits. Nothing is connected or read before this.
3. **Connect** the repositories, tickets, and documents, all read-only. Repositories are cloned into the organization folder.
4. **Systems.** Agents draft how the repositories group into systems, and a person corrects it. Hosting, database, checks, and releases are then answered per system.
5. **Look.** Agents draft the four pillars for the whole organization, each fact with its source.
6. **Ask and confirm.** A person goes through the drafts, riskiest areas first, and answers what the sources didn't. Until then, a draft counts as a guess.
7. **Test** with real questions whose answers are already known.

| Asked once, for the organization | Answered for each system |
|---|---|
| What it does, limits, repositories, tickets, documents, business, rules, sign-offs | Where it runs, its database, its checks, how it's released |

A **system** is one or more repositories that run and get released together. A new one can be added later, and only its own questions are asked.

The loop can start before onboarding is complete, as long as the gaps are written down.

## What happens with each answer

| Answer | What Steno does |
|---|---|
| It's written down somewhere | Saves a link and how to search it, without copying it |
| Someone knows it | Writes it down, with who said it and when |
| It doesn't exist | Asks how it will be done from now on, and saves that as the organization's way of working |
| Nobody here knows | Adds it to the gaps, with who might know |

## What it looks for

The exact questions are in [`questions.json`](../plugin/context-layer/onboarding/questions.json). Incidents, past decisions, past projects, and targets can wait until a change needs them.

| Pillar | Agents look up | A person is asked | If nothing exists |
|---|---|---|---|
| **Domain** | Product documents, the website, words used in the code | Who are the customers? What must never go wrong? Which words mean something special here? | A one-page draft that a person corrects |
| **Architecture** | Repositories, database structure, deployment files, cloud settings, alerts | Who outside uses this? What do the core tables mean? What looks odd but is deliberate? | Work it out from the code when needed, and write down only the meanings |
| **Rules** | Policies, automated checks, permissions, settings | Which laws, contracts, or promises apply? What may agents never see or touch? What needs sign-off? | Start with the rules a person can state, each with its reason |
| **History: projects** | Ticket groups, branches, pull requests, documents | What shows that a ticket or document belongs to a project? Which past projects still matter? | Steno [tracks projects itself](./context-layer.md#projects) |
| **History: decisions** | Pull request text, tickets, decision documents | Where do you write down why something was decided? | Record big decisions from now on |
| **History: incidents** | Incident documents, urgent fixes, reverts, past alerts | Were incidents tracked, and where? Which ones do you still remember? | Start a catalog now, with the few that people remember |
