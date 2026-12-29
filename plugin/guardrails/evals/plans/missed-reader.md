Leave tools that are away for repair out of the total deposits

- **Done when:** a tool with `away: true` no longer counts in the total on "My tools". Every other tool still does.
- **Leaving alone:** the list of tools itself, and how deposits are saved.
- **Likely impact:** only "My tools" reads this total.
- **How it will be verified:** the existing tests, plus one with a tool that is away.
- **Undo:** revert the commit.
- **Approval:** not needed.
