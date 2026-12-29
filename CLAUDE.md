# Steno

A layered system for building software with AI agents: the whole agentic development lifecycle, with the context layer as one part of it. Packaged as a small Claude Code plugin. **The first version is being built.**

## Start here

- `README.md` has the layers and principles. `docs/README.md` has the loop and how a change is checked. `docs/context-layer.md` has the four pillars. `docs/onboarding.md` has how an organization is set up. `docs/organization-folder.md` has where private information goes. `docs/packages.md` has the planned folders. `docs/first-version.md` has what gets built first.
- Points marked proposed or recommended aren't agreed. Raise them with the owner before relying on them. Design choices belong to the owner.
- The plugin is being built in `plugin/`, one part per pull request, each with its own issue.
- Issues and pull requests up to #85 describe Steno's first version, kept on the `archive/architecture-engine` branch. Don't follow its decisions (D1–D150) unless the owner brings one back.
- Keep it simple. Add machinery only when a test shows agents need it.

## How we work

- **One issue, one PR.** Every PR closes exactly one issue (`Closes #n`). Work that isn't agreed in an issue or a design thread gets no PR.
- **Small enough to review in one sitting:** under about 400 changed lines, tests included. A pure deletion may be bigger if it does only one thing. Bigger work is split into sub-issues.
- **The PR carries context:** what changed and why, what to review (files in reading order), and how it was tested. Explanations of how things work happen in chat, not in the PR.
- **During the proof of concept, Claude may merge pull requests in this repository** once checks pass and there are no conflicts, with a merge commit. The owner said so, and it covers this repository only. Claude still never pushes straight to `main`.
- **Status follows the PR:** an open PR moves its issue to In Review; merging moves it to Done.
- **Branches:** `type/short-name`, matching the issue's type label (`feature`, `bug`, `refactor`, `docs`, `design`).
- **The repository is public and generic.** Nothing from any real organization goes in, ever: no names, context, settings, evals, or results. That covers files, commit messages, branch names, issues, and pull requests. It all lives in a private folder outside this repository. The one exception is evals about your own systems, in `plugin/guardrails/evals/private/`, which git ignores: run `plugin/guardrails/evals/check-private.sh --install` once in each clone. Git ignores `organizations/` and `systems/` here as a safety net, so never use `git add --force` on them. Use made-up examples.
- **Docs** are Markdown, short, and in plain words.
