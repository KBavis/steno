# The context layer

What agents look up as they work. One context layer covers a whole organization, with all its repositories, and every step of the [loop](./README.md) uses it.

> **In one minute**
> - Four pillars: **Domain, Architecture, Rules, History**.
> - Agents read the code directly. Only what code can't say is written down.
> - Every fact that shapes a decision is cited.
> - Steno holds blank templates. The filled-in context for a real organization stays in a [private folder](./organization-folder.md) outside this repository.

## The four pillars

| Pillar | Answers | Comes from |
|---|---|---|
| **Domain** | What is the business for, how does it work, and what do its words mean? | People, and existing documents |
| **Architecture** | What exists, and how does it fit together? | The code, the database schema, and the live infrastructure |
| **Rules** | What must every change respect? Privacy, compliance, uptime, approved languages | People, and the organization's policies |
| **History** | What was done before, why, and what went wrong? | Past changes, tickets, decisions, and incidents |

## Projects

**Proposed, not agreed.** A project has one goal, takes several changes, and ends, much like an epic and its tickets. Adding one new payment provider is a project. How payment providers work in general isn't, so that belongs in Architecture. When a project ends, anything that stays true moves to Domain, Architecture, or Rules.

**How a change is matched to a project,** in this order:

1. **The ticket's group,** such as an epic, a parent issue, or a tag. Ticket numbers are matched exactly.
2. **The plan.** Without a group, the agent names the project when it plays the request back, and the person confirms both at once.
3. **A suggestion.** For older or other people's changes, an agent suggests a project from the branch, the files, and the dates. It stays a guess until someone confirms it.

Many changes belong to no project, and that's fine.

**What's kept for each project:**

- the goal, why it matters, and its status
- where it lives in the ticket tool, the repositories it touches, and its documents
- its decisions, and why
- its pieces of work, each linked to its tickets, its pull request or commits, and the proof
- incidents it caused, and projects it depends on

The ticket tool stays the place where work is tracked. If there isn't one, the list of work lives here. Past projects are written up when someone needs them, not all at once.

## How agents use it

- **All the repositories are cloned into one local folder,** so an agent can follow a request from one to the next.
- **A one-page summary is always loaded** (planned; for now agents open it with `read`)**:** the purpose, the vocabulary, the hard rules, and where to look. Everything else is looked up through [five tools](./organization-folder.md#the-tools) when a question needs it.
- **Outside tools are connected once,** with read-only access: the cloud account and the issue tracker.
- **Agents see the real database structure but query only fake data.** Personal data stays out of reach, logs included.

## Citing it

A decision gets one line: what was decided, why, and a link to the exact source, such as a file and line in one version of the code. No source means it's a guess, and the agent says so. An agent also says what it looked for and couldn't see.

## Keeping it current

- **Link, don't copy.** Work out the structure from the code when it's needed.
- **Give each written fact a source and the date a person last confirmed it.** Until then it's marked as a guess.
- **Update the page in the same change** that alters a table, an endpoint, a flow, or a rule.

## Checking that it's enough

Ask agents 10 to 15 questions such as "what breaks if I change this?", taken from real past changes where the answer is known. Add more machinery only for the kinds of question they get wrong. A generated map of the code comes back only if agents keep missing connections.
