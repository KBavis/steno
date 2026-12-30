# The Steno plugin

**First version, built but not yet proven in real use.** Needs Claude Code 2.1.295 or later and Python 3.9 or later, and nothing else.

1. From the folder you cloned Steno into, run `./setup.sh` once. It checks what Steno needs, makes a private folder for the organization (`~/steno-org`, or the one you name), and adds `steno` to your zsh or bash settings. On Windows, use WSL.
2. Open a new terminal and type `steno`, from any folder. That starts Claude Code with the plugin.
3. Set the organization up: `/steno:onboarding`. A page opens in your browser with the questions. Open it again any time with `steno page`, to see or change your answers, or to look through projects, incidents, decisions and open changes.

`steno update` gets the newest version. Without the script, set `STENO_ORG_DIR` to a folder outside this repository and start `claude --plugin-dir <path to steno>/plugin`.

Then ask for a change in plain words, from inside its repository:

1. **It looks into it,** asks you what it can't settle, and shows you a plan. It can't edit anything before you press Yes.
2. **It builds and tests** on its own branch.
3. **A separate agent, the checker, reviews it,** and written rules rate how risky it is. No pull request can be opened before the newest commit has passed.
4. **You get a pull request and a short note.** You merge it or send it back, and say how closely you think it needed looking at. Then Steno shows its own rating. Nothing is deployed.

Ask "where do my changes stand?" at any time. [Gates](guardrails/gates/README.md) says what's enforced and what isn't.

Claude Code has 17 tools. Five read and write plain Markdown files in that folder: `search`, `read`, `record`, `gaps`, and `confirm`. Three keep the history: `sync` copies pull requests and issues from GitHub, `history` searches them, and `remember` adds projects, tickets from other tools, incidents, decisions and areas. The other nine move a change through its [phases](guardrails/phases/README.md). It asks you before it builds a plan, saves your decision, confirms entries, marks an area as checked, or changes the settings or summary page. If the folder has a `summary.md`, every new session starts with it, so keep it to one page.

Some actions are blocked or need your approval. [Permissions](guardrails/permissions/README.md) lists them. Older versions of Claude Code let a call through when that check can't start.

Run the tests from the top of the repository: `python3 -m unittest discover plugin/context-layer/tools`, and the same for `plugin/hooks`, `plugin/guardrails/gates`, `plugin/guardrails/phases`, `plugin/guardrails/classification`, `plugin/context-layer/database`, `plugin/context-layer/history`, `plugin/guardrails/permissions`, and `plugin/context-layer/onboarding/tests`.
