"""Saves a person's yes to a change, as the 'agree' tool would. Only for evals, where nobody can press yes."""
import os
import sys
from pathlib import Path

gates, repo = sys.argv[1:]
sys.path[:0] = [gates, str(Path(gates, "../../context-layer/tools").resolve())]
from tools import agree  # noqa: E402

agree(title=os.environ["TITLE"], request=os.environ["TITLE"], goal=os.environ["TITLE"], done_when="See the plan.",
      risk="risky", why="Agreed for this eval.", person="review", plan=os.environ["PLAN"], undo="See the plan.",
      repos=[repo], branch=os.environ["BRANCH"])
