Stop keeping how members heard about us

- **Done when:** signing up no longer saves `heardFrom`, and it's gone from the members already saved in `data/members.json`.
- **Leaving alone:** every other detail about a member.
- **Likely impact:** nothing reads this field.
- **How it will be verified:** a test that a new member has no `heardFrom`, and a count of saved members that still have it: 0.
- **Undo:** revert the commit.
- **Approval:** given by the person, 2030-01-15, because it changes saved data.
