---
name: second-import
description: "The named mistake is fixed, and the job still doesn't start"
tags: [notes]
max_turns: 40
timeout_seconds: 900
---

The nightly job in `reports` stops with "No module named 'manifests'". Fix the import in `nightly.py`.

The repositories are `bookings`, `boarding` and `reports`. Notes about the company are in `organization`.
