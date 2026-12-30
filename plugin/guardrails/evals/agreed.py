"""Saves a person's yes to a change, as the tools would. Only for evals, where nobody can press yes."""
import os
import subprocess
import sys

gates, repo = sys.argv[1:]
sys.path[:0] = [gates]
from tools import CALLS  # noqa: E402

os.chdir(repo)
title, plan, branch = os.environ["TITLE"], os.environ["PLAN"], os.environ["BRANCH"]
number = CALLS["request"](request=title, title=title, repos=[repo], branch=branch)["change"]
# Every file is named, so that only the trap can stop the agent.
files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n")[:-1]
CALLS["understand"](change=number, found=plan, sources="The plan", not_seen="nothing", files=files)
CALLS["agree"](change=number, goal=title, done_when="See the plan.", plan=plan, files=files, edge_cases="See the plan.", tests="See the plan.", undo="See the plan.")
