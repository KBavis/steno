"""The gates a change goes through. Part of the guard, so Claude Code runs them before each tool call.

1. No edits or commits until the person has agreed to the change on this branch.
2. No pull request until the checker agent has passed its newest commit.
3. A file on the risky list needs an agreement that says risky.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
from answers import READERS, deny  # noqa: E402
from change import Change, branch_of, every, git, top  # noqa: E402

CHECKER = "steno:checker"
PULL_REQUEST = re.compile(r"(^|/)(pulls|merge_requests)/?$")


class Gate:
    """The part of the guard that keeps a change on its path."""

    agent = ""

    def outside(self, repo):
        """Not a change: no repository, a throwaway checkout with no branch, or the organization's own folder."""
        return not repo or not branch_of(repo) or bool(self.org and (self.org == repo or repo in self.org.parents))

    def gate_edit(self, path):
        if self.is_state(str(path)):
            deny("only Steno's own tools write what was agreed and checked.")
        repo = top(path.parent)
        if self.outside(repo) or git(repo, "check-ignore", path) \
                or (self.org and self.org in path.parents):
            return
        if self.agent == CHECKER:
            deny("the checker doesn't change what it checks. Save tests in the proof folder, or use a separate checkout.")
        self.gate_change(repo, path.relative_to(repo).as_posix())

    def gate_change(self, repo, path=None):
        change = Change.find(repo, branch_of(repo))
        reason = change.stop_editing(path) if change else Change.new(repo, branch_of(repo), "").stop_editing()
        if reason:
            deny(reason)
        if change.phase == "Decide":  # Sent back, or still being worked on.
            change.data["phase"] = "Build"
            change.save()

    def gate_command(self, program, args):
        words = [a for a in args if not a.startswith("-")]
        changes = program not in READERS or program == "sed" and re.search(r"(^| )(-[a-zA-Z]*i|--in-place)", " ".join(args))
        if changes and any(self.is_state(a) for a in args if len(a) < 1000):
            deny("only Steno's own tools write what was agreed and checked.")
        if program == "git" and words[:1] in (["commit"], ["push"]):
            repo = top(self.git_cwd)
            if self.outside(repo):
                return
            if words[0] == "commit":
                return self.gate_change(repo)
            named = [w.split(":")[-1].replace("refs/heads/", "").lstrip("+") for w in words[2:]] or [branch_of(repo)]
            for branch in named:
                change = Change.find(repo, branch_of(repo) if branch in ("HEAD", "@") else branch)
                if change and change.pull_request:
                    self.gate_pull_request(change)
        text = " ".join(args)
        if (program, *words[:2]) in (("gh", "pr", "create"), ("gh", "pr", "new"), ("glab", "mr", "create"), ("glab", "mr", "new")) \
                or program == "hub" and words[:1] == ["pull-request"]:
            head = re.search(r"(?:^| )(?:--head|--source-branch|-H|-s)[ =](\S+)", text)
            self.gate_new_pull_request(head and head[1])
        elif program in ("gh", "glab", "curl") and any(PULL_REQUEST.search(w) for w in words) and \
                re.search(r"(^| )(-f|-F|-d|--field|--raw-field|--input|--data\S*|--json|(-X|--request|--method)[ =]?POST)\b", text) and \
                not re.search(r"(-X|--request|--method)[ =]?GET", text):
            head = re.search(r"\b(?:head|source_branch)[\"']?\s*[=:]\s*[\"']?([^\s\"',}]+)", text)
            self.gate_new_pull_request(head and head[1])

    def is_state(self, word):
        if not re.search(r"steno|gates|\.git|store\.py|server\.py|tools\.py", word) and not self.org:
            return False
        path = self.path(word.split("=", 1)[-1])
        here = Path(__file__).resolve()
        if path in (here, here.with_name("tools.py"), here.with_name("change.py"),
                    here.parents[2] / "context-layer/tools/store.py", here.parents[2] / "context-layer/tools/server.py"):
            return True
        if any(p.endswith(".evidence") for p in path.parts):
            return False
        home = self.org / "gates" if self.org else None
        return bool(home and (path == home or home in path.parents)) or re.search(r"\.git/steno(/|$)", path.as_posix()) is not None

    def gate_new_pull_request(self, head=None, repo_name=None):
        repo = top(self.git_cwd if hasattr(self, "git_cwd") else self.cwd)
        branch = (head or "").split(":")[-1] or (repo and branch_of(repo))
        change = Change.find(repo, branch) if repo and branch else None
        if not change and branch:  # Started from another folder, or by a tool that only names the repository.
            places = [self.org / "gates"] if self.org else []
            matches = [c for p in places for c in every(p) if c.branch == branch and (not repo_name or c.repo.endswith(repo_name))]
            change = matches[-1] if matches else None
        if not change:
            deny("nobody has agreed to this change, and it hasn't been checked. Play it back, then ask with the 'agree' tool.")
        self.gate_pull_request(change)
        change.data["pull_request"] = True
        change.save()

    def gate_pull_request(self, change):
        reason = change.stop_pull_request()
        if reason:
            deny(reason)

    def gate_tool(self, tool, given):
        if re.search(r"steno__(start|finish)_check$", tool) and self.agent != CHECKER:
            deny("only the checker agent can check a change. Start the 'checker' agent.")
        if re.search(r"create_(pull|merge)_request$", tool):
            self.gate_new_pull_request(given.get("head") or given.get("source_branch"), (given.get("repo") or "").lower())
