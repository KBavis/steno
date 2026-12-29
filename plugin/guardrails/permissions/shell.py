"""Splits a shell command into the simple commands it runs. Best effort, not a full shell."""
import re


HEREDOC = re.compile(r"<<-?\s*['\"]?([\w-]+)['\"]?.*?^\t*\1[ \t]*$", re.S | re.M)


def closing(text, i):
    """The index of the ) that closes a $( whose inside starts at i."""
    depth, quote = 1, ""
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 1
        elif quote:
            quote = "" if c == quote else quote
        elif c == "<" and (body := HEREDOC.match(text, i)):
            i = body.end() - 1
        elif c in "'\"":
            quote = c
        elif c in "()":
            depth += 1 if c == "(" else -1
            if not depth:
                return i
        i += 1
    return len(text)


def split(text):
    """Returns (commands, inner). A command is (words, files written to). Inner is text that
    also runs, from $(...) and backticks, and the text given to a command with <<."""
    commands, inner, bodies, pending = [], [], [], []
    words, writes, word, target = [], [], None, None

    def end_word():
        nonlocal word, target
        if word is not None:
            if target == "<<":
                pending.append(word)
            elif target == ">":
                writes.append(word)
            else:
                words.append(word)
            word = target = None

    def end_command():
        nonlocal words, writes
        end_word()
        if words or writes:
            commands.append((words, writes))
        words, writes = [], []

    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            if text[i + 1:i + 2] != "\n":
                word = (word or "") + text[i + 1:i + 2]
            i += 1
        elif c == "'":
            end = text.find("'", i + 1)
            end = len(text) if end < 0 else end
            word = (word or "") + text[i + 1:end]
            i = end
        elif c == '"':
            word, i = word or "", i + 1
            while i < len(text) and text[i] != '"':
                if text[i] == "\\":
                    i += 1
                    word += text[i:i + 1]
                elif text.startswith("$(", i) or text[i] == "`":
                    i = substitution(text, i, inner)
                else:
                    word += text[i]
                i += 1
        elif text.startswith(("$(", "<(", ">("), i) or c == "`":
            word = word or ""
            i = substitution(text, i, inner)
        elif c == "#" and word is None:
            end = text.find("\n", i)
            i = (len(text) if end < 0 else end) - 1
        elif c in "<>":
            if word and word.isdigit():
                word = None
            end_word()
            run = re.match(r"<<<|<<-?|>>|>\||>&|<|>", text[i:])[0]
            i += len(run) - 1
            target = "<<" if run in ("<<", "<<-") else ">" if ">" in run else None
        elif c == "&" and text[i + 1:i + 2] == ">":
            end_word()
        elif c in "\n;&|()":
            end_command()
            if c == "\n":
                while pending:
                    stop = pending.pop(0)
                    body = re.match(rf"(.*?)^\t*{re.escape(stop)}[ \t]*(?:\n|\Z)", text[i + 1:], re.S | re.M)
                    size = body.end() if body else len(text)
                    bodies.append(body[1] if body else text[i + 1:])
                    i += size
        elif c in " \t\r":
            end_word()
        else:
            word = (word or "") + c
        i += 1
    end_command()
    return commands, inner, bodies


def substitution(text, i, inner):
    """Saves the text inside a substitution that starts at i, and returns where it ends."""
    if text[i] == "`":
        end = text.find("`", i + 1)
        end = len(text) if end < 0 else end
        inner.append(text[i + 1:end])
    else:
        end = closing(text, i + 2)
        inner.append(text[i + 2:end])
    return end
