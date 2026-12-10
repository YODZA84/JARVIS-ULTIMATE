"""Lecture minimale d'un fichier .env (sans dépendance). Les variables déjà définies priment."""
import os

from .paths import app_dir, data_dir


def load_env() -> None:
    for folder in (data_dir(), app_dir()):
        path = folder / ".env"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value
