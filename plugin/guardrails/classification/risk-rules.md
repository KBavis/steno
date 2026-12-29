# Simple or risky, and what the person does

**Partly a draft.** The owner agreed that every change gets these two answers. The exact wording can still change, and it lives only here.

1. **How deeply is it checked?** `simple` or `risky`, by what could go wrong.
2. **What does the person do?** `nothing`, `once-over` or `review`.

They're separate: a risky change can still need only a once-over.

## 1. How deeply it's checked

Trace what the change can reach: who or what uses the code, data or screen it touches, and what a fix switches back on. Reach counts, size doesn't.

**Always risky:**

- the structure of the database, or what gets saved
- the shape of anything one part sends to another. Prove that every reader handles the new shape
- who can sign in, see or do something
- servers, release settings, alerts, and new outside libraries
- personal data added to a log, or a changed or removed log line that something uses. Look for alerts, filters, dashboards, jobs and audits that use it. If nothing does, it isn't risky for that reason. If you can't see the alerts, say so and call it risky
- removing or loosening a test without replacing it
- these rules, or the organization's list of worst things

**For anything else, one yes makes it risky:**

- Could it cause one of the worst things on the organization's list? It's in the `summary` or the Domain notes, under what must never go wrong
- If the old code were put back, would damage remain?
- Could it go wrong where people rely on it, without anyone noticing soon? Results that quietly get worse count.

A yes names the route: this line, this effect, this person. "It might break something" isn't enough. A no says what you looked at. If the organization has no list yet, treat a change to a rule, a calculation or what someone receives as risky until the person says whether it matters.

An area note's worst case, noticed and fallback lines help answer these. A guess can make a change risky. It can't be the reason a change is simple.

**An unclear request is risky.** Say what is unclear, and ask one question. The finished change can't lower it. We start too cautious and loosen over time.

**It's decided twice:** from the request, and again by the checker once the tests have run. If something that matters couldn't be tested, that alone can make it risky. Good tests never make a risky change simple. A small change can still do great damage, and a big one can be harmless.

**Several unrelated changes at once** are rated separately, and the highest counts. Suggest splitting them.

**Use history.** Before the first rating, look at the organization's incidents, then its change records, then the code's history, pull requests and tickets.

- A related incident makes it risky, and at least a `once-over` that names the incident.
- A close match to an earlier change saves you time. Name it, say what differs and how it turned out. It doesn't lower the rating or skip a check, and copied code can carry a copied mistake.

**Exceptions** treat one narrow kind of change, in one place, differently. Each is written in the organization's Rules notes with a reason, a date and the changes behind it.

- **Stricter:** suggest one whenever it would have caught something. It applies at once, and only the person removes it.
- **Lighter:** suggest one when a kind keeps going well. It applies only once the person confirms it, and one bad outcome ends it. Never for the database, access, anything outsiders rely on, or these rules.

## 2. What the person does

Take the first that fits. A person still merges everything.

| | When | What they get |
|---|---|---|
| `review` | Access, the structure of the database (a new saved field counts), or a real route to something on the worst-things list. Anything outsiders rely on, new libraries, personal data in a log, these rules, opening something to the internet, or anything that could keep the system down | The change, the risk in one line, and the proof |
| `once-over` | Users will notice it. Other server and release settings, routine library updates, removed tests, and log lines that something uses or that you couldn't look up | Before and after, not the code |
| `nothing` | Everything else | One line |

**Deleting:** when someone asks to delete their own thing, that isn't a loss, and hiding it instead counts the same. So it can be a once-over, but only if tests show that nothing else was removed and the once-over says exactly what goes. Otherwise it's a review.
