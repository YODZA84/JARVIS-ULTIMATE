"""SYSTEM MONITOR : CPU, RAM, disque, batterie, GPU, uptime."""
import json
import platform
import subprocess
import sys
import threading
import time

import psutil

_gpu_cache = {"value": None, "at": 0.0}
_gpu_lock = threading.Lock()


def _query_gpu_windows() -> list:
    """Interroge Windows via PowerShell (lent : le résultat est mis en cache)."""
    cmd = [
        "powershell", "-NoProfile", "-NonInteractive", "-Command",
        "Get-CimInstance Win32_VideoController | "
        "Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress",
    ]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=8, creationflags=flags)
        data = json.loads(out.stdout) if out.stdout.strip() else []
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return []
    if isinstance(data, dict):
        data = [data]
    return [
        {"name": g.get("Name") or "GPU inconnu", "driver": g.get("DriverVersion") or ""}
        for g in data
    ]


def gpu_info(max_age: float = 600.0) -> list:
    """Informations GPU disponibles (liste vide si indisponible)."""
    with _gpu_lock:
        fresh = _gpu_cache["value"] is not None and time.time() - _gpu_cache["at"] < max_age
        if fresh:
            return _gpu_cache["value"]
        value = _query_gpu_windows() if sys.platform == "win32" else []
        _gpu_cache.update(value=value, at=time.time())
        return value


def battery_info():
    try:
        b = psutil.sensors_battery()
    except (AttributeError, NotImplementedError):
        b = None
    if b is None:
        return None
    return {"percent": round(b.percent), "plugged": bool(b.power_plugged)}


def snapshot() -> dict:
    """Instantané léger, appelé régulièrement par l'interface."""
    mem = psutil.virtual_memory()
    try:
        disk = psutil.disk_usage("C:\\" if sys.platform == "win32" else "/")
        disk_d = {"percent": round(disk.percent), "used_gb": round(disk.used / 1e9, 1),
                  "total_gb": round(disk.total / 1e9, 1)}
    except OSError:
        disk_d = None
    return {
        "cpu_percent": round(psutil.cpu_percent(interval=None)),
        "cpu_cores": psutil.cpu_count(logical=True),
        "ram_percent": round(mem.percent),
        "ram_used_gb": round(mem.used / 1e9, 1),
        "ram_total_gb": round(mem.total / 1e9, 1),
        "disk": disk_d,
        "battery": battery_info(),
        "uptime_s": int(time.time() - psutil.boot_time()),
        "processes": len(psutil.pids()),
        "os": f"{platform.system()} {platform.release()}",
    }


def describe() -> str:
    """Résumé en français pour les réponses de JARVIS."""
    s = snapshot()
    parts = [
        f"Processeur à {s['cpu_percent']} %",
        f"mémoire {s['ram_used_gb']} Go sur {s['ram_total_gb']} Go ({s['ram_percent']} %)",
    ]
    if s["disk"]:
        parts.append(f"disque {s['disk']['percent']} % utilisé")
    return ", ".join(parts) + "."
