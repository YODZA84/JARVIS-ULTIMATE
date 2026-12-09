import threading
import time

import pytest

from core import commands, config
from core.history import History
from core.permissions import PermissionManager
from modules.app_control import AppControl


class FakeSystem:
    VK_VOLUME_MUTE, VK_VOLUME_DOWN, VK_VOLUME_UP = 1, 2, 3

    def __init__(self, existing=()):
        self.calls, self.existing = [], set(existing)
        self.wins = [{"hwnd": 11, "title": "YouTube - Google Chrome"}, {"hwnd": 22, "title": "Discord"}]

    def exists(self, p): return p in self.existing
    def start(self, t): self.calls.append(("start", t))
    def start_cmd(self, a): self.calls.append(("cmd", a))
    def open_url(self, u): self.calls.append(("url", u))
    def kill_by_name(self, n): self.calls.append(("kill", n)); return 1
    def list_windows(self): return self.wins
    def focus_window(self, h): self.calls.append(("focus", h))
    def press_key(self, vk, times=1): self.calls.append(("key", vk, times))


@pytest.fixture
def setup(tmp_path):
    perm = PermissionManager(History(tmp_path / "h.db"), timeout=0.4)
    sysm = FakeSystem()
    (tmp_path / "Downloads").mkdir()
    return perm, sysm, AppControl(perm, config.load, sysm, home=tmp_path)


def _allow(perm, allow=True):
    def run():
        time.sleep(0.1)
        perm.resolve(perm.pending()[0]["id"], allow)
    t = threading.Thread(target=run); t.start(); return t


def test_parse_action():
    cases = {
        "Jarvis, ouvre Google Chrome": ("open_app", "google chrome"),
        "lance Spotify": ("open_app", "spotify"),
        "ouvre mon dossier Téléchargements": ("open_folder", "telechargements"),
        "ferme Discord": ("close_app", "discord"),
        "bascule sur Chrome": ("switch_window", "chrome"),
        "cherche recettes de crêpes sur google": ("search", "recettes de crepes"),
    }
    for text, (intent, arg) in cases.items():
        got = commands.parse_action(text)
        assert got["intent"] == intent and got["arg"] == arg, text
    assert commands.parse_action("augmente le volume")["intent"] == "volume_up"
    assert commands.parse_action("baisse le son")["intent"] == "volume_down"
    assert commands.parse_action("coupe le son")["intent"] == "volume_mute"
    assert commands.parse_action("quelles applications sont ouvertes ?")["intent"] == "list_windows"
    assert commands.parse_action("quelle heure est-il") is None


def test_open_known_app(setup):
    perm, sysm, apps = setup
    assert apps.open_app("chrome")["ok"] is True
    assert ("start", "chrome.exe") in sysm.calls


def test_unknown_app_is_not_launched(setup):
    _, sysm, apps = setup
    res = apps.open_app("virus.exe")
    assert res["ok"] is False and sysm.calls == []


def test_close_needs_permission(setup):
    perm, sysm, apps = setup
    assert apps.close_app("discord")["ok"] is False           # délai dépassé : refusé
    assert not any(c[0] == "kill" for c in sysm.calls)
    t = _allow(perm)
    assert apps.close_app("discord")["ok"] is True
    t.join()
    assert ("kill", ["Discord.exe"]) in sysm.calls


def test_never_close_windows_components(setup):
    _, sysm, apps = setup
    res = apps.close_app("explorateur")
    assert res["ok"] is False and "Windows" in res["reply"]
    assert sysm.calls == []


def test_open_folder_and_unknown_folder(setup, tmp_path):
    _, sysm, apps = setup
    assert apps.open_folder("telechargements")["ok"] is True
    assert ("start", str(tmp_path / "Downloads")) in sysm.calls
    assert apps.open_folder("windows")["ok"] is False


def test_volume(setup):
    _, sysm, apps = setup
    apps.volume("up")
    assert ("key", 3, 5) in sysm.calls


def test_switch_window(setup):
    _, sysm, apps = setup
    assert apps.switch_window("chrome")["ok"] is True
    assert ("focus", 11) in sysm.calls
    assert apps.switch_window("photoshop")["ok"] is False


def test_search_and_site(setup):
    _, sysm, apps = setup
    apps.search("météo flers")
    assert sysm.calls[-1][1].startswith("https://www.google.com/search?q=")
    apps.open_app("youtube")
    assert ("url", "https://www.youtube.com") in sysm.calls


def test_custom_apps(setup):
    perm, sysm, apps = setup
    sysm.existing.add(r"C:\Jeux\mon jeu.exe")
    assert apps.add_custom_app("Mon Jeu", r"C:\Jeux\mon jeu.exe")["ok"] is True
    assert apps.add_custom_app("Mauvais", r"C:\x\script.bat")["ok"] is False
    assert apps.add_custom_app("Introuvable", r"C:\nope.exe")["ok"] is False
    assert apps.open_app("mon jeu")["ok"] is True
    assert ("start", r"C:\Jeux\mon jeu.exe") in sysm.calls
    assert apps.remove_custom_app("Mon Jeu")["ok"] is True
    assert apps.open_app("mon jeu")["ok"] is False
