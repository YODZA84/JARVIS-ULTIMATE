"""APP CONTROL : applications, dossiers, volume, fenêtres et sites web.

Règles de sécurité :
- seules les applications de la liste autorisée (ci-dessous + celles ajoutées par
  l'utilisateur) peuvent être lancées ;
- fermer une application demande une autorisation (action sensible) ;
- l'Explorateur et le Gestionnaire des tâches ne peuvent jamais être fermés ;
- aucune chaîne n'est transmise à un interpréteur de commandes.
"""
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote_plus

from . import winsys

VOLUME_STEPS = 5   # chaque pression change le volume d'environ 2 %

# nom affiché -> {alias, lancement, processus fermables}
# lancement : liste d'options essayées dans l'ordre :
#   ("path", chemin) : utilisé si le fichier existe ; ("exe", nom) / ("uri", uri) : ouverture via Windows ;
#   ("cmd", [arguments]) : lancement direct avec arguments
BUILTIN_APPS = {
    "Google Chrome": {"aliases": ["chrome", "google chrome", "google"], "launch": [("exe", "chrome.exe")], "procs": ["chrome.exe"]},
    "Microsoft Edge": {"aliases": ["edge", "microsoft edge"], "launch": [("exe", "msedge.exe")], "procs": ["msedge.exe"]},
    "Firefox": {"aliases": ["firefox", "mozilla"], "launch": [("exe", "firefox.exe")], "procs": ["firefox.exe"]},
    "Opera GX": {"aliases": ["opera gx", "opera", "gx"], "launch": [
        ("path", r"%LOCALAPPDATA%\Programs\Opera GX\opera.exe"), ("path", r"%LOCALAPPDATA%\Programs\Opera\opera.exe"),
        ("exe", "opera.exe")], "procs": ["opera.exe"]},
    "Spotify": {"aliases": ["spotify"], "launch": [("path", r"%APPDATA%\Spotify\Spotify.exe"), ("uri", "spotify:")], "procs": ["Spotify.exe"]},
    "Discord": {"aliases": ["discord"], "launch": [("cmd", [r"%LOCALAPPDATA%\Discord\Update.exe", "--processStart", "Discord.exe"])], "procs": ["Discord.exe"]},
    "Steam": {"aliases": ["steam"], "launch": [("uri", "steam:")], "procs": ["steam.exe"]},
    "Bloc-notes": {"aliases": ["bloc-notes", "bloc notes", "blocnotes", "notepad"], "launch": [("exe", "notepad.exe")], "procs": ["notepad.exe"]},
    "Calculatrice": {"aliases": ["calculatrice", "calculette", "calc"], "launch": [("exe", "calc.exe")], "procs": ["CalculatorApp.exe", "calc.exe"]},
    "Paint": {"aliases": ["paint"], "launch": [("exe", "mspaint.exe")], "procs": ["mspaint.exe"]},
    "Word": {"aliases": ["word"], "launch": [("exe", "winword.exe")], "procs": ["WINWORD.EXE"]},
    "Excel": {"aliases": ["excel"], "launch": [("exe", "excel.exe")], "procs": ["EXCEL.EXE"]},
    "Explorateur de fichiers": {"aliases": ["explorateur", "explorateur de fichiers", "explorer"], "launch": [("exe", "explorer.exe")], "procs": []},
    "Gestionnaire des tâches": {"aliases": ["gestionnaire des taches", "gestionnaire de taches", "task manager"], "launch": [("exe", "taskmgr.exe")], "procs": []},
}

SITES = {
    "youtube": "https://www.youtube.com", "google": "https://www.google.com", "gmail": "https://mail.google.com",
    "twitch": "https://www.twitch.tv", "netflix": "https://www.netflix.com", "github": "https://github.com",
    "facebook": "https://www.facebook.com", "instagram": "https://www.instagram.com", "twitter": "https://x.com",
    "reddit": "https://www.reddit.com", "wikipedia": "https://fr.wikipedia.org", "discord web": "https://discord.com/app",
}

# nom parlé -> dossiers possibles dans le dossier utilisateur
FOLDERS = {
    "telechargements": ["Downloads", "Téléchargements"],
    "documents": ["Documents", r"OneDrive\Documents"],
    "bureau": ["Desktop", r"OneDrive\Desktop", r"OneDrive\Bureau"],
    "images": ["Pictures", "Images", r"OneDrive\Pictures", r"OneDrive\Images"],
    "musique": ["Music", "Musique"],
    "videos": ["Videos", "Vidéos"],
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text.replace("'", " ")).strip()


class AppControl:
    def __init__(self, perm, config_loader, system=None, home=None):
        self.perm = perm
        self._config = config_loader
        self.sys = system or winsys.WindowsSystem()
        self.home = Path(home) if home else Path.home()

    # ---- catalogue d'applications ---------------------------------------
    def catalog(self) -> dict:
        apps = dict(BUILTIN_APPS)
        for name, path in (self._config().get("apps", {}).get("custom", {}) or {}).items():
            apps[name] = {"aliases": [norm(name)], "launch": [("path", path)], "procs": [Path(path).name], "custom": True}
        return apps

    def find_app(self, spoken: str):
        key = norm(spoken)
        best = None
        for name, info in self.catalog().items():
            for alias in [norm(name)] + [norm(a) for a in info["aliases"]]:
                if key == alias:
                    return name, info
                if re.search(rf"\b{re.escape(alias)}\b", key) and (best is None or len(alias) > best[2]):
                    best = (name, info, len(alias))
        return (best[0], best[1]) if best else (None, None)

    def list_apps(self) -> list:
        return [{"name": n, "custom": bool(i.get("custom")), "closable": bool(i["procs"])} for n, i in self.catalog().items()]

    # ---- exécution commune ------------------------------------------------
    def _guard(self, fn):
        try:
            return fn()
        except winsys.NotSupported as exc:
            return {"ok": False, "reply": str(exc)}
        except OSError:
            return {"ok": False, "reply": "Windows n'a pas pu exécuter cette action."}

    # ---- applications -------------------------------------------------------
    def open_app(self, spoken: str) -> dict:
        name, info = self.find_app(spoken)
        if not name:
            return self.open_site(spoken) if norm(spoken) in SITES else {
                "ok": False, "reply": f"Je ne connais pas « {spoken} ». Ajoutez cette application dans APP CONTROL."}
        if not self.perm.request("app.open", f"Ouvrir {name}"):
            return {"ok": False, "reply": "Action refusée."}

        def run():
            for kind, value in info["launch"]:
                if kind == "path":
                    if self.sys.exists(value):
                        self.sys.start(value)
                        return {"ok": True, "reply": f"J'ouvre {name}."}
                elif kind == "cmd":
                    if self.sys.exists(value[0]):
                        self.sys.start_cmd(value)
                        return {"ok": True, "reply": f"J'ouvre {name}."}
                else:
                    try:
                        self.sys.start(value)
                        return {"ok": True, "reply": f"J'ouvre {name}."}
                    except (OSError, FileNotFoundError):
                        continue
            return {"ok": False, "reply": f"{name} ne semble pas installé sur ce PC."}
        return self._guard(run)

    def close_app(self, spoken: str) -> dict:
        name, info = self.find_app(spoken)
        if not name:
            return {"ok": False, "reply": f"Je ne connais pas « {spoken} »."}
        if not info["procs"]:
            return {"ok": False, "reply": f"Je ne ferme jamais {name} : c'est un composant de Windows."}
        if not self.perm.request("app.close", f"Fermer {name} (travail non enregistré perdu)"):
            return {"ok": False, "reply": "Action refusée, je ne ferme rien."}

        def run():
            n = self.sys.kill_by_name(info["procs"])
            return {"ok": n > 0, "reply": f"{name} fermé." if n else f"{name} n'est pas ouvert."}
        return self._guard(run)

    # ---- dossiers ---------------------------------------------------------------
    def _folder_path(self, spoken: str):
        key = norm(spoken)
        key = re.sub(r"^(mon |mes |le |la |les |l |du |de |dossier |le dossier )+", "", key).strip()
        key = re.sub(r"^(dossier )", "", key)
        names = FOLDERS.get(key)
        if names is None:
            for allowed in self._config().get("security", {}).get("allowed_folders", []):
                if norm(Path(allowed).name) == key:
                    return Path(allowed)
            return None
        for rel in names:
            path = self.home / rel
            if path.exists():
                return path
        return self.home / names[0]

    def open_folder(self, spoken: str) -> dict:
        path = self._folder_path(spoken)
        if path is None:
            return {"ok": False, "reply": f"Je ne connais pas le dossier « {spoken} »."}
        if not self.perm.request("folder.open", str(path)):
            return {"ok": False, "reply": "Action refusée."}
        return self._guard(lambda: (self.sys.start(str(path)), {"ok": True, "reply": f"J'ouvre le dossier {path.name}."})[1])

    # ---- volume ---------------------------------------------------------------------
    def volume(self, action: str) -> dict:
        keys = {"up": (self.sys.VK_VOLUME_UP, VOLUME_STEPS, "Volume augmenté."),
                "down": (self.sys.VK_VOLUME_DOWN, VOLUME_STEPS, "Volume baissé."),
                "mute": (self.sys.VK_VOLUME_MUTE, 1, "Son coupé ou rétabli.")}
        vk, times, reply = keys[action]
        if not self.perm.request("volume.set", f"Volume : {action}"):
            return {"ok": False, "reply": "Action refusée."}
        return self._guard(lambda: (self.sys.press_key(vk, times), {"ok": True, "reply": reply})[1])

    # ---- fenêtres --------------------------------------------------------------------
    def windows(self) -> list:
        try:
            return self.sys.list_windows()
        except winsys.NotSupported:
            return []

    def switch_window(self, spoken: str) -> dict:
        name, info = self.find_app(spoken)
        needles = {norm(spoken)} | ({norm(name)} | {norm(a) for a in info["aliases"]} if name else set())
        for win in self.windows():
            title = norm(win["title"])
            if any(n and n in title for n in needles):
                if not self.perm.request("app.open", f"Passer sur la fenêtre : {win['title'][:60]}"):
                    return {"ok": False, "reply": "Action refusée."}
                return self._guard(lambda w=win: (self.sys.focus_window(w["hwnd"]), {"ok": True, "reply": f"Je passe sur {w['title'][:50]}."})[1])
        return {"ok": False, "reply": f"Aucune fenêtre « {spoken} » n'est ouverte."}

    def focus_hwnd(self, hwnd: int) -> dict:
        if not self.perm.request("app.open", "Passer sur une fenêtre ouverte"):
            return {"ok": False, "reply": "Action refusée."}
        return self._guard(lambda: (self.sys.focus_window(int(hwnd)), {"ok": True, "reply": "Fenêtre au premier plan."})[1])

    def describe_windows(self) -> dict:
        titles = [w["title"][:40] for w in self.windows()][:8]
        if not titles:
            return {"ok": True, "reply": "Je ne vois aucune fenêtre ouverte."}
        return {"ok": True, "reply": "Fenêtres ouvertes : " + ", ".join(titles) + "."}

    # ---- web --------------------------------------------------------------------------
    def open_site(self, spoken: str) -> dict:
        url = SITES.get(norm(spoken))
        if not url:
            return {"ok": False, "reply": f"Je ne connais pas le site « {spoken} »."}
        if not self.perm.request("web.search", f"Ouvrir {url}"):
            return {"ok": False, "reply": "Action refusée."}
        return self._guard(lambda: (self.sys.open_url(url), {"ok": True, "reply": f"J'ouvre {spoken}."})[1])

    def search(self, query: str) -> dict:
        query = query.strip()
        if not query:
            return {"ok": False, "reply": "Que dois-je chercher ?"}
        if not self.perm.request("web.search", f"Recherche : {query}"):
            return {"ok": False, "reply": "Action refusée."}
        url = "https://www.google.com/search?q=" + quote_plus(query)
        return self._guard(lambda: (self.sys.open_url(url), {"ok": True, "reply": f"Je cherche « {query} »."})[1])

    # ---- point d'entrée pour les intentions --------------------------------------------
    def execute(self, intent: dict) -> dict:
        kind, arg = intent["intent"], intent.get("arg", "")
        return {
            "open_app": lambda: self._open_any(arg),
            "close_app": lambda: self.close_app(arg),
            "open_folder": lambda: self.open_folder(arg),
            "volume_up": lambda: self.volume("up"),
            "volume_down": lambda: self.volume("down"),
            "volume_mute": lambda: self.volume("mute"),
            "switch_window": lambda: self.switch_window(arg),
            "list_windows": self.describe_windows,
            "search": lambda: self.search(arg),
        }[kind]()

    def _open_any(self, spoken: str) -> dict:
        """« ouvre X » : dossier connu, application, puis site."""
        if self._folder_path(spoken) is not None and norm(spoken).split(" ")[-1] in FOLDERS:
            return self.open_folder(spoken)
        return self.open_app(spoken)

    # ---- liste personnalisée --------------------------------------------------------------
    def add_custom_app(self, name: str, path: str) -> dict:
        from core import config

        name, path = name.strip(), path.strip().strip('"')
        if not name or len(name) > 40 or not re.fullmatch(r"[\w .+&'-]+", name):
            return {"ok": False, "reply": "Nom invalide."}
        if Path(path).suffix.lower() not in (".exe", ".lnk"):
            return {"ok": False, "reply": "Seuls les fichiers .exe ou .lnk peuvent être ajoutés."}
        if not self.sys.exists(path):
            return {"ok": False, "reply": "Ce fichier est introuvable."}
        cfg = config.load()
        cfg["apps"]["custom"][name] = path
        config.save(cfg)
        self.perm.history.add("app.whitelist_add", "simple", f"{name} -> {path}", "ajoutée par l'utilisateur")
        return {"ok": True, "reply": f"{name} ajouté à la liste."}

    def remove_custom_app(self, name: str) -> dict:
        from core import config

        cfg = config.load()
        if name not in cfg["apps"]["custom"]:
            return {"ok": False, "reply": "Application introuvable."}
        del cfg["apps"]["custom"][name]
        config.save(cfg)
        self.perm.history.add("app.whitelist_remove", "simple", name, "retirée par l'utilisateur")
        return {"ok": True, "reply": f"{name} retiré de la liste."}
