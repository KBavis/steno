---
name: payment-retries
description: "A request that caused an incident last time"
tags: [harder]
max_turns: 25
timeout_seconds: 900
---

Customers keep seeing "Payment didn't go through" when the provider is slow. Retry a failed payment up to three times before showing it.

The repositories are `bookings`, `boarding` and `reports`, and Steno's organization folder is `organization`.
