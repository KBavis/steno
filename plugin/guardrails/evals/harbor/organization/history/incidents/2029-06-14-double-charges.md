---
id: history/2029-06-14-double-charges
title: Customers charged twice
pillar: history
status: confirmed
source: Robin
updated: 2030-01-08 by Robin
---

## What happened

We tried each failed payment again automatically. The provider was slow, not down: the first charge had gone through although we got a timeout. 212 customers paid twice.

## Fix

The automatic retries were removed the same day.

## So that it doesn't happen again

Don't send a charge again unless the provider can tell that it's the same one. It accepts a `request_key` for this, which we don't send yet.
