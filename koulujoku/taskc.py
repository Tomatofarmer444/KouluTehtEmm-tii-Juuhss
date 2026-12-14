import re, keyword, builtins

_TOKEN = re.compile(r'''
    (?P<comment>\#.*)
  | (?P<str>[rRbBfF]{0,2}(?:"(?:\\.|[^"\\])*"?|'(?:\\.|[^'\\])*'?))
  | (?P<num>\d+(?:\.\d+)?)
  | (?P<name>[^\W\d]\w*)
  | (?P<op>==|!=|<=|>=|//|\*\*|\+=|-=|\*=|/=|->|:=|[^\s\w])
''', re.VERBOSE)

_KEEP = set(keyword.kwlist) | set(dir(builtins))   # print, range, for, if, len...


def normalize(code):
    """Muuttaa koodin vertailtavaksi tokenilistaksi."""
    names = {}          # oma nimi -> v0, v1, ... (ensiesiintymisjärjestyksessä)
    out = []
    indents = [0]

    for line in code.expandtabs(4).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):   # skip comment-only lines too
            continue

        indent = len(line) - len(line.lstrip())
        if indent > indents[-1]:
            indents.append(indent)
            out.append("<INDENT>")
        while indent < indents[-1]:
            indents.pop()
            out.append("<DEDENT>")

        prev = None
        for m in _TOKEN.finditer(line):
            kind, text = m.lastgroup, m.group().lower()
            if kind == "comment":
                continue
            if kind == "str":
                body = re.sub(r"^[rbf]{0,2}", "", text)
                q = body[0]
                complete = len(body) >= 2 and body.endswith(q)
                out.append(("STR" if complete else "OPENSTR", body.strip(q)))
            elif kind == "name":
                if text in _KEEP or prev == ".":      # avainsanat, builtinit, .metodit
                    out.append(text)
                else:
                    out.append(names.setdefault(text, f"v{len(names)}"))
            else:
                out.append(text)
            prev = text
        out.append("<NL>")

    out += ["<DEDENT>"] * (len(indents) - 1)
    return out


def check_text(user_answer, correct_answer):
    return normalize(user_answer) == normalize(correct_answer)


def check_checkboxes(selected, answ):
    vals = [s.get() if hasattr(s, "get") else s for s in selected]
    return len(vals) == len(answ) and all(v == a["correct"] for v, a in zip(vals, answ))


def check_task(task, user_answer):
    if task["type"] == 0:
        return check_text(user_answer, task["answ"])
    return check_checkboxes(user_answer, task["answ"])