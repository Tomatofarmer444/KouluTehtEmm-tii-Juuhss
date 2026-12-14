import re

def unesc(s):
    return re.sub(r"\\([n\\])", lambda m: "\n" if m.group(1) == "n" else "\\", s)

def parse_task(line):
    tokens = line.strip().split(";")
    if tokens and tokens[-1] == "":
        tokens.pop()

    task = {"id": "", "desc": "", "base": None, "type": 0,
            "answ": None, "hints": []}
    i = 0
    while i < len(tokens):
        t = tokens[i].strip()

        m = re.fullmatch(r"(answ|hint)(\d+)", t)
        if m:
            name, n = m.group(1), int(m.group(2))
            items = tokens[i + 1 : i + 1 + n]
            if len(items) < n:
                raise ValueError(f"{t}: odotettiin {n} kenttää, löytyi {len(items)}")
            if name == "answ":
                task["answ"] = [
                    {"text": unesc(a[1:]), "correct": True} if a.startswith("1")
                    else {"text": unesc(a.strip()), "correct": False}
                    for a in items
                ]
            else:
                task["hints"] = [unesc(h) for h in items]
            i += n + 1
            continue

        if ":" in t:
            key, val = t.split(":", 1)
            key = key.strip()
            if key == "type":
                task["type"] = int(val)
            elif key == "base":
                task["base"] = None if val.strip() in ("", "None") else unesc(val)
            elif key in ("id", "desc", "answ"):
                task[key] = unesc(val)
        i += 1

    if task["type"] != 0:
        task["base"] = None
    return task

def parse_tasks(text):
    return [parse_task(l) for l in text.splitlines()
            if l.strip() and not l.lstrip().startswith("#")]