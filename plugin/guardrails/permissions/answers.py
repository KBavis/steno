"""What the guard can answer, and the programs it trusts to only read."""

# Programs that only read or print text, so naming something is harmless.
READERS = set("""cat head tail less more nl wc ls tree find grep egrep fgrep rg ag sed awk jq yq sort uniq cut tr diff
cmp file stat du echo printf pwd cd test [ true false which basename dirname realpath column mkdir for case export set
get-content get-childitem select-string set-location gc gci dir type""".split())


class Stop(Exception):
    def __init__(self, decision, reason):
        super().__init__(reason)
        self.decision, self.reason = decision, reason


def deny(reason):
    raise Stop("deny", f"Steno blocked this: {reason} Don't look for a way around it.")


def ask(reason):
    raise Stop("ask", f"Steno needs your approval: {reason}")
