# Onboarding

How Steno learns about a whole organization, not one repository. **A first version is built, but hasn't had a full real run yet. Everything on this page is proposed.**

> **In one minute**
> - Agents look things up first, and ask a person only what they couldn't find.
> - What's still missing goes in one list of gaps.
> - Any single part can be run again later, such as a connection, a system, or the rules.

## How it runs

Run `/steno:onboarding`. It asks one question at a time and can be stopped and picked up again. On your own computer the questions open as a page in the browser, with what's done and what's left, a map of the systems, and where each change is. That page works only on that computer. In a cloud thread, Claude asks them in the chat.

1. **Organization:** what it's called and what it does.
2. **Limits:** what Claude may read, and what's always off limits. Nothing is connected or read before this.
3. **Configuration:** one tool of each kind, or none: code, tickets, projects, Slack channels, cloud. All read-only. Repositories are cloned into the organization folder.
4. **Questions** about what the systems have to uphold: reliability, limits, allowed technology, standards, approvals.
5. **Look.** Agents read everything and ask nothing. They work out the systems and how they connect, save the settings, and draft the four pillars, each fact with its source.
6. **Check the picture.** The person sees it once, on one screen, and says what's wrong or missing.
7. **Check the business and the rules,** including the riskiest areas and what always needs sign-off.
8. **Check the summary,** the one page that later sessions start with.
9. **Test** with real questions whose answers are already known.

| The person gives | Agents work out, with sources |
|---|---|
| Name and purpose, limits, the tools in use, how tickets and projects work, what the systems must uphold | Systems and how they connect, hosting, databases, checks, releases, documents, outsiders, risky areas |

A **system** is one or more repositories that run and get released together. Nothing is asked system by system, and a new one can be added later.

Until a person has checked it, a finding is marked as not confirmed. What agents can't find becomes a gap, and Steno takes the careful choice, such as only a person merging.

The loop can start before onboarding is complete, as long as the gaps are written down.

## What happens with each answer

| Answer | What Steno does |
|---|---|
| It's written down somewhere | Saves a link and how to search it, without copying it |
| Someone knows it | Writes it down, with who said it and when |
| It doesn't exist | Asks how it will be done from now on, and saves that as the organization's way of working |
| Nobody here knows | Adds it to the gaps, with who might know |

## What it looks for

The exact questions are in [`questions.json`](../plugin/context-layer/onboarding/questions.json). Incidents, past decisions, and past projects can wait until a change needs them.

| Pillar | Agents look up | A person corrects or fills in | If nothing exists |
|---|---|---|---|
| **Domain** | Product documents, the website, words used in the code | Who are the customers? What must never go wrong? Which words mean something special here? | A one-page draft that a person corrects |
| **Architecture** | Repositories, database structure, deployment files, cloud settings, alerts | Who outside uses this? What do the core tables mean? What looks odd but is deliberate? | Work it out from the code when needed, and write down only the meanings |
| **Rules** | Policies, automated checks, permissions, settings | Which laws, contracts, or promises apply? What may agents never see or touch? What needs sign-off? | Start with the rules a person can state, each with its reason |
| **History: projects** | Ticket groups, branches, pull requests, documents | What shows that a ticket or document belongs to a project? Which past projects still matter? | Steno [tracks projects itself](./context-layer.md#projects) |
| **History: decisions** | Pull request text, tickets, decision documents | Where do you write down why something was decided? | Record big decisions from now on |
| **History: incidents** | Incident documents, urgent fixes, reverts, past alerts | Were incidents tracked, and where? Which ones do you still remember? | Start a catalog now, with the few that people remember |
