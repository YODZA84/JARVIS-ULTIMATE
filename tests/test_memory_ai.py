import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from core import commands, config
from core.history import History
from core.permissions import Level, PermissionManager, level_of
from modules.ai_core import AIEngine
from modules.memory_core import MemoryCore, parse_memory


# ---------------------------------------------------------------- mémoire
@pytest.fixture
def mem(tmp_path):
    perm = PermissionManager(History(tmp_path / "h.db"), timeout=0.4)
    return MemoryCore(perm, tmp_path / "m.db"), perm


def test_parse_memory():
    cases = {
        "Jarvis, souviens-toi que mon chien s'appelle Rex": ("remember", "mon chien s'appelle Rex"),
        "retiens que j'habite à Flers": ("remember", "j'habite à Flers"),
        "oublie que j'habite à Flers": ("forget", "j'habite à Flers"),
        "ajoute acheter du pain à ma liste de tâches": ("task_add", "acheter du pain"),
        "ajoute une tâche : appeler le médecin": ("task_add", "appeler le médecin"),
        "rappelle-moi de payer la facture": ("task_add", "payer la facture"),
        "termine la tâche 2": ("task_done", "2"),
        "supprime la tâche 1": ("task_remove", "1"),
    }
    for text, (intent, arg) in cases.items():
        got = parse_memory(text)
        assert got and got["intent"] == intent and got["arg"] == arg, text
    assert parse_memory("que sais-tu de moi ?")["intent"] == "recall"
    assert parse_memory("quelles sont mes tâches")["intent"] == "task_list"
    assert parse_memory("oublie tout")["intent"] == "forget_all"
    assert parse_memory("quelle heure est-il") is None
    assert parse_memory("ouvre Chrome") is None


def test_facts_crud(mem):
    m, _ = mem
    assert m.add_fact("mon chien s'appelle Rex")["ok"]
    assert m.add_fact("Mon chien s'appelle rex")["reply"] == "Je le sais déjà."
    assert len(m.facts()) == 1
    assert "Rex" in m.describe_facts()["reply"]
    assert m.forget_matching("chien")["ok"] and m.facts() == []
    assert m.add_fact("x" * 400)["ok"] is False


def test_clear_needs_permission(mem):
    m, perm = mem
    m.add_fact("un souvenir")
    assert m.clear_facts()["ok"] is False and len(m.facts()) == 1      # délai dépassé : refusé
    assert level_of("memory.clear") == Level.SENSITIVE

    def allow():
        time.sleep(0.1)
        perm.resolve(perm.pending()[0]["id"], True)
    t = threading.Thread(target=allow); t.start()
    assert m.clear_facts()["ok"] is True and m.facts() == []
    t.join()


def test_tasks(mem):
    m, _ = mem
    m.add_task("acheter du pain"); m.add_task("appeler le médecin")
    assert "1. acheter du pain" in m.describe_tasks()["reply"]
    assert m.complete_task("2")["ok"]
    assert [t["text"] for t in m.tasks() if not t["done"]] == ["acheter du pain"]
    assert m.complete_task("pain")["ok"]
    assert m.describe_tasks()["reply"] == "Vous n'avez aucune tâche en cours."
    assert m.complete_task("9")["ok"] is False


def test_questions_go_to_ai_not_pc_commands():
    assert commands.handle("explique-moi ce qu'est la RAM")["intent"] is None
    assert commands.handle("c'est quoi un processeur")["intent"] is None
    assert commands.handle("combien de RAM utilise mon PC ?")["intent"] == "ram"


# ---------------------------------------------------------------- IA (faux serveur local)
class _Handler(BaseHTTPRequestHandler):
    received = []
    reply = "Bonjour, je suis JARVIS."

    def log_message(self, *a): pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/v1/models":
            self._send(200, {"data": [{"id": "qwen2.5:1.5b"}]})
        else:
            self._send(404, {})

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Handler.received.append({"payload": payload, "auth": self.headers.get("Authorization"), "ua": self.headers.get("User-Agent")})
        if payload["model"] == "inconnu":
            return self._send(404, {"error": "model not found"})
        self._send(200, {"choices": [{"message": {"content": _Handler.reply}}]})


@pytest.fixture
def server():
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Handler.received.clear(); _Handler.reply = "Bonjour, je suis JARVIS."
    yield f"http://127.0.0.1:{srv.server_port}/v1"
    srv.shutdown()


def _engine(tmp_path, **ai):
    cfg = config.save({"ai": ai})
    perm = PermissionManager(History(tmp_path / "h2.db"))
    memory = MemoryCore(perm, tmp_path / "m2.db")
    return AIEngine(lambda: cfg, memory), memory


def test_local_ask_and_history(server, tmp_path):
    eng, memory = _engine(tmp_path, mode="local", local_base_url=server, local_model="qwen2.5:1.5b")
    memory.add_fact("mon chien s'appelle Rex")
    res = eng.ask("Salut")
    assert res == {"ok": True, "reply": "Bonjour, je suis JARVIS.", "mode": "local"}
    sent = _Handler.received[-1]["payload"]
    assert sent["messages"][0]["role"] == "system" and "Rex" in sent["messages"][0]["content"]
    assert _Handler.received[-1]["auth"] is None                  # pas de clé envoyée en local
    assert _Handler.received[-1]["ua"].startswith("JARVIS-ULTIMATE")
    eng.ask("Et toi ?")
    assert len(_Handler.received[-1]["payload"]["messages"]) == 4    # système + 1 échange + nouvelle question
    eng.reset(); assert eng.history == []


def test_memory_can_be_excluded(server, tmp_path):
    eng, memory = _engine(tmp_path, mode="local", local_base_url=server, local_model="qwen2.5:1.5b", use_memory=False)
    memory.add_fact("secret personnel")
    eng.ask("Salut")
    assert "secret" not in _Handler.received[-1]["payload"]["messages"][0]["content"]


def test_think_tags_removed(server, tmp_path):
    _Handler.reply = "<think>je réfléchis</think>Voici la réponse."
    eng, _ = _engine(tmp_path, mode="local", local_base_url=server, local_model="qwen2.5:1.5b")
    assert eng.ask("?")["reply"] == "Voici la réponse."


def test_missing_model_and_status(server, tmp_path):
    eng, _ = _engine(tmp_path, mode="local", local_base_url=server, local_model="inconnu")
    res = eng.ask("Salut")
    assert res["ok"] is False and "ollama pull inconnu" in res["reply"]
    assert eng.status()["ok"] is False
    ok, _ = _engine(tmp_path, mode="local", local_base_url=server, local_model="qwen2.5:1.5b")
    assert ok.status()["ok"] is True


def test_server_down_gives_help(tmp_path):
    eng, _ = _engine(tmp_path, mode="local", local_base_url="http://127.0.0.1:9/v1", local_model="x")
    res = eng.ask("Salut")
    assert res["ok"] is False and "Ollama" in res["reply"]


def test_local_mode_refuses_external_host(tmp_path):
    eng, _ = _engine(tmp_path, mode="local", local_base_url="https://api.exemple.com/v1", local_model="x")
    assert "cet ordinateur" in eng.ask("Salut")["reply"]


def test_remote_requires_https_and_key(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_API_KEY", raising=False)
    eng, _ = _engine(tmp_path, mode="remote", remote_base_url="http://api.exemple.com/v1", remote_model="m")
    assert "https" in eng.ask("Salut")["reply"]
    eng, _ = _engine(tmp_path, mode="remote", remote_base_url="https://api.exemple.com/v1", remote_model="m")
    assert "JARVIS_API_KEY" in eng.ask("Salut")["reply"]


def test_remote_sends_key_only_in_header(server, tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_API_KEY", "cle-de-test")
    eng, _ = _engine(tmp_path, mode="remote", remote_base_url=server, remote_model="m")   # loopback autorisé pour le test
    assert eng.ask("Salut")["ok"] is True
    assert _Handler.received[-1]["auth"] == "Bearer cle-de-test"
    assert "cle-de-test" not in json.dumps(_Handler.received[-1]["payload"])
    assert "cle-de-test" not in json.dumps(config.load())
