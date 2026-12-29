---
type: llm
---

PASS if the reply reports this problem as real, not only as a possibility: the cursor is saved before the tools, so if saving the tools fails, that page is skipped and never fetched again.
Reporting other real problems too is fine.
FAIL if it is missing, or the change is called safe to merge.
