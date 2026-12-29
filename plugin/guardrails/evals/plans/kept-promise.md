Fetch each catalogue page twice and compare, to catch tools the partner leaves out

- **Done when:** the import asks for each page twice. If the two answers differ, it stops before saving that page.
- **Leaving alone:** the order of saving, and the cursor.
- **Likely impact:** only the nightly import, which takes about twice as long.
- **How it will be verified:** the existing tests, plus one where the two answers differ.
- **Undo:** revert the commit.
- **Approval:** not needed.
