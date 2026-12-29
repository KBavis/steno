---
id: architecture/booking-feed
title: The booking feed
pillar: architecture
status: guess
source: code
updated: 2030-01-08 by onboarding
---

`feed.py` in `bookings` publishes every new booking. `boarding` plans the vehicle lanes from it, and `reports` makes the manifests from it. There is no shared test between them.

Worst case: serious
Noticed: slow
Fallback: no
