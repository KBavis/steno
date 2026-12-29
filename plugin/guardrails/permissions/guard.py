"""Checks each tool call against the organization's limits, before it runs.

A seat belt against mistakes, not a security boundary: README.md says what it can't stop.
"""
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

for part in ("gates", "permissions"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / part))
from answers import READERS, Stop, ask, deny  # noqa: E402
from gate import Gate  # noqa: E402
from live import Live  # noqa: E402
from settings import Settings  # noqa: E402
from shell import split  # noqa: E402

FLOW = Path(__file__).resolve().parents[2] / "context-layer/onboarding/flow.py"

# Files that hold passwords or keys.
SECRET_FILES = ["?*.pem", "?*.key", "?*.p12", "?*.pfx", "?*.jks", "?*.keystore", "?*.tfstate", "?*.tfstate.*",
                "?*.secret.exs", "id_rsa", "id_ed25519", "id_ecdsa", ".netrc", ".pgpass", ".git-credentials",
                "credentials.json", "service-account*.json", "secrets.json", "secrets.yml", "secrets.yaml"]
SECRET_PATHS = ["*/.aws/credentials", "*/.aws/sso/*", "*/.kube/config", "*/.docker/config.json",
                "*/.config/gh/hosts.yml", "*/.config/gcloud/*", "*/.ssh/*"]
# Commands that print passwords or keys.
SECRET_COMMANDS = re.compile(
    r"^(gh auth token|gh auth status .*(-t|--show-token)\b|git credential fill|aws .*get-secret-value|"
    r"aws .*--with-decryption|aws configure export-credentials|aws .*get-login-password|"
    r"gcloud .*print-(access|identity)-token|gcloud secrets versions access|kubectl .*\bget secrets?\b|"
    r"heroku config\b|vault (read|kv get)|op (read|item get)|security find-\w+-password|"
    r"(printenv|env|export -p)$|((echo|printf) .*\$\{?(env:)?|printenv )\w*(SECRET|TOKEN|PASSWORD|API_?KEY))")

NAMES_ONLY = set("echo printf ls test [ touch mkdir cd stat chmod basename dirname export dir".split())
GIT_READS = set("""log show diff status blame grep ls-files ls-tree ls-remote rev-parse rev-list shortlog describe
cat-file merge-base fetch pull clone for-each-ref reflog""".split())

WRAPPERS = set("sudo doas env time nohup command exec npx bunx xargs nice timeout then do else if elif while until ! {".split())
RUN_WITH = {("pnpm", "exec"), ("pnpm", "dlx"), ("yarn", "dlx"), ("bundle", "exec"), ("poetry", "run"), ("uv", "run")}
SHELLS = {"bash", "sh", "zsh", "dash", "pwsh", "powershell"}


def inside(path, folder):
    return path == folder or folder in path.parents


class Guard(Live, Gate):
    def __init__(self, cwd, agent=""):
        self.agent = agent
        self.cwd = Path(cwd)
        self.settings = Settings()
        self.org = self.settings.folder
        self.copies = self.org / "repos" if self.org else None
        self.live = [re.compile(rf"(?<![\w.-]){re.escape(n)}(?![\w-]|\.\w)", re.I)
                     for n in self.settings.every("production-names")]
        self.blocked = self.settings.every("blocked-files")

    def path(self, text):
        text = os.path.expanduser(os.path.expandvars(text))
        return Path(os.path.realpath(self.cwd / text))

    # Files

    def check_open(self, text):
        """Stops a file with secrets, or one the organization blocked, from being opened."""
        named = (Path(os.path.normpath(self.cwd / os.path.expanduser(os.path.expandvars(text)))), self.path(text))
        for path in {p.as_posix() for p in named}:
            name = re.split(r"[/:]", path)[-1].lower()
            env = re.match(r"\.env(rc|[.*?].*)?$", name) and not re.search(r"\.(example|sample|template|dist|test)$", name)
            public = name.endswith(".pub") or name in ("known_hosts", "config") and "/.ssh/" in path
            if not public and (env or any(fnmatch.fnmatch(name, p) for p in SECRET_FILES)
                               or any(fnmatch.fnmatch(path, p) for p in SECRET_PATHS)):
                deny(f"{text} can hold passwords or keys, and agents never see those. Ask the person for what you need from it.")
            for pattern in self.blocked:
                full = "*/" + pattern.lstrip("/") + ("*" if pattern.endswith("/") else "")
                if fnmatch.fnmatch(path, full) or fnmatch.fnmatch(path + "/x", full):
                    deny(f"{text} is on the organization's list of blocked files ({pattern}).")

    def check_write(self, text):
        path = self.path(text)
        if self.copies and inside(path, self.copies):
            deny("the copies in the organization's repos folder are only for reading. Work in a separate clone.")
        if self.org and path in (self.org / "settings.md", self.org / "onboarding.json"):
            ask("this changes the organization's limits.")
        self.gate_edit(path)

    # Shell commands

    def check_command(self, text, depth=0):
        commands, inner, bodies = split(text)
        found = []
        for body in inner:
            self.collect(found, self.check_command, body, depth + 1) if depth < 5 else None
        start, exported = self.cwd, []
        for words, writes in commands:
            for target in writes:
                self.collect(found, self.check_write, target)
            self.collect(found, self.check_words, words, exported, depth, bodies)
        self.cwd = start if depth else self.cwd
        for stop in sorted(found, key=lambda s: s.decision != "deny"):
            raise stop

    @staticmethod
    def collect(found, check, *args):
        try:
            check(*args)
        except Stop as stop:
            found.append(stop)

    def check_words(self, words, exported, depth, bodies):
        words, given = list(words), []
        while words:
            head = os.path.basename(words[0])
            if re.match(r"\w+=", words[0]):
                given.append(words.pop(0))
            elif head in WRAPPERS and len(words) > 1:
                words.pop(0)
                while len(words) > 1 and (words[0].startswith("-") or head == "timeout" and words[0][:1].isdigit()):
                    words.pop(0)
            elif tuple(words[:2]) in RUN_WITH and len(words) > 2:
                words = words[2:]
            else:
                break
        if not words:
            exported += given
            return
        program = re.sub(r"\.exe$", "", os.path.basename(words[0])).lower()
        args, plain = words[1:], [w for w in words[1:] if not w.startswith("-")]
        if program == "export":
            exported += plain
        if program == "cd":
            self.cwd = self.path(plain[0] if plain else "~")
            return
        if program in SHELLS or program == "eval":
            code = next((args[i + 1:] for i, a in enumerate(args)
                         if re.match(r"-\w*c$|-command$", a, re.I)), args if program == "eval" else [])
            for script in ([" ".join(code) if program in ("eval", "pwsh", "powershell") else code[0]] if code else bodies):
                self.check_command(script, depth + 1)
        if SECRET_COMMANDS.search(" ".join([program, *args])):
            deny("it would show passwords or keys, and agents never see those. To see one harmless setting, name it, as in 'printenv PATH'.")
        if program == "git":
            args = self.git_folder(args)
        ours = program.startswith("python") and any(self.path(w) == FLOW for w in plain[:1])
        self.check_files(program, args)
        self.check_copies(program, args)
        if ours and {"allow-merge", "redo", "drop-system"} & set(plain[1:2]):
            ask("this can loosen the organization's limits.")
        if not ours:
            settings_file = program not in READERS and program != "git"
            for word in plain if settings_file else []:
                if self.org and self.path(word) in (self.org / "settings.md", self.org / "onboarding.json"):
                    ask("this may change the organization's limits.")
            self.check_live(program, args, given + exported, bodies)
        self.check_merge(program, args)
        self.gate_command(program, args)

    def git_folder(self, args):
        """Drops git's own options from the front. The folder from -C is kept in self.git_cwd."""
        self.git_cwd, args = self.cwd, list(args)
        while args and args[0].startswith("-"):
            option = args.pop(0)
            if option in ("-C", "-c", "--git-dir", "--work-tree") and args:
                value = args.pop(0)
                self.git_cwd = self.path(value) if option in ("-C", "--work-tree") else self.git_cwd
        return args

    def check_files(self, program, args):
        if program in NAMES_ONLY or program == "find" and not re.search(r"-(exec|ok)", " ".join(args)) \
                or program == "git" and args[:1] and \
                args[0] in ("commit", "check-ignore", "rm", "ls-files", "status"):
            return
        args = list(args)
        if program in ("grep", "egrep", "fgrep", "rg", "ag", "sed", "awk", "jq", "yq") and not {"-e", "-f"} & set(args):
            first = next((a for a in args if not a.startswith("-")), None)
            args = [a for a in args if a is not first]
        if program in ("cp", "copy-item") and len(args) > 1:
            args = args[:-1]  # copying onto .env shows nothing
        for i, word in enumerate(args):
            option, _, value = word.partition("=") if word.startswith("-") else ("", "", word)
            if re.match(r"--(env-file|exclude|ignore)", option) or i and args[i - 1] == "--env-file":
                continue
            value = value.lstrip("@")
            if value and not re.search(r"[\s\[\]{}()|^\\]|://", value):
                self.check_open(value)

    def check_copies(self, program, args):
        """The organization's repos folder is only for reading."""
        if not self.copies:
            return
        paths = [self.path(a.split("=", 1)[-1]) for a in args if len(a) < 1000]
        here = self.git_cwd if program == "git" else self.cwd
        touched = inside(here, self.copies) or any(inside(p, self.copies) for p in paths)
        if program in ("rm", "mv", "rmdir", "chmod", "chown") and any(inside(self.copies, p) for p in paths):
            touched = True
        if not touched:
            return
        words = [a for a in args if not a.startswith("-")]
        if program == "git":
            verb, rest = (words[0], words[1:]) if words else ("", [])
            fine = (not args or verb in GIT_READS or verb in ("branch", "tag") and not rest
                    or verb == "remote" and (not rest or rest[0] in ("show", "get-url")))
        elif program == "gh":
            fine = not {"checkout", "sync"} & set(words[:2])
        else:
            writes = {"find": r"-(delete|exec|execdir|ok|okdir|fprint\w*|fls)$", "sed": r"-[a-zA-Z]*i|--in-place", "sort": r"-o"}
            fine = program in READERS and not any(re.match(writes.get(program, "$^"), a) for a in args)
        if not fine:
            deny("the copies in the organization's repos folder are only for reading. Work in a separate clone.")

    # Tools

    def check(self, tool, given):
        if tool in ("Bash", "Monitor", "PowerShell"):
            command = given.get("command") or ""
            self.check_command(command.replace("\\", "/").replace("`", "") if tool == "PowerShell" else command)
        elif tool in ("Read", "Edit", "Write", "NotebookEdit", "Grep", "Glob"):
            for key in ("file_path", "notebook_path", "path", "glob"):
                if given.get(key):
                    self.check_open(given[key])
            target = given.get("file_path") or given.get("notebook_path")
            if target and tool not in ("Read", "Grep", "Glob"):
                self.check_write(target)
        elif tool.startswith("mcp__"):
            self.gate_tool(tool, given)
            if re.search(r"(merge_pull_request|enable\w*auto_?merge|merge_merge_request)$", tool):
                self.merge("/".join(str(given[k]) for k in ("owner", "repo") if given.get(k)))
            for key in ("command", "cli_command", "sql"):
                values = given.get(key)
                for value in [values] if isinstance(values, str) else values if isinstance(values, list) else []:
                    if any(name.search(str(value)) for name in self.live):
                        deny("it names production, and agents never reach it.")
                    if key != "sql":
                        self.check_command(str(value))


def main():
    try:
        call = json.load(sys.stdin)
        Guard(call.get("cwd") or os.getcwd(), call.get("agent_type") or "").check(call.get("tool_name", ""), call.get("tool_input") or {})
        return
    except Stop as stop:
        decision, reason = stop.decision, stop.reason
    except Exception as error:  # Never let a mistake here open the door without anyone noticing.
        decision, reason = "ask", f"Steno couldn't check this against the limits ({type(error).__name__}: {error})."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
          "permissionDecision": decision, "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    main()
