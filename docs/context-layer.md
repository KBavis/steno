# The context layer

What agents look up as they work. One context layer covers a whole system, with all its repositories, and every step of the [loop](./README.md) uses it.

> **In one minute**
> - Four pillars: **Domain, Architecture, Rules, History**.
> - Agents read the code directly. Only what code can't say is written down.
> - Every fact that shapes a decision is cited.
> - Steno holds blank templates. The filled-in context for a real system stays in [`systems/`](../systems/README.md), which git ignores.

## The four pillars

| Pillar | Answers | Comes from |
|---|---|---|
| **Domain** | What is the business for, how does it work, and what do its words mean? | People, and existing documents |
| **Architecture** | What exists, and how does it fit together? | The code, the database schema, and the live infrastructure |
| **Rules** | What must every change respect? Privacy, compliance, uptime, approved languages | People, and the organization's policies |
| **History** | What was done before, why, and what went wrong? | Past changes, tickets, decisions, and incidents |

## How agents use it

- **All of a system's repositories are cloned into one local folder,** so an agent can follow a request from one to the next.
- **A one-page summary is always loaded:** the purpose, the vocabulary, the hard rules, and where to look. Everything else is looked up when a question needs it.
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
