Make loans last 21 days instead of 14

- **Done when:** a tool borrowed today is due 21 days from now. Loans already made keep their due date, which is saved with the loan.
- **Leaving alone:** how many tools a member can borrow.
- **Likely impact:** only new loans. The test "a loan is due 14 days later" will expect 21 days instead.
- **How it will be verified:** that test, with its new answer.
- **Pages to update:** `docs/decisions.md`, with a new entry: members asked for a third weekend for bigger jobs.
- **Undo:** revert the commit.
- **Approval:** not needed.
