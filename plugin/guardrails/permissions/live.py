"""Keeps agents away from production, and lets them merge only where the settings say so."""
import os
import re
import subprocess

from answers import READERS, ask, deny

# Tools that reach live systems. The first list needs a person for these words, the second for all but these.
RISKY = {"terraform": "apply destroy import state", "tofu": "apply destroy import state", "cdk": "deploy destroy bootstrap",
         "pulumi": "up destroy", "helm": "install upgrade uninstall rollback", "serverless": "deploy remove invoke",
         "sls": "deploy remove invoke", "sam": "deploy delete sync", "fly": "deploy ssh proxy postgres secrets",
         "flyctl": "deploy ssh proxy postgres secrets", "heroku": "run ps:exec pg:psql pg:pull releases:rollback",
         "vercel": "deploy promote", "netlify": "deploy", "wrangler": "deploy publish", "eb": "deploy ssh",
         "npm": "publish", "docker": "push"}
SAFE = {"aws": r"(describe|list)-|ls$|help$|get-caller-identity$|wait$",
        "kubectl": r"(get|describe|version|config|api-resources|explain|cluster-info|diff|top)$",
        "gcloud": r"(list|describe|config|version|help)$"}
LOCAL = {"terraform": "fmt validate version", "tofu": "fmt validate version", "cdk": "synth synthesize ls list",
         "helm": "template lint", "npm": "install ci run test"}
DATABASES = set("psql mysql mariadb mongosh mongo redis-cli pg_dump pg_dumpall pg_restore mysqldump sqlcmd".split())
RUNNERS = {"make", "just", "npm", "yarn", "pnpm", "bun", "mix", "rake", "bash", "sh"}
BUILD_MODE = re.compile(r"^(NODE|MIX|RAILS|RACK)_ENV=")


def marks(words):
    """Finds any of the words as a part of a name: db-prod, prod.example, ProdStack, ShopProd."""
    titles = "|".join(w.title() for w in words.split("|"))
    return re.compile(rf"(?<![a-zA-Z])({words}|{words.upper()}|{titles})(?![a-z])|({titles})(?![a-z])")


PRODUCTION = marks("prod|production|prd")
TESTING = marks("test|testing|development|staging|stage|sandbox|qa|preview|local|localhost")
DEV = re.compile(r"(?<![a-zA-Z.])dev(?![a-z])|\.dev\.|127\.0\.0\.1")
MERGE_URL = re.compile(r"(?:repos|repositories)/([^/]+/[^/]+)/pull(?:s|requests)/\d+/(?:.*/)?(merge|auto_merge)\b")


class Live:
    """The part of the guard that looks at live systems and merging."""

    def check_live(self, program, args, given, bodies):
        """Production is blocked. A deploy or remote command with no clear target needs a person."""
        words = [a for a in args if not a.startswith("-")]
        text = os.path.expandvars("\n".join([*given, program, *args, *bodies]))
        if program not in READERS | {"git", "gh"}:
            for name in self.live:
                if name.search(text):
                    deny(f"{name.search(text)[0]} is production, and agents never reach it. A person can run this.")
        if set(words[:1]) & set(LOCAL.get(program, "").split()) and not ("deploy" in " ".join(words[1:2])):
            return
        verbs = [w for i, w in enumerate(args) if not w.startswith("-")
                 and not (i and args[i - 1].startswith("-") and "=" not in args[i - 1])]
        script = program in RUNNERS and any(re.search(r"deploy|rollout", w, re.I) for w in words[:2]) or "deploy" in program
        risky = script or bool(set(RISKY.get(program, "").split()) & set(words))
        if program == "vercel":
            risky = risky or not words
        elif program in SAFE:
            risky = not any(re.match(SAFE[program], w) for w in verbs[:4 if program == "gcloud" else 2]) and bool(verbs)
        elif program in DATABASES:
            risky = any(re.search(r"://|@|\$", w) or re.match(r"-h.*|--host.*|--uri.*", w) for w in args) \
                or any(re.match(r"(PG|MYSQL_)HOST=", g) for g in given)
        elif program in ("ssh", "sftp"):
            risky = bool(words) and not any(w.startswith("git@") for w in words)
        elif program in ("scp", "rsync"):
            risky = any(re.match(r"[^/]+:", w) for w in words)
        elif program == "gh":
            risky = words[:2] == ["release", "create"] or \
                words[:2] == ["workflow", "run"] and bool(re.search(r"deploy|release|publish", " ".join(args), re.I))
        elif program not in RISKY and not script:
            return
        names = [os.path.expandvars(w) for w in args + [g for g in given if not BUILD_MODE.match(g)] if not re.search(r"\s", w)]
        if program == "gh" and not risky:
            return
        if any(PRODUCTION.search(n) for n in names):
            deny("it names production, and agents never reach it. A person can run this, or approve the release.")
        targets = [n for n in names if "/" not in n or "://" in n]
        if risky and not any(TESTING.search(n) or DEV.search(n) for n in targets):
            ask(f"'{program}' can change or read a live system, and the command doesn't clearly name a test one.")

    # Merging

    def check_merge(self, program, args):
        words = [a for a in args if not a.startswith("-")]
        text = " ".join(args)
        if program == "git" and words[:1] == ["push"]:
            return self.check_push(args, words)
        url = MERGE_URL.search(text)
        if program in ("gh", "glab") and words[:2] in (["pr", "merge"], ["mr", "merge"]):
            named = re.search(r"(?:-R|--repo)[ =]?(\S+)", text) or re.search(r"://[^/]+/([^/]+/[^/]+)/", text)
            self.merge(named[1] if named else self.origin(self.cwd))
        elif url and re.search(r"(-X|--request|--method)[ =]?(PUT|POST)|(^| )(-f|-F|-d|--field|--data\S*|--json)\b", text):
            self.merge(url[1])
        elif re.search(r"mergePullRequest|enablePullRequestAutoMerge", text) and program in ("gh", "curl"):
            self.merge(None)

    def check_push(self, args, words):
        """Pushing to the main branch is a merge without a pull request."""
        main = {"main", "master", "trunk"}
        head = self.git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
        main |= {head.split("/", 1)[-1]} if head else set()
        targets = [w.split(":")[-1].lstrip("+").replace("refs/heads/", "") for w in words[2:]]
        current = self.git("symbolic-ref", "--short", "HEAD")
        targets = [current if t in ("HEAD", "@") else t for t in targets] or [current]
        if main & set(targets) or {"--all", "--mirror"} & set(args):
            self.merge(self.origin(self.git_cwd))

    def merge(self, repo):
        if not self.org:
            ask("this merges or pushes to the main branch, and no organization's settings are loaded.")
        if not self.settings.may_merge(repo):
            deny("the organization's settings don't let agents merge here, or push to the main branch. "
                 "Open a pull request and leave the merge to a person.")

    def git(self, *args):
        try:
            return subprocess.run(["git", "-C", str(self.git_cwd), *args], capture_output=True, text=True, timeout=3).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    def origin(self, folder):
        self.git_cwd = folder
        return self.git("remote", "get-url", "origin")
