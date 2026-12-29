# Onboarding

How Steno learns about an organization. **A first version is built, but hasn't had a full real run yet. Everything on this page is proposed.**

> **In one minute**
> - Agents look things up first, and ask a person only what they couldn't find.
> - What's still missing goes in one list of gaps.
> - Any single part can be run again later, such as a pillar, a connection, or a project.

## How it runs

1. **Connect** the repositories, issue tracker, documents, and cloud account, all read-only.
2. **Look.** Agents read those sources and draft what they can, each fact with its source.
3. **Ask.** A person gets a few questions at a time, only about what the sources didn't answer.
4. **Confirm.** A person checks the drafts, riskiest areas first. Until then, a draft counts as a guess.
5. **Test** with real questions whose answers are already known.

The loop can start before onboarding is complete, as long as the gaps are written down.

## What happens with each answer

| Answer | What Steno does |
|---|---|
| It's written down somewhere | Saves a link and how to search it, without copying it |
| Someone knows it | Writes it down, with who said it and when |
| It doesn't exist | Asks how it will be done from now on, and saves that as the organization's way of working |
| Nobody here knows | Adds it to the gaps, with who might know |

## What it asks

| Pillar | Agents look up | A person is asked | If nothing exists |
|---|---|---|---|
| **Domain** | Product documents, the website, words used in the code | Who are the customers? What must never go wrong? Which words mean something special here? | A one-page draft that a person corrects |
| **Architecture** | Repositories, database structure, deployment files, cloud settings, alerts | Who outside uses this? What do the core tables mean? What looks odd but is deliberate? | Work it out from the code when needed, and write down only the meanings |
| **Rules** | Policies, automated checks, permissions, settings | Which laws, contracts, or promises apply? What may agents never see or touch? What needs sign-off? | Start with the rules a person can state, each with its reason |
| **History: projects** | Ticket groups, branches, pull requests, documents | What shows that a ticket or document belongs to a project? Which past projects still matter? | Steno [tracks projects itself](./context-layer.md#projects) |
| **History: decisions** | Pull request text, tickets, decision documents | Where do you write down why something was decided? | Record big decisions from now on |
| **History: incidents** | Incident documents, urgent fixes, reverts, past alerts | Were incidents tracked, and where? Which ones do you still remember? | Start a catalog now, with the few that people remember |

It also asks how changes get tested, reviewed, and deployed, because the plugin's settings need that.
