# Example: a small change

Everything here is made up: a shop called Pinecone Books, its rules, and its code.

## What the person sees

> **What I think you want:** Reset links in password emails should last 24 hours instead of 1, because customers say they expire too soon.
> **Done when:** a link works 23 hours after it's sent and is refused after the limit.
> **Leaving alone:** how links are created, and the sign-in links, which have their own limit.
> **Before we start:** this conflicts with a confirmed rule that reset links last at most 4 hours (`rules/account-security`). I recommend 4 hours, which keeps the rule and still helps most people.

The person answers: "OK, 4 hours."

> The plan is saved. It doesn't need your approval, because it's one setting and easy to put back. I'm starting on it now.

## What the record holds

### 1. Request

- **Asked:** "Make password reset links last 24 hours, people keep complaining."
- **Challenge:** conflicts with `rules/account-security`. Settled: 4 hours.
- **Confirmed:** by the person, 2030-03-04 10:12 UTC.

### 2. Plan

- **Value:** fewer customers stuck at sign-in. We'd notice through fewer repeat reset requests.
- **What changes:** links last 4 hours. A link still works only once.
- **Likely impact:** everyone resetting a password. One setting, read in one place, and no other repository reads it. Worst likely result: a stolen link stays usable for 4 hours instead of 1.
- **Looked up:** the account rules, past incidents with "reset", and every use of the setting. **Couldn't see:** the email provider's own delays.
- **Edge cases:** links sent before the release get the new limit too, because age is checked on use. Asking twice still cancels the first link.
- **Verify:**

| Goal or risk | Proof |
|---|---|
| Works up to 4 hours, refused after | Tests just before and just after the limit |
| Still works only once | The existing test, unchanged |

- **Skipped:** a load test, because the same work happens as before.
- **Undo:** put the setting back to 1 hour. Nothing else to clean up.
- **Approval:** not needed. Contained, clear, and the size that was confirmed.

### 3. Context used

| Step | Decision | Reason | Source, and when a person last confirmed it | Looked for but not found |
|---|---|---|---|---|
| Planning | 4 hours, not 24 | The rule's upper limit | `rules/account-security`, confirmed 2030-01-10 | An exception to the rule |
| Planning | Leave sign-in links alone | They have a separate setting | `shop/config/auth.exs:41` at `a1b2c3d` | |
| Planning | Old links get the new limit | Simpler than two limits | guess | Any earlier decision on this |
