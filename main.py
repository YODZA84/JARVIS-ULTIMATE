"""JARVIS ULTIMATE - point d'entrée.

Lancement :  python main.py            (interface graphique)
             python main.py --selftest (test sans interface)
"""
import sys

import psutil

from core import __version__, commands, config
from core.env import load_env
from core.history import History
from core.paths import app_dir
from core.permissions import PermissionManager
from modules import system_monitor
from modules.ai_core import AIEngine
from modules.app_control import FOLDERS, AppControl
from modules.memory_core import MemoryCore, parse_memory


class Api:
    """Fonctions appelables depuis l'interface (window.pywebview.api.*)."""

    def __init__(self):
        self._history = History()
        self._perm = PermissionManager(self._history)
        self._apps = AppControl(self._perm, config.load)
        self._memory = MemoryCore(self._perm)
        self._ai = AIEngine(config.load, self._memory)
        self._history.purge_older_than(config.load()["security"]["history_retention_days"])
        psutil.cpu_percent(interval=None)  # amorce la mesure CPU

    # --- informations générales
    def version(self):
        return __version__

    def system(self):
        return system_monitor.snapshot()

    def gpu(self):
        return system_monitor.gpu_info()

    # --- commandes texte / vocales
    def run_command(self, text):
        text = str(text)
        if not text.strip():
            return {"intent": None, "reply": "Je vous écoute."}
        mem = parse_memory(text)                      # souvenirs et tâches
        if mem:
            return {"intent": mem["intent"], "reply": self._memory.execute(mem)["reply"]}
        action = commands.parse_action(text)          # applications, dossiers, volume, fenêtres, web
        if action:
            return {"intent": action["intent"], "reply": self._apps.execute(action)["reply"]}
        result = commands.handle(text)                # heure, date, état du PC
        if result["intent"] is not None:
            kind = "time.read" if result["intent"] in ("time", "date") else "system.info"
            if self._perm.request(kind, f"Commande : {text}"):
                return result
            return {"intent": None, "reply": "Action refusée."}
        mode = config.load()["ai"]["mode"]            # sinon : conversation avec l'IA
        if not self._perm.request("ai.ask", f"Question envoyée à l'IA ({'locale' if mode == 'local' else 'distante'})"):
            return {"intent": None, "reply": "Action refusée."}
        return {"intent": "ai", "reply": self._ai.ask(text)["reply"]}

    # --- AI CORE
    def ai_status(self):
        return self._ai.status()

    def ai_reset(self):
        self._ai.reset()
        return True

    # --- MEMORY CORE
    def memory_facts(self):
        return self._memory.facts()

    def memory_add(self, text):
        return self._memory.add_fact(str(text))

    def memory_delete(self, fact_id):
        return self._memory.delete_fact(int(fact_id))

    def memory_clear(self):
        return self._memory.clear_facts()

    def tasks(self):
        return self._memory.tasks()

    def task_add(self, text):
        return self._memory.add_task(str(text))

    def task_toggle(self, task_id):
        return self._memory.toggle_task(int(task_id))

    def task_delete(self, task_id):
        return self._memory.delete_task(int(task_id))

    # --- APP CONTROL (boutons de l'interface)
    def apps(self):
        return self._apps.list_apps()

    def folders(self):
        labels = {"telechargements": "Téléchargements", "videos": "Vidéos"}
        return [labels.get(name, name.capitalize()) for name in FOLDERS]

    def open_app(self, name):
        return self._apps.open_app(str(name))

    def close_app(self, name):
        return self._apps.close_app(str(name))

    def open_folder(self, name):
        return self._apps.open_folder(str(name))

    def volume(self, action):
        if action not in ("up", "down", "mute"):
            return {"ok": False, "reply": "Action inconnue."}
        return self._apps.volume(action)

    def windows(self):
        return self._apps.windows()

    def focus_window(self, hwnd):
        return self._apps.focus_hwnd(int(hwnd))

    def add_custom_app(self, name, path):
        return self._apps.add_custom_app(str(name), str(path))

    def remove_custom_app(self, name):
        return self._apps.remove_custom_app(str(name))

    # --- permissions et historique
    def pending(self):
        return self._perm.pending()

    def resolve(self, request_id, allow, phrase=""):
        return self._perm.resolve(int(request_id), bool(allow), str(phrase))

    def history(self, limit=100):
        return self._history.recent(int(limit))

    def emergency_stop(self):
        self._perm.emergency_stop()
        return True

    def emergency_reset(self):
        self._perm.reset_emergency()
        return True

    def emergency_state(self):
        return self._perm.emergency

    # --- paramètres
    def get_settings(self):
        return config.load()

    def save_settings(self, settings):
        return config.save(settings)


def selftest() -> int:
    load_env()
    api = Api()
    print("JARVIS ULTIMATE", api.version())
    for text in ("Jarvis, quelle heure est-il ?", "quelle est la date", "combien de RAM ?",
                 "état du système", "ouvre Chrome", "souviens-toi que mon chien s'appelle Rex",
                 "que sais-tu de moi ?", "explique-moi ce qu'est la RAM"):
        print(f"> {text}\n  {api.run_command(text)['reply']}")
    print("Historique :", len(api.history()), "entrées")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    load_env()
    try:
        import webview
    except ImportError:
        print("pywebview n'est pas installé : pip install -r requirements.txt")
        return 1
    api = Api()
    ui = app_dir() / "ui" / "index.html"
    webview.create_window(
        "JARVIS ULTIMATE",
        url=str(ui),
        js_api=api,
        width=1280,
        height=800,
        min_size=(960, 620),
        background_color="#02070b",
    )
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
