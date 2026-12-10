"""Système de permissions à trois niveaux.

SIMPLE    : exécutée directement.
SENSIBLE  : fenêtre de confirmation AUTORISER / REFUSER.
CRITIQUE  : confirmation supplémentaire (taper CONFIRMER).
INTERDIT  : jamais exécutée, quelle que soit la réponse de l'utilisateur.

Toute action inconnue est traitée comme CRITIQUE. Chaque décision est
enregistrée dans l'historique.
"""
import itertools
import threading
import time
from enum import Enum

from .history import History

CRITICAL_PHRASE = "CONFIRMER"


class Level(str, Enum):
    SIMPLE = "simple"
    SENSITIVE = "sensible"
    CRITICAL = "critique"
    FORBIDDEN = "interdit"


ACTION_LEVELS = {
    # Actions simples
    "time.read": Level.SIMPLE,
    "system.info": Level.SIMPLE,
    "web.search": Level.SIMPLE,
    "app.open": Level.SIMPLE,
    "folder.open": Level.SIMPLE,
    "volume.set": Level.SIMPLE,
    "memory.read": Level.SIMPLE,
    "task.manage": Level.SIMPLE,
    "memory.write": Level.SIMPLE,
    "ai.ask": Level.SIMPLE,
    # Actions sensibles
    "app.close": Level.SENSITIVE,
    "file.create_folder": Level.SENSITIVE,
    "file.copy": Level.SENSITIVE,
    "file.move": Level.SENSITIVE,
    "file.rename": Level.SENSITIVE,
    "file.read_personal": Level.SENSITIVE,
    "web.download": Level.SENSITIVE,
    "automation.run": Level.SENSITIVE,
    "network.change": Level.SENSITIVE,
    "message.send": Level.SENSITIVE,
    "brightness.set": Level.SENSITIVE,
    "memory.clear": Level.SENSITIVE,
    # Actions critiques
    "file.delete": Level.CRITICAL,
    "software.install": Level.CRITICAL,
    "system.settings": Level.CRITICAL,
    "script.run": Level.CRITICAL,
    "admin.action": Level.CRITICAL,
    "power.shutdown": Level.CRITICAL,
    # Jamais autorisées
    "security.disable": Level.FORBIDDEN,
    "uac.bypass": Level.FORBIDDEN,
    "registry.write": Level.FORBIDDEN,
}


def level_of(action: str) -> Level:
    return ACTION_LEVELS.get(action, Level.CRITICAL)


class _Request:
    def __init__(self, rid, action, level, details):
        self.id = rid
        self.action = action
        self.level = level
        self.details = details
        self.created = time.time()
        self.event = threading.Event()
        self.allowed = False
        self.reason = ""

    def public(self) -> dict:
        return {
            "id": self.id,
            "action": self.action,
            "level": self.level.value,
            "details": self.details,
            "created": self.created,
            "needs_phrase": self.level == Level.CRITICAL,
        }


class PermissionManager:
    def __init__(self, history: History, timeout: float = 60.0):
        self.history = history
        self.timeout = timeout
        self._ids = itertools.count(1)
        self._pending = {}
        self._lock = threading.Lock()
        self._emergency = False

    # ---- demande d'autorisation (appelée par les modules) -------------
    def request(self, action: str, details: str = "") -> bool:
        level = level_of(action)
        if level == Level.FORBIDDEN:
            self.history.add(action, level.value, details, "bloquée (interdite)")
            return False
        if self._emergency and action.startswith(("automation.", "script.")):
            self.history.add(action, level.value, details, "bloquée (arrêt d'urgence)")
            return False
        if level == Level.SIMPLE:
            self.history.add(action, level.value, details, "autorisée")
            return True

        req = _Request(next(self._ids), action, level, details)
        with self._lock:
            self._pending[req.id] = req
        answered = req.event.wait(self.timeout)
        with self._lock:
            self._pending.pop(req.id, None)
        if not answered:
            self.history.add(action, level.value, details, "refusée (délai dépassé)")
            return False
        outcome = "autorisée par l'utilisateur" if req.allowed else f"refusée ({req.reason or 'utilisateur'})"
        self.history.add(action, level.value, details, outcome)
        return req.allowed

    # ---- réponses de l'interface ---------------------------------------
    def pending(self) -> list:
        with self._lock:
            return [r.public() for r in self._pending.values()]

    def resolve(self, request_id: int, allow: bool, phrase: str = "") -> dict:
        with self._lock:
            req = self._pending.get(request_id)
        if req is None:
            return {"ok": False, "error": "Demande introuvable ou expirée."}
        if allow and req.level == Level.CRITICAL and phrase.strip() != CRITICAL_PHRASE:
            return {"ok": False, "error": f"Tape {CRITICAL_PHRASE} pour autoriser une action critique."}
        req.allowed = bool(allow)
        req.reason = "" if allow else "refus de l'utilisateur"
        req.event.set()
        return {"ok": True}

    # ---- arrêt d'urgence -----------------------------------------------
    def emergency_stop(self) -> None:
        self._emergency = True
        with self._lock:
            reqs = list(self._pending.values())
        for req in reqs:
            req.allowed = False
            req.reason = "arrêt d'urgence"
            req.event.set()
        self.history.add("emergency.stop", Level.SIMPLE.value, "Automatisations stoppées", "exécutée")

    def reset_emergency(self) -> None:
        self._emergency = False
        self.history.add("emergency.reset", Level.SIMPLE.value, "Automatisations réactivées", "exécutée")

    @property
    def emergency(self) -> bool:
        return self._emergency
