# Answering the reviewer's questions

[rules.txt](./rules.txt) rates a change. A script reads what it can from the files, and the reviewer answers the rest: yes, no or unsure. **Nobody picks the rating.**

Trace what the change can reach: who or what uses the code, data or screen it touches, and what a fix switches back on. Reach counts, size doesn't.

- **A yes names the route:** this line, this effect, this person. "It might break something" isn't enough.
- **A no says what you looked at.** A guess in the notes can support a yes. It can't be the reason for a no.
- **Unsure counts as yes.** Say what would settle it. We start too cautious and loosen over time.

| Question | Think of |
|---|---|
| **Worst outcome** | The worst case of each area it touches, and what the `summary` says must never happen. If neither exists, treat a change to a rule, a calculation or what someone receives as unsure |
| **Damage remains** | Saved data, messages already sent, files deleted, money moved |
| **Goes unnoticed** | Results that quietly get worse, jobs that stop, errors that are swallowed. A log line that an alert, dashboard or audit uses. If you can't see the alerts, you're unsure |
| **Users notice** | A label, a layout, an order, an email, a slower page. Also fewer or different results |
| **Untested** | Only what matters. Small, visible and easy to undo doesn't |

**Say it in the answer, too, if the change:**

- alters the shape of anything one part sends to another. Every reader has to handle the new shape
- deletes more than the person asked for. Deleting their own thing isn't damage, if tests show that nothing else went
- does several unrelated things. Suggest splitting it
- changes a line close to a past incident, or copies code from an earlier change. Copied code can carry a copied mistake

A close match to an earlier change that went well saves you time. It never answers a question.

## Changing the rules

When a rating was wrong, suggest one fix: usually to the area map, sometimes to a rule. The person approves it. Rating too low is the serious mistake.
