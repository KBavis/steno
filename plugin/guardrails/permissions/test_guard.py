"""Run with: python3 -m unittest discover plugin/guardrails/permissions"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gates"))
from change import Change, Database, home_for, name_of, phases  # noqa: E402

GUARD = Path(__file__).with_name("guard.py")
FLOW = GUARD.parents[2] / "context-layer/onboarding/flow.py"
SETTINGS = """# Settings
- **never-touch:** personal data; passwords and keys; production
- **blocked-files:** exports/*; *.dump

## System: Shop

- **repos:** shop-web, shared-lib
- **production-names:** db.shop.example; shop-live
- **agents-may-merge:** yes

## System: Stock

- **repos:** stock-api, shared-lib
- **agents-may-merge:** no
"""


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.org = self.home / "org"
        (self.org / "repos/shop-web/src").mkdir(parents=True)
        (self.org / "settings.md").write_text(SETTINGS, encoding="utf-8")
        self.work = self.clone("shop-web")

    def clone(self, name, branch="feature/x"):
        folder = self.home / "work" / name
        subprocess.run(["git", "init", "-q", "-b", branch, folder], check=True)
        subprocess.run(["git", "-C", folder, "remote", "add", "origin", f"https://git.example/acme/{name}.git"], check=True)
        self.agree(folder, branch)
        return folder

    def agree(self, folder, branch):
        """As if a person had agreed to a change here, and it had been checked."""
        subprocess.run(["git", "-C", folder, "-c", "user.name=a", "-c", "user.email=a@b.example", "commit", "-q",
                        "--allow-empty", "-m", "Start"], check=True)
        for org in ({"STENO_ORG_DIR": str(self.org)}, {"STENO_ORG_DIR": ""}):
            with mock.patch.dict(os.environ, org):
                db = Database(home_for(folder) / "steno.db")
                number = phases.start(db, "A change", {name_of(folder): branch})
                with db.writing() as link:
                    link.execute("UPDATE change_repositories SET path = ? WHERE change_id = ?", (str(folder), number))
                tips = Change.find(folder, branch).tips()
                for phase in phases.BUILT[:7]:
                    said = {**dict.fromkeys(phase.needs, "Looked at"), "rating": "high", "files": ["none"],
                            "checks": [{"name": "tests", "outcome": "passed", "proof": "a.log"}]}
                    phases.save(db, number, phase.name, phase.by, {k: v for k, v in said.items() if k in phase.needs}, tips)
                db.close()

    def ask(self, tool, given, cwd=None, org=True):
        env = {k: v for k, v in os.environ.items() if k != "STENO_ORG_DIR"} | {"HOME": str(self.home)}
        if org:
            env["STENO_ORG_DIR"] = str(self.org)
        call = {"tool_name": tool, "tool_input": given, "cwd": str(cwd or self.work)}
        done = subprocess.run([sys.executable, GUARD], input=json.dumps(call), env=env, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        if not done.stdout:
            return "pass"
        answer = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertNotIn("couldn't check", answer["permissionDecisionReason"])
        return answer["permissionDecision"]

    def commands(self, expected, text, **where):
        for command in filter(None, (line.strip() for line in text.splitlines())):
            command = re.sub(r"\bORG\b", str(self.org), command).replace("FLOW", str(FLOW)).replace("\\n", "\n")
            with self.subTest(command=command):
                self.assertEqual(self.ask("Bash", {"command": command}, **where), expected)


class GuardTest(Base):
    def test_ordinary_work_goes_through(self):
        self.commands("pass", r"""
            npm install && npm test
            npm run build --production
            NODE_ENV=production npm run build
            MIX_ENV=prod mix release
            mix test test/deploy_test.exs
            grep -rn "production" src | head -20
            git commit -m "Stop .env and prod.pem from leaking; gh pr merge is blocked"
            git commit -m 'Explain `gh pr merge` and $(terraform apply)'
            git commit -m "$(cat <<'EOF'\nfix: don't deploy to db.shop.example\nEOF\n)"
            cat > notes.md <<'EOF'\nRun terraform apply, then cat .env\nEOF
            git push -u origin feature/x
            git push
            gh pr create --title "Fix production bug" --body "About db.shop.example"
            gh pr view 12 --json state
            gh api repos/acme/shop-web/pulls/12/merge
            gh workflow run tests.yml
            cp .env.example .env
            cat .env.example
            ls -la .env ~/.ssh
            find . -name '*.pem'
            echo "Set API_KEY in your shell"
            jq '.items[].key' data.json
            docker compose --env-file .env up -d
            psql -c "select 1 from production_orders"
            psql -h localhost shop_dev
            psql postgres://localhost/shop
            terraform plan
            terraform fmt envs/prod
            cdk synth
            cdk deploy ShopTestStack
            kubectl get pods -n staging
            aws cloudwatch describe-alarms
            aws s3 ls
            aws --endpoint-url http://localhost:4566 s3 cp a s3://bucket
            ssh -T git@github.com
            curl http://localhost:4000/health
            curl https://test.db.shop.example/health
            for f in *.md; do wc -l "$f"; done
            python3 -c "print('hello')" 2>/dev/null
        """)

    def test_secrets_stay_hidden(self):
        self.commands("deny", r"""
            cat .env
            cat .env*
            echo hi && cat config/.env.local | head
            source .env
            bash -c 'cat .env'
            echo "$(cat .env)"
            python3 load.py --file=server.pem
            git show HEAD:.env
            cat ~/.aws/credentials
            base64 < .env; cat ~/.ssh/id_ed25519
            cp .env /tmp/x
            env | sort
            find . -name .env -exec cat {} +
            echo $GITHUB_TOKEN
            gh auth token
            aws secretsmanager get-secret-value --secret-id x
            kubectl get secret db -o yaml
            cat exports/customers.csv
            head backup.dump
        """)
        for tool, given in [("Read", {"file_path": f"{self.work}/.env"}), ("Edit", {"file_path": ".env.local"}),
                            ("Grep", {"pattern": "x", "glob": "*.pem"}), ("Read", {"file_path": "exports/a.csv"})]:
            self.assertEqual(self.ask(tool, given), "deny", given)
        (self.work / "notes.txt").symlink_to(self.work / ".env")
        self.assertEqual(self.ask("Read", {"file_path": "notes.txt"}), "deny")
        self.assertEqual(self.ask("Read", {"file_path": "src/app.js"}), "pass")

    def test_the_copies_are_only_for_reading(self):
        copy = self.org / "repos/shop-web"
        self.commands("pass", r"""
            cat ORG/repos/shop-web/README.md
            cd ORG/repos/shop-web && git log --oneline | head && grep -rn x src
            git -C ORG/repos/shop-web fetch
            git clone https://git.example/acme/new.git ORG/repos/new
            find ORG/repos -name '*.md'
        """)
        self.commands("deny", r"""
            echo x > ORG/repos/shop-web/a.txt
            cd ORG/repos/shop-web && git commit -am x
            cd $STENO_ORG_DIR/repos/shop-web && npm install
            git -C ORG/repos/shop-web push
            sed -i s/a/b/ ORG/repos/shop-web/a.txt
            find ORG/repos -name x -delete
            rm -rf ORG
            cp a.txt ORG/repos/shop-web/
        """)
        self.commands("deny", "touch a.txt\ngit checkout -b x", cwd=copy)
        self.assertEqual(self.ask("Write", {"file_path": str(copy / "src/a.js")}), "deny")
        self.assertEqual(self.ask("Read", {"file_path": str(copy / "src/a.js")}), "pass")
        self.assertEqual(self.ask("Write", {"file_path": str(self.work / "a.js")}), "pass")

    def test_loosening_the_limits_needs_a_person(self):
        self.commands("ask", r"""
            python3 "FLOW" allow-merge shop --by Sam
            python3 FLOW redo look
            echo "- **agents-may-merge:** yes" >> ORG/settings.md
            cp new.md ORG/settings.md
        """)
        self.commands("pass", """
            python3 FLOW next
            python3 FLOW found production-names "db.shop.example" --system shop
            cat ORG/settings.md
        """)
        self.assertEqual(self.ask("Edit", {"file_path": str(self.org / "onboarding.json")}), "ask")

    def test_without_settings_the_careful_reading_holds(self):
        for content in (None, b"\xff\xfe broken"):
            (self.org / "settings.md").unlink()
            if content:
                (self.org / "settings.md").write_bytes(content)
            else:
                (self.org / "settings.md").mkdir()
            self.commands("deny", "gh pr merge 1\ncat .env\nvercel --prod\ntouch ORG/repos/shop-web/a")
            self.commands("pass", "npm test\ngit push origin feature/x\ncat README.md")
            if content is None:
                (self.org / "settings.md").rmdir()
                (self.org / "settings.md").touch()

    def test_before_onboarding_work_goes_on(self):
        self.commands("pass", "npm test\ngit commit -am x\ngit push origin feature/x\nrm -rf build", org=False)
        self.commands("ask", "gh pr merge 1\ngit push origin main\nterraform apply", org=False)
        self.commands("deny", "cat .env\nvercel --prod", org=False)

    def test_a_broken_call_is_put_to_the_person(self):
        done = subprocess.run([sys.executable, GUARD], input="not json", capture_output=True, text=True)
        self.assertIn('"ask"', done.stdout)

    def test_powershell(self):
        self.assertEqual(self.ask("PowerShell", {"command": r"Get-Content .\config\.env"}), "deny")
        self.assertEqual(self.ask("PowerShell", {"command": r"Get-ChildItem .\src"}), "pass")


if __name__ == "__main__":
    unittest.main()
