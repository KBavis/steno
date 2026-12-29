# Templates

Blank starting points for what Steno keeps about an organization. Copy the words under the headings into `record` as the `body`; the tool writes the header itself.

| Template | For | `record` with |
|---|---|---|
| [summary.md](summary.md) | The one page that's always loaded | `id: summary` |
| [fact.md](fact.md) | One thing worth knowing about the business, the system, or a rule | `pillar: domain`, `architecture`, or `rules` |
| [project.md](project.md) | One goal that takes several changes | `pillar: history`, `kind: project` |
| [decision.md](decision.md) | A choice someone may question later | `pillar: history`, `kind: decision` |
| [incident.md](incident.md) | Something that went wrong | `pillar: history`, `kind: incident` |

A change's template belongs to the audit trail, in `plugin/guardrails/audit-trail/`. Onboarding writes the settings page, and the `gaps` tool writes the list of gaps.

Leave out a heading that has nothing to say. Never write passwords, keys, or personal data.
