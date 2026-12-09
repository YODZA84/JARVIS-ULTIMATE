"""JARVIS ULTIMATE - point d'entrée.

Lancement :  python main.py            (interface graphique)
             python main.py --selftest (test sans interface)
"""
import sys

import psutil

from core import __version__, commands, config
from core.history import History
from core.paths import app_dir
from core.permissions import PermissionManager
from modules import system_monitor


class Api:
    """Fonctions appelables depuis l'interface (window.pywebview.api.*)."""

    def __init__(self):
        self._history = History()
        self._perm = PermissionManager(self._history)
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
        result = commands.handle(str(text))
        action = "time.read" if result["intent"] in ("time", "date") else "system.info"
        if result["intent"] is None:
            self._history.add("command.unknown", "simple", str(text), "non comprise")
        elif self._perm.request(action, f"Commande : {text}"):
            return result
        else:
            return {"intent": None, "reply": "Action refusée."}
        return result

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
    api = Api()
    print("JARVIS ULTIMATE", api.version())
    for text in ("Jarvis, quelle heure est-il ?", "quelle est la date", "combien de RAM ?",
                 "état du système", "ouvre Chrome"):
        print(f"> {text}\n  {api.run_command(text)['reply']}")
    print("Historique :", len(api.history()), "entrées")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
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
