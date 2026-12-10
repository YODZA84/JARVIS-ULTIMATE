"""MEMORY CORE : souvenirs et liste de tâches, stockés localement (SQLite)."""
import re
import sqlite3
import threading
import time

from core.paths import data_dir

MAX_FACTS, MAX_TASKS = 200, 200
MAX_FACT_LEN, MAX_TASK_LEN = 300, 200


class MemoryCore:
    def __init__(self, perm=None, db_path=None):
        self.perm = perm
        self._path = str(db_path or (data_dir() / "memory.db"))
        self._lock = threading.Lock()
        with self._conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, ts REAL NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, ts REAL NOT NULL)")

    def _conn(self):
        return sqlite3.connect(self._path)

    def _allowed(self, action: str, details: str) -> bool:
        return self.perm.request(action, details) if self.perm else True

    # ---- souvenirs ---------------------------------------------------------
    def facts(self) -> list:
        with self._lock, self._conn() as c:
            return [{"id": r[0], "text": r[1]} for r in c.execute("SELECT id, text FROM facts ORDER BY id")]

    def add_fact(self, text: str) -> dict:
        text = " ".join(text.split()).strip(" .")
        if not text:
            return {"ok": False, "reply": "Que dois-je retenir ?"}
        if len(text) > MAX_FACT_LEN:
            return {"ok": False, "reply": f"C'est trop long : {MAX_FACT_LEN} caractères maximum."}
        if not self._allowed("memory.write", "Nouveau souvenir"):
            return {"ok": False, "reply": "Action refusée."}
        with self._lock, self._conn() as c:
            if c.execute("SELECT COUNT(*) FROM facts").fetchone()[0] >= MAX_FACTS:
                return {"ok": False, "reply": "Ma mémoire est pleine : supprimez des souvenirs dans MEMORY CORE."}
            if c.execute("SELECT 1 FROM facts WHERE lower(text) = lower(?)", (text,)).fetchone():
                return {"ok": True, "reply": "Je le sais déjà."}
            c.execute("INSERT INTO facts (text, ts) VALUES (?, ?)", (text, time.time()))
        return {"ok": True, "reply": f"C'est noté : {text}."}

    def delete_fact(self, fact_id: int) -> dict:
        with self._lock, self._conn() as c:
            n = c.execute("DELETE FROM facts WHERE id = ?", (int(fact_id),)).rowcount
        return {"ok": n > 0, "reply": "Souvenir oublié." if n else "Souvenir introuvable."}

    def forget_matching(self, needle: str) -> dict:
        needle = needle.strip(" .").lower()
        hits = [f for f in self.facts() if needle and needle in f["text"].lower()]
        if not hits:
            return {"ok": False, "reply": "Je n'ai aucun souvenir correspondant."}
        if len(hits) > 1:
            return {"ok": False, "reply": f"{len(hits)} souvenirs correspondent : précisez, ou supprimez-les dans MEMORY CORE."}
        self.delete_fact(hits[0]["id"])
        return {"ok": True, "reply": f"J'ai oublié : {hits[0]['text']}."}

    def clear_facts(self) -> dict:
        if not self._allowed("memory.clear", "Effacer tous les souvenirs"):
            return {"ok": False, "reply": "Action refusée, je garde mes souvenirs."}
        with self._lock, self._conn() as c:
            c.execute("DELETE FROM facts")
        return {"ok": True, "reply": "J'ai tout oublié."}

    def describe_facts(self) -> dict:
        facts = self.facts()
        if not facts:
            return {"ok": True, "reply": "Je ne sais encore rien sur vous. Dites « souviens-toi que… »."}
        return {"ok": True, "reply": "Voici ce que je retiens : " + " ; ".join(f["text"] for f in facts[:10]) + "."}

    def prompt_block(self, limit_chars: int = 1500) -> str:
        out, size = [], 0
        for f in self.facts():
            if size + len(f["text"]) > limit_chars:
                break
            out.append("- " + f["text"]); size += len(f["text"])
        return "\n".join(out)

    # ---- tâches ----------------------------------------------------------------
    def tasks(self) -> list:
        with self._lock, self._conn() as c:
            return [{"id": r[0], "text": r[1], "done": bool(r[2])} for r in c.execute("SELECT id, text, done FROM tasks ORDER BY done, id")]

    def add_task(self, text: str) -> dict:
        text = " ".join(text.split()).strip(" .")
        if not text:
            return {"ok": False, "reply": "Quelle tâche dois-je ajouter ?"}
        if len(text) > MAX_TASK_LEN:
            return {"ok": False, "reply": f"C'est trop long : {MAX_TASK_LEN} caractères maximum."}
        if not self._allowed("task.manage", "Nouvelle tâche"):
            return {"ok": False, "reply": "Action refusée."}
        with self._lock, self._conn() as c:
            if c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] >= MAX_TASKS:
                return {"ok": False, "reply": "La liste est pleine : supprimez des tâches terminées."}
            c.execute("INSERT INTO tasks (text, ts) VALUES (?, ?)", (text, time.time()))
        return {"ok": True, "reply": f"Tâche ajoutée : {text}."}

    def toggle_task(self, task_id: int) -> dict:
        with self._lock, self._conn() as c:
            n = c.execute("UPDATE tasks SET done = 1 - done WHERE id = ?", (int(task_id),)).rowcount
        return {"ok": n > 0, "reply": "Tâche mise à jour." if n else "Tâche introuvable."}

    def delete_task(self, task_id: int) -> dict:
        with self._lock, self._conn() as c:
            n = c.execute("DELETE FROM tasks WHERE id = ?", (int(task_id),)).rowcount
        return {"ok": n > 0, "reply": "Tâche supprimée." if n else "Tâche introuvable."}

    def _find_open_task(self, ref: str):
        open_tasks = [t for t in self.tasks() if not t["done"]]
        ref = ref.strip(" .")
        if ref.isdigit():
            idx = int(ref) - 1
            return open_tasks[idx] if 0 <= idx < len(open_tasks) else None
        hits = [t for t in open_tasks if ref.lower() in t["text"].lower()]
        return hits[0] if len(hits) == 1 else None

    def complete_task(self, ref: str) -> dict:
        task = self._find_open_task(ref)
        if not task:
            return {"ok": False, "reply": "Je ne trouve pas cette tâche (donnez son numéro)."}
        self.toggle_task(task["id"])
        return {"ok": True, "reply": f"Tâche terminée : {task['text']}."}

    def remove_task_ref(self, ref: str) -> dict:
        task = self._find_open_task(ref)
        if not task:
            return {"ok": False, "reply": "Je ne trouve pas cette tâche (donnez son numéro)."}
        self.delete_task(task["id"])
        return {"ok": True, "reply": f"Tâche supprimée : {task['text']}."}

    def describe_tasks(self) -> dict:
        open_tasks = [t for t in self.tasks() if not t["done"]]
        if not open_tasks:
            return {"ok": True, "reply": "Vous n'avez aucune tâche en cours."}
        return {"ok": True, "reply": "Vos tâches : " + " ; ".join(f"{i}. {t['text']}" for i, t in enumerate(open_tasks[:10], 1)) + "."}

    # ---- commandes en langage naturel --------------------------------------------
    def execute(self, intent: dict) -> dict:
        kind, arg = intent["intent"], intent.get("arg", "")
        return {
            "remember": lambda: self.add_fact(arg),
            "recall": self.describe_facts,
            "forget": lambda: self.forget_matching(arg),
            "forget_all": self.clear_facts,
            "task_add": lambda: self.add_task(arg),
            "task_list": self.describe_tasks,
            "task_done": lambda: self.complete_task(arg),
            "task_remove": lambda: self.remove_task_ref(arg),
        }[kind]()


_PREFIX = re.compile(r"^\s*(?:hey |ok |dis )?jarvis[\s,:!.]*", re.I)
_I = re.I


def parse_memory(text: str):
    """Retourne {"intent": ..., "arg": ...} pour une commande mémoire ou tâche, sinon None."""
    t = _PREFIX.sub("", text).strip()
    if not t:
        return None
    if re.match(r"(?:oublie|efface)\s+(?:tout|toute ta m[ée]moire|tous (?:les|mes) souvenirs)\s*[.!]?$", t, _I):
        return {"intent": "forget_all"}
    m = re.match(r"(?:oublie)(?: que| le fait que)?\s+(.+)$", t, _I)
    if m:
        return {"intent": "forget", "arg": m.group(1)}
    m = re.match(r"(?:souviens[- ]toi|rappelle[- ]toi|retiens|m[ée]morise|n'oublie pas|note)\s+(?:bien\s+)?(?:que |qu'|de )(.+)$", t, _I)
    if m:
        return {"intent": "remember", "arg": m.group(1)}
    if re.search(r"(que sais[- ]tu|qu'est[- ]ce que tu sais|ce que tu sais).{0,25}(de moi|sur moi)|ce dont tu te souviens|mes souvenirs", t, _I):
        return {"intent": "recall"}
    m = re.match(r"(?:ajoute|rajoute|mets?)(?: moi)?\s+(?:une? )?(?:t[âa]che\s*:?\s*)?(.+?)\s+(?:[àa]|dans|sur) (?:ma |la |mes )?(?:liste|t[âa]ches)(?: de t[âa]ches| des t[âa]ches)?\s*[.!]?$", t, _I)
    if m:
        return {"intent": "task_add", "arg": m.group(1)}
    m = re.match(r"(?:ajoute|cr[ée]e|nouvelle)\s+(?:une? )?t[âa]che\s*:?\s*(.+)$", t, _I)
    if m:
        return {"intent": "task_add", "arg": m.group(1)}
    m = re.match(r"rappelle[- ]moi\s+(?:de |d')(.+)$", t, _I)
    if m:
        return {"intent": "task_add", "arg": m.group(1)}
    if re.search(r"(mes|ma|la) (?:liste de )?t[âa]ches?|qu'est[- ]ce que j'ai [àa] faire|quelles? (?:sont )?(?:mes )?t[âa]ches", t, _I) and not re.match(r"(?:ajoute|supprime|termine)", t, _I):
        return {"intent": "task_list"}
    m = re.match(r"(?:termine|finis|coche|valide)\s+(?:la )?t[âa]che\s*(?:n[°o]?\s*)?:?\s*(.+)$", t, _I)
    if m:
        return {"intent": "task_done", "arg": m.group(1)}
    m = re.match(r"(?:supprime|retire|enl[èe]ve)\s+(?:la )?t[âa]che\s*(?:n[°o]?\s*)?:?\s*(.+)$", t, _I)
    if m:
        return {"intent": "task_remove", "arg": m.group(1)}
    return None
