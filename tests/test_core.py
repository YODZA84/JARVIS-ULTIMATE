import threading
import time
from datetime import datetime

import pytest

from core import commands, config
from core.history import History
from core.permissions import CRITICAL_PHRASE, Level, PermissionManager, level_of
from modules import system_monitor


@pytest.fixture
def perm(tmp_path):
    return PermissionManager(History(tmp_path / "h.db"), timeout=3)


def _answer_later(perm, allow, phrase="", delay=0.2):
    def run():
        time.sleep(delay)
        pending = perm.pending()
        assert pending, "aucune demande en attente"
        perm.resolve(pending[0]["id"], allow, phrase)
    t = threading.Thread(target=run)
    t.start()
    return t


def test_levels():
    assert level_of("time.read") == Level.SIMPLE
    assert level_of("file.copy") == Level.SENSITIVE
    assert level_of("file.delete") == Level.CRITICAL
    assert level_of("inconnue.action") == Level.CRITICAL
    assert level_of("registry.write") == Level.FORBIDDEN


def test_simple_is_direct(perm):
    assert perm.request("time.read") is True
    assert perm.history.recent(1)[0]["outcome"] == "autorisée"


def test_forbidden_never_allowed(perm):
    assert perm.request("security.disable") is False
    assert perm.pending() == []


def test_sensitive_allow_and_deny(perm):
    t = _answer_later(perm, True)
    assert perm.request("file.copy", "a -> b") is True
    t.join()
    t = _answer_later(perm, False)
    assert perm.request("file.copy", "a -> b") is False
    t.join()


def test_critical_needs_phrase(perm):
    def run():
        time.sleep(0.2)
        rid = perm.pending()[0]["id"]
        assert perm.resolve(rid, True, "oui")["ok"] is False
        assert perm.resolve(rid, True, CRITICAL_PHRASE)["ok"] is True
    t = threading.Thread(target=run)
    t.start()
    assert perm.request("file.delete", "x.txt") is True
    t.join()


def test_timeout_denies(tmp_path):
    p = PermissionManager(History(tmp_path / "h.db"), timeout=0.3)
    assert p.request("file.move") is False
    assert "délai" in p.history.recent(1)[0]["outcome"]


def test_emergency_stop(perm):
    perm.emergency_stop()
    assert perm.request("automation.run") is False
    assert perm.request("time.read") is True
    perm.reset_emergency()
    assert perm.emergency is False


def test_commands():
    now = datetime(2026, 12, 8, 14, 5)
    assert commands.handle("Jarvis, quelle heure est-il ?", now)["reply"] == "Il est 14 heures 05."
    assert "mardi 8 décembre 2026" in commands.handle("quelle est la date", now)["reply"]
    assert commands.handle("combien de RAM utilise mon PC ?")["intent"] == "ram"
    assert commands.handle("ouvre Chrome")["intent"] is None


def test_history_purge(tmp_path):
    h = History(tmp_path / "h.db")
    h.add("a", "simple", "d", "ok")
    assert h.purge_older_than(0) in (0, 1)
    assert isinstance(h.recent(), list)


def test_config_clamps():
    saved = config.save({"voice": {"volume": 999, "speed": 9, "gender": "robot"}, "ai": {"mode": "x"}})
    assert saved["voice"]["volume"] == 100
    assert saved["voice"]["speed"] == 2.0
    assert saved["voice"]["gender"] == "female"
    assert saved["ai"]["mode"] == "local"
    assert config.load()["voice"]["volume"] == 100


def test_snapshot_keys():
    s = system_monitor.snapshot()
    for key in ("cpu_percent", "ram_percent", "ram_total_gb", "uptime_s"):
        assert key in s
    assert 0 <= s["ram_percent"] <= 100
