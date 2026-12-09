"""Chemins de l'application (compatibles avec une version compilée en .exe)."""
import os
import sys
from pathlib import Path


def app_dir() -> Path:
    """Dossier contenant les ressources (ui/, etc.)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Dossier des données utilisateur (config, historique, mémoire, modèles).

    Version compilée : %APPDATA%/JARVIS-ULTIMATE. Mode développement : ./data
    Le dossier peut être redéfini avec la variable JARVIS_DATA_DIR.
    """
    override = os.environ.get("JARVIS_DATA_DIR")
    if override:
        path = Path(override)
    elif getattr(sys, "frozen", False):
        base = os.environ.get("APPDATA") or str(Path.home())
        path = Path(base) / "JARVIS-ULTIMATE"
    else:
        path = app_dir() / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path
