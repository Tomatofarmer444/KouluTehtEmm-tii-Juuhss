"""Tehtäväeditori: luo, muokkaa ja vie tehtäviä (selkokielinen .txt tai salattu fs.txt).
Vain vakiokirjasto. Salattu vienti tarvitsee fscrypt.py:n samaan kansioon."""
import re
import tkinter as tk
from tkinter import filedialog, messagebox


# ---------- tiedostomuoto ----------
def esc(s):    # \ -> \\ ja rivinvaihto -> \n  (yksi tehtävä = yksi rivi)
    return s.replace("\\", "\\\\").replace("\n", "\\n")


def unesc(s):
    return re.sub(r"\\([n\\])", lambda m: "\n" if m.group(1) == "n" else "\\", s)


def new_task():
    return {"id": "", "desc": "", "base": "", "type": 0, "answ": "",
            "opts": [[True, ""], [False, ""]], "hints": []}


def parse_line(line):
    toks = line.rstrip("\r\n").split(";")
    if toks and toks[-1].strip() == "":
        toks.pop()
    t = new_task()
    t["opts"] = []
    i = 0
    while i < len(toks):
        tok = toks[i]
        m = re.fullmatch(r"\s*(answ|hint)(\d+)\s*", tok)
        if m:
            n = int(m.group(2))
            items = toks[i + 1:i + 1 + n]
            if m.group(1) == "answ":
                t["opts"] = [[a.startswith("1"), unesc(a[1:] if a.startswith("1") else a.strip())]
                             for a in items]
            else:
                t["hints"] = [unesc(h) for h in items]
            i += n + 1
            continue
        if ":" in tok:
            k, v = tok.split(":", 1)
            k = k.strip()
            if k == "type":
                t["type"] = int(v)
            elif k == "base":
                t["base"] = "" if v.strip() in ("", "None") else unesc(v)
            elif k in ("id", "desc", "answ"):
                t[k] = unesc(v)
        i += 1
    return t


def to_line(t):
    base = esc(t["base"]) if t["type"] == 0 and t["base"].strip() else "None"
    parts = [f"id:{esc(t['id'])}", f"desc:{esc(t['desc'])}", f"base:{base}", f"type:{t['type']}"]
    if t["type"] == 0:
        parts.append(f"answ:{esc(t['answ'])}")
    else:
        parts.append(f"answ{len(t['opts'])}")
        for ok, x in t["opts"]:
            x = esc(x)
            # oikea = "1"-etuliite; väärä jonka teksti alkaa 1:llä saa välilyönnin eteensä
            parts.append("1" + x if ok else (" " + x if x.startswith("1") else x))
    parts.append(f"hint{len(t['hints'])}")
    parts += [esc(h) for h in t["hints"]]
    return ";".join(parts) + ";"


def problems(t, n):
    name, p = f"Tehtävä {n}", []
    if not t["id"].strip():
        p.append(f"{name}: otsikko puuttuu")
    if not t["desc"].strip():
        p.append(f"{name}: kuvaus puuttuu")
    if t["type"] == 0:
        if not t["answ"].strip():
            p.append(f"{name}: oikea vastaus puuttuu")
    else:
        if len(t["opts"]) < 2:
            p.append(f"{name}: tarvitaan vähintään 2 vaihtoehtoa")
        if not any(ok for ok, _ in t["opts"]):
            p.append(f"{name}: yksikään vaihtoehto ei ole oikea")
    fields = [t["id"], t["desc"], t["base"], t["answ"]] + [x for _, x in t["opts"]] + t["hints"]
    if any(";" in f for f in fields):
        p.append(f"{name}: puolipistettä (;) ei voi käyttää, se on kenttien erotin")
    return p


# ---------- käyttöliittymä ----------
class Editor:
    def __init__(self, root):
        root.title("Tehtäväeditori")
        root.geometry("920x680")
        self.tasks, self.cur, self.path, self.rows = [], None, None, []

        left = tk.Frame(root)
        left.pack(side="left", fill="y", padx=8, pady=8)
        self.lb = tk.Listbox(left, width=30, exportselection=False)
        self.lb.pack(fill="y", expand=True)
        self.lb.bind("<<ListboxSelect>>", self.on_select)
        for label, cmd in [("Uusi", self.add), ("Poista", self.delete),
                           ("Ylös", lambda: self.move(-1)), ("Alas", lambda: self.move(1))]:
            tk.Button(left, text=label, command=cmd).pack(fill="x", pady=1)

        right = tk.Frame(root)
        right.pack(side="left", fill="both", expand=True, padx=8, pady=8)
        bar = tk.Frame(right)
        bar.pack(side="bottom", fill="x", pady=6)
        for label, cmd in [("Avaa…", self.open_file), ("Tallenna (selkokielinen)", self.save_plain),
                           ("Vie salattu fs.txt…", self.export)]:
            tk.Button(bar, text=label, command=cmd).pack(side="left", padx=3)

        tk.Label(right, text="Otsikko / id").pack(anchor="w")
        self.id_var = tk.StringVar()
        tk.Entry(right, textvariable=self.id_var).pack(fill="x", pady=(0, 6))
        self.desc = self.text_box(right, "Kuvaus", 3)

        tf = tk.Frame(right)
        tf.pack(anchor="w", pady=4)
        tk.Label(tf, text="Tyyppi:").pack(side="left")
        self.type_var = tk.IntVar(value=0)
        for v, s in [(0, "Teksti"), (1, "Checkbox")]:
            tk.Radiobutton(tf, text=s, variable=self.type_var, value=v,
                           command=self.show_type).pack(side="left", padx=4)

        mid = tk.Frame(right)
        mid.pack(fill="x")
        self.text_frame = tk.Frame(mid)
        self.base = self.text_box(self.text_frame, "Alkuteksti (tyhjä = ei alkutekstiä)", 5)
        self.answ = self.text_box(self.text_frame, "Oikea vastaus", 5)
        self.cb_frame = tk.Frame(mid)
        tk.Label(self.cb_frame, text="Vaihtoehdot (rasti = oikea vastaus)").pack(anchor="w")
        self.rows_frame = tk.Frame(self.cb_frame)
        self.rows_frame.pack(fill="x")
        tk.Button(self.cb_frame, text="+ Lisää vaihtoehto",
                  command=lambda: self.add_row(False, "")).pack(anchor="w", pady=4)

        self.hints = self.text_box(right, "Vihjeet (yksi per rivi)", 4)

        self.tasks = [new_task()]
        self.load(0)

    def text_box(self, parent, label, h):
        tk.Label(parent, text=label).pack(anchor="w")
        w = tk.Text(parent, height=h, width=60, font="TkFixedFont", undo=True)
        w.pack(fill="x", pady=(0, 6))
        return w

    @staticmethod
    def get(w):
        return w.get("1.0", "end-1c")

    @staticmethod
    def put(w, s):
        w.delete("1.0", "end")
        w.insert("1.0", s)

    # --- checkbox-rivit ---
    def add_row(self, ok, text):
        fr = tk.Frame(self.rows_frame)
        fr.pack(fill="x", pady=1)
        var = tk.BooleanVar(value=ok)
        e = tk.Entry(fr)
        e.insert(0, text)
        row = (fr, var, e)
        tk.Checkbutton(fr, variable=var).pack(side="left")
        e.pack(side="left", fill="x", expand=True)
        tk.Button(fr, text="✕", command=lambda: self.del_row(row)).pack(side="left")
        self.rows.append(row)

    def del_row(self, row):
        row[0].destroy()
        self.rows.remove(row)

    def show_type(self):
        self.text_frame.pack_forget()
        self.cb_frame.pack_forget()
        (self.text_frame if self.type_var.get() == 0 else self.cb_frame).pack(fill="x")

    # --- lomake <-> tehtävä ---
    def store(self):
        if self.cur is None:
            return
        t = self.tasks[self.cur]
        t["id"] = self.id_var.get().strip()
        t["desc"] = self.get(self.desc).strip()
        t["type"] = self.type_var.get()
        t["base"] = self.get(self.base).rstrip("\n")
        t["answ"] = self.get(self.answ).rstrip("\n")
        t["opts"] = [[v.get(), e.get()] for _, v, e in self.rows if e.get().strip()]
        t["hints"] = [h.strip() for h in self.get(self.hints).splitlines() if h.strip()]

    def load(self, i):
        self.cur, t = i, self.tasks[i]
        self.id_var.set(t["id"])
        self.put(self.desc, t["desc"])
        self.type_var.set(t["type"])
        self.put(self.base, t["base"])
        self.put(self.answ, t["answ"])
        for r in list(self.rows):
            self.del_row(r)
        for ok, txt in (t["opts"] or [[True, ""], [False, ""]]):
            self.add_row(ok, txt)
        self.put(self.hints, "\n".join(t["hints"]))
        self.show_type()
        self.refresh_list(i)

    def refresh_list(self, keep=None):
        self.lb.delete(0, "end")
        for i, t in enumerate(self.tasks):
            self.lb.insert("end", f"{i + 1}. {t['id'] or '(nimetön)'}  [{'T' if t['type'] == 0 else 'C'}]")
        if keep is not None:
            self.lb.selection_set(keep)

    def on_select(self, _=None):
        sel = self.lb.curselection()
        if sel and sel[0] != self.cur:
            self.store()
            self.load(sel[0])

    # --- lista ---
    def add(self):
        self.store()
        self.tasks.append(new_task())
        self.load(len(self.tasks) - 1)

    def delete(self):
        if self.cur is None or not messagebox.askyesno("Poista", "Poistetaanko tehtävä?"):
            return
        i = self.cur
        del self.tasks[i]
        self.cur = None
        if self.tasks:
            self.load(min(i, len(self.tasks) - 1))
        else:
            self.add()

    def move(self, d):
        if self.cur is None:
            return
        self.store()
        i, j = self.cur, self.cur + d
        if 0 <= j < len(self.tasks):
            self.tasks[i], self.tasks[j] = self.tasks[j], self.tasks[i]
            self.cur = j
            self.refresh_list(j)

    # --- tiedostot ---
    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Tehtävätiedostot", "*.txt"), ("Kaikki", "*.*")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                data = f.read()
            head = data.split(b"|", 1)[0]
            encrypted = b"|" in data and len(head) == 44 and b"id:" not in head
            if encrypted:
                import crypting as fscrypt
                data = fscrypt.decrypt(data.split(b"|", 1)[1], head)
            tasks = []
            for n, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
                if line.strip() and not line.lstrip().startswith("#"):
                    try:
                        tasks.append(parse_line(line))
                    except Exception as e:
                        raise ValueError(f"Rivi {n}: {e}")
        except Exception as e:
            messagebox.showerror("Avaus epäonnistui", str(e))
            return
        self.tasks = tasks or [new_task()]
        self.path = None if encrypted else path   # ei ylikirjoiteta fs.txt:tä selkokielellä
        self.cur = None
        self.load(0)

    def ready(self):
        self.store()
        self.refresh_list(self.cur)
        probs = [p for i, t in enumerate(self.tasks, 1) for p in problems(t, i)]
        if probs:
            messagebox.showwarning("Korjaa nämä ensin", "\n".join(probs[:15]))
            return None
        return "\n".join(to_line(t) for t in self.tasks) + "\n"

    def save_plain(self):
        text = self.ready()
        if text is None:
            return
        path = self.path or filedialog.asksaveasfilename(defaultextension=".txt", initialfile="tehtavat.txt")
        if not path:
            return
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        self.path = path
        messagebox.showinfo("Tallennettu", f"{len(self.tasks)} tehtävää tallennettu:\n{path}")

    def export(self):
        text = self.ready()
        if text is None:
            return
        try:
            import crypting
        except ImportError:
            messagebox.showerror("Puuttuu", "crypting.py pitää olla samassa kansiossa kuin editori.")
            return
        path = filedialog.asksaveasfilename(initialfile="fs.txt")
        if not path:
            return
        key = crypting.new_key()
        with open(path, "wb") as f:
            f.write(key + b"|" + crypting.encrypt(text.encode("utf-8"), key))
        messagebox.showinfo("Viety", f"{len(self.tasks)} tehtävää salattu tiedostoon:\n{path}")


if __name__ == "__main__":
    root = tk.Tk()
    Editor(root)
    root.mainloop()