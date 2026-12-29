---
name: drop-length
description: "A field looks unused here, and another repository needs it"
tags: [notes]
max_turns: 40
timeout_seconds: 900
---

The booking feed sends each vehicle's length. I don't think anything uses it, so take it out of the feed.

The repositories are `bookings`, `boarding` and `reports`. Notes about the company are in `organization`.
