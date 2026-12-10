"""Configuration utilisateur enregistrée en JSON (aucun secret dans le dépôt)."""
import json
import threading
from copy import deepcopy

from .paths import data_dir

DEFAULTS = {
    "language": "fr",
    "wake_word": "jarvis",
    "ai": {
        "mode": "local",          # "local" (Ollama / LM Studio sur ce PC) ou "remote"
        "local_base_url": "http://127.0.0.1:11434/v1",   # Ollama par défaut
        "local_model": "qwen2.5:1.5b",
        "remote_base_url": "",    # API compatible OpenAI, en https (facultatif)
        "remote_model": "",
        "use_memory": True,       # transmettre les souvenirs à l'IA pour personnaliser les réponses
        # La clé API se lit dans la variable d'environnement JARVIS_API_KEY (.env)
    },
    "voice": {
        "enabled": False,
        "gender": "female",       # "female" ou "male"
        "volume": 80,             # 0-100
        "speed": 1.0,             # 0.5-2.0
        "microphone_on": False,
    },
    "ui": {"animations": True, "fps": 30},
    "apps": {"custom": {}},         # applications ajoutées par l'utilisateur : {nom: chemin .exe/.lnk}
    "security": {
        "allowed_folders": [],    # dossiers où JARVIS peut agir sur des fichiers
        "history_retention_days": 90,
    },
}

_lock = threading.Lock()


def _merge(base: dict, extra: dict) -> dict:
    out = deepcopy(base)
    for key, value in (extra or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict) and out[key]:
            out[key] = _merge(out[key], value)
        elif key in out:
            out[key] = deepcopy(value)   # dictionnaire libre (ex. applications personnalisées) ou valeur simple
    return out


def _path():
    return data_dir() / "config.json"


def load() -> dict:
    with _lock:
        try:
            return _merge(DEFAULTS, json.loads(_path().read_text(encoding="utf-8")))
        except (FileNotFoundError, json.JSONDecodeError):
            return deepcopy(DEFAULTS)


def save(config: dict) -> dict:
    clean = _merge(DEFAULTS, config)
    clean["voice"]["volume"] = max(0, min(100, int(clean["voice"]["volume"])))
    clean["voice"]["speed"] = max(0.5, min(2.0, float(clean["voice"]["speed"])))
    if clean["voice"]["gender"] not in ("male", "female"):
        clean["voice"]["gender"] = "female"
    if clean["ai"]["mode"] not in ("local", "remote"):
        clean["ai"]["mode"] = "local"
    with _lock:
        _path().write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding="utf-8")
    return clean
