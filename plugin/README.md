# The Steno plugin

**First version, in progress.** Needs Claude Code 2.1.295 or later and Python 3.9 or later, and nothing else.

1. Make a private folder for the organization, outside this repository.
2. Set `STENO_ORG_DIR` to its full path, in the terminal you start Claude Code from.
3. Start Claude Code with the plugin: `claude --plugin-dir <path to steno>/plugin`
4. Set the organization up: `/steno:onboarding`

Then ask for a change in plain words, from inside its repository. The steps follow each other, and Claude stops when it needs you to decide. Nothing is merged or deployed.

Claude Code has five tools, which read and write plain Markdown files in that folder: `search`, `read`, `record`, `gaps`, and `confirm`. It asks you before it confirms entries, naming each one, or changes the settings or summary page. If the folder has a `summary.md`, every new session starts with it, so keep it to one page.

Some actions are blocked or need your approval. [Permissions](guardrails/permissions/README.md) lists them. Older versions of Claude Code let a call through when that check can't start.

Run the tests from the top of the repository: `python3 -m unittest discover plugin/context-layer/tools`, and the same for `plugin/hooks`.
