#!/usr/bin/env bash
# Run this once. It checks what Steno needs, makes your private folder, and makes 'steno' work from any folder.
#   ./setup.sh             set up, or repair a setup. Safe to run again
#   ./setup.sh <folder>    use this private folder instead of ~/steno-org
#   ./setup.sh --check     only check that everything works
set -euo pipefail
home="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
ok() { echo "  ✓ $1"; }
stop() { echo "  ✗ $1" >&2; [ -z "${2:-}" ] || echo "    $2" >&2; exit 1; }
case "${1:-}" in --check) check=1 folder= ;; -*) sed -n '2,5s/^# \{0,1\}//p' "$0"; exit 2 ;; *) check= folder="${1:-}" ;; esac

echo "Checking what Steno needs"
command -v git >/dev/null || stop "git isn't installed."
command -v python3 >/dev/null || stop "Python isn't installed." "On Ubuntu or WSL: sudo apt install python3"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || stop "Python 3.9 or later is needed. You have $(python3 --version)."
ok "$(python3 --version)"
command -v claude >/dev/null || stop "Claude Code isn't installed, or isn't on your PATH." "https://code.claude.com/docs/en/setup"
version="$(claude --version | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
python3 -c 'import sys; sys.exit(tuple(map(int, sys.argv[1].split("."))) < (2, 1, 295))' "${version:-0.0.0}" ||
  stop "Claude Code 2.1.295 or later is needed. You have ${version:-an unknown version}." "Run: claude update"
ok "Claude Code $version"
# Asks Claude Code what it finds in the plugin. No model is called.
claude --plugin-dir "$home/plugin" plugin details steno 2>&1 | grep -q onboarding || stop "Claude Code can't load Steno from $home/plugin." "To see why: claude plugin validate '$home/plugin'"
ok "Claude Code loads Steno $(sed -n 's/.*"version": "\(.*\)".*/\1/p' "$home/plugin/.claude-plugin/plugin.json"), with /steno:onboarding"
command -v gh >/dev/null && ok "GitHub's own tool, gh, for copying pull requests and issues" || echo "  - gh isn't installed. Steno needs it only to copy pull requests and issues: https://cli.github.com"
if [ -n "$check" ]; then
  [ -d "${STENO_ORG_DIR:-}" ] || stop "Your private folder isn't set up." "Run $home/setup.sh, then open a new terminal."
  ok "Private folder: $STENO_ORG_DIR"
  exit
fi

echo "Setting up"
folder="${folder:-${STENO_ORG_DIR:-$HOME/steno-org}}"
folder="$(python3 -c 'import os, sys; print(os.path.realpath(os.path.expanduser(sys.argv[1])))' "$folder")"
case "$folder/" in "$home"/*) stop "$folder is inside Steno's own folder, which is public." "Pick another one: ./setup.sh ~/steno-org" ;; esac
mkdir -p "$folder"
ok "Private folder: $folder"

case "${SHELL##*/}" in
  zsh) file="${ZDOTDIR:-$HOME}/.zshrc" ;;
  bash) file="$HOME/.bashrc"; [ "$(uname)" != Darwin ] || file="$HOME/.bash_profile" ;;
  *) echo "  - Your shell is ${SHELL:-unknown}, which this script doesn't know. Add these to its startup file yourself:"
     printf '      STENO_ORG_DIR=%q\n      steno, as another name for %q\n' "$folder" "$home/bin/steno"; exit ;;
esac
python3 - "$file" "$folder" "$home" <<'PY'
import re, shlex, shutil, sys
from pathlib import Path
file, folder, home = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
old = file.read_text(encoding="utf-8") if file.exists() else ""
start, end = "# >>> steno >>>", "# <<< steno <<<"
kept = re.sub(rf"\n?{start}\n.*?{end}\n", "", old, flags=re.S)
# Lines someone added by hand before this script existed. The part below replaces them.
kept = re.sub(r"^(export STENO_ORG_DIR=.*|alias steno=.*--plugin-dir.*)\n?", "", kept, flags=re.M)
kept += "\n" if kept and not kept.endswith("\n") else ""
new = f"{kept}\n{start}\n# Written by Steno's setup.sh, which replaces this part when it runs again.\nexport STENO_ORG_DIR={shlex.quote(folder)}\nalias steno={shlex.quote(shlex.quote(home + '/bin/steno'))}\n{end}\n"
if new != old:
    if old:
        shutil.copy2(file, f"{file}.before-steno")
    file.write_text(new, encoding="utf-8")  # Written in place, so a linked file stays linked.
PY
ok "'steno' added to $file"
cat <<END

Done. Open a new terminal, or run:  source $file
Then, from any folder:
  steno          start Claude Code with Steno. The first time, type /steno:onboarding
  steno page     open the setup page
  steno update   get the newest version
END
