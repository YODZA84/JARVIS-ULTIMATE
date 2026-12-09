"""Couche d'accès à Windows (isolée pour pouvoir être testée avec une fausse implémentation).

Aucune commande shell n'est utilisée : les programmes sont lancés avec une liste
d'arguments (jamais une chaîne interprétée par cmd.exe).
"""
import os
import subprocess
import sys
import webbrowser

import psutil


class NotSupported(RuntimeError):
    """Fonction disponible uniquement sous Windows."""


def _require_windows():
    if sys.platform != "win32":
        raise NotSupported("Cette fonction est disponible uniquement sous Windows.")


class WindowsSystem:
    VK_VOLUME_MUTE, VK_VOLUME_DOWN, VK_VOLUME_UP = 0xAD, 0xAE, 0xAF

    # --- lancement -----------------------------------------------------
    def exists(self, path: str) -> bool:
        return os.path.exists(os.path.expandvars(path))

    def start(self, target: str) -> None:
        """Ouvre un programme, un dossier ou un protocole (ex. « spotify: »)."""
        _require_windows()
        os.startfile(os.path.expandvars(target))  # noqa: S606 (cible issue d'une liste autorisée)

    def start_cmd(self, args: list) -> None:
        _require_windows()
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen([os.path.expandvars(a) for a in args], creationflags=flags)  # noqa: S603

    def open_url(self, url: str) -> None:
        if not url.startswith(("https://", "http://")):
            raise ValueError("Adresse non autorisée.")
        webbrowser.open(url)

    # --- processus -----------------------------------------------------
    def kill_by_name(self, names: list) -> int:
        wanted = {n.lower() for n in names}
        count = 0
        for proc in psutil.process_iter(["name"]):
            try:
                if (proc.info["name"] or "").lower() in wanted:
                    proc.terminate()
                    count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return count

    def is_running(self, names: list) -> bool:
        wanted = {n.lower() for n in names}
        return any((p.info["name"] or "").lower() in wanted for p in psutil.process_iter(["name"]))

    # --- fenêtres ------------------------------------------------------
    def list_windows(self) -> list:
        """Fenêtres visibles : [{"hwnd": int, "title": str}]."""
        _require_windows()
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        found = []
        proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def callback(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value.strip()
                    if title and title not in ("Program Manager", "Paramètres"):
                        found.append({"hwnd": int(hwnd), "title": title})
            return True

        user32.EnumWindows(proc_type(callback), 0)
        return found

    def focus_window(self, hwnd: int) -> None:
        _require_windows()
        import ctypes

        user32 = ctypes.windll.user32
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)          # SW_RESTORE
        user32.keybd_event(0x12, 0, 0, 0)       # touche Alt : autorise le changement de premier plan
        user32.SetForegroundWindow(hwnd)
        user32.keybd_event(0x12, 0, 2, 0)

    # --- volume (touches multimédia) ------------------------------------
    def press_key(self, vk: int, times: int = 1) -> None:
        _require_windows()
        import ctypes

        user32 = ctypes.windll.user32
        for _ in range(max(1, int(times))):
            user32.keybd_event(vk, 0, 0, 0)
            user32.keybd_event(vk, 0, 2, 0)
