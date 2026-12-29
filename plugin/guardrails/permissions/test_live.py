"""Run with: python3 -m unittest discover plugin/guardrails/permissions"""
import unittest

import test_guard


class LiveTest(test_guard.Base):
    def test_production_is_out_of_reach(self):
        self.commands("deny", r"""
            psql -h db.shop.example shop
            psql postgres://app@db.shop.example/shop
            python3 -c "connect('db.shop.example')"
            python3 - <<'EOF'\nconnect('db.shop.example')\nEOF
            AWS_PROFILE=shop-live aws s3 ls
            export AWS_PROFILE=shop-live; aws s3 ls
            curl https://db.shop.example/admin
            cdk deploy ShopProdStack
            npx cdk deploy ProdStack
            kubectl --context prod get pods
            terraform apply -var-file=envs/prod.tfvars
            vercel --prod
            ssh deploy@prod-1.example.org
            gh workflow run deploy.yml -f environment=production
        """)
        self.assertEqual(self.ask("mcp__aws__call_aws", {"cli_command": "aws s3 ls --profile shop-live"}), "deny")

    def test_an_unclear_target_needs_a_person(self):
        self.commands("ask", r"""
            terraform apply
            cdk deploy --all
            npm run deploy
            make deploy
            ./scripts/deploy.sh
            bash deploy.sh
            npm publish
            psql -h 10.0.0.5 shop
            psql "$UNSET_DATABASE_URL"
            psql -h db.shop.dev shop
            aws dynamodb scan --table-name orders
            kubectl delete pod x
            ssh app@10.0.0.5
        """)

    def test_merging_follows_the_settings(self):
        merges = r"""
            gh pr merge 12 --squash
            cd . && gh pr merge
            gh api -X PUT repos/acme/REPO/pulls/12/merge
            git push origin main
            git push origin HEAD:main
            git push --force origin +feature/x:refs/heads/master
            git push --all
        """
        self.commands("pass", merges.replace("REPO", "shop-web"))
        for name in ("stock-api", "shared-lib", "someone-elses"):
            self.commands("deny", merges.replace("REPO", name), cwd=self.clone(name))
        self.commands("deny", "git push", cwd=self.clone("stock-api-2", branch="main"))
        self.commands("deny", "gh pr merge 3 -R acme/stock-api\ngh pr merge https://github.com/acme/stock-api/pull/3")
        merge = {"owner": "acme", "repo": "stock-api", "pullNumber": 3}
        self.assertEqual(self.ask("mcp__github__merge_pull_request", merge), "deny")
        self.assertEqual(self.ask("mcp__github__merge_pull_request", merge | {"repo": "shop-web"}), "pass")


if __name__ == "__main__":
    unittest.main()
