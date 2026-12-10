"""AI CORE : conversation avec une IA locale (Ollama / LM Studio) ou distante (API compatible OpenAI).

- Mode local  : serveur sur CETTE machine uniquement (127.0.0.1). Rien ne sort du PC.
- Mode distant: l'adresse doit être en https ; la clé API vient de la variable
  d'environnement JARVIS_API_KEY (fichier .env), jamais de la configuration.
Aucun modèle n'est téléchargé par JARVIS.
"""
import json
import os
import re
import socket
import urllib.error
import urllib.request
from datetime import datetime
from urllib.parse import urlparse

from core.commands import JOURS, MOIS

MAX_TURNS = 8          # nombre d'échanges gardés en contexte
MAX_TOKENS = 400           # IA locale : réponses courtes (CPU)
MAX_TOKENS_REMOTE = 1500   # IA distante : de la marge, car certains modèles « réfléchissent » avant de répondre
LOOPBACK = {"localhost", "127.0.0.1", "::1"}

OLLAMA_HELP = ("Je n'arrive pas à joindre l'IA locale. Installez Ollama (ollama.com), puis téléchargez un "
               "modèle léger, par exemple : ollama pull qwen2.5:1.5b. Détails dans le README.")


class AIError(Exception):
    pass


class AIEngine:
    def __init__(self, config_loader, memory=None, now_fn=datetime.now):
        self._config = config_loader
        self.memory = memory
        self._now = now_fn
        self.history = []

    # ---- configuration ----------------------------------------------------------
    def _endpoint(self) -> dict:
        ai = self._config()["ai"]
        mode = ai["mode"]
        base = (ai["local_base_url"] if mode == "local" else ai["remote_base_url"]).strip().rstrip("/")
        model = (ai["local_model"] if mode == "local" else ai["remote_model"]).strip()
        if not base:
            raise AIError("Aucune adresse d'IA n'est configurée (SETTINGS).")
        parsed = urlparse(base)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or not host:
            raise AIError("Adresse d'IA invalide.")
        if mode == "local" and host not in LOOPBACK:
            raise AIError("Le mode local n'accepte que cet ordinateur (127.0.0.1). Utilisez le mode distant pour un serveur externe.")
        if mode == "remote" and parsed.scheme != "https" and host not in LOOPBACK:
            raise AIError("Le mode distant exige une adresse en https pour protéger votre clé API.")
        if not model:
            raise AIError("Aucun nom de modèle n'est configuré (SETTINGS).")
        key = os.environ.get("JARVIS_API_KEY", "") if mode == "remote" else ""
        if mode == "remote" and not key:
            raise AIError("Mode distant : ajoutez JARVIS_API_KEY dans le fichier .env.")
        return {"mode": mode, "base": base, "model": model, "key": key, "use_memory": bool(ai.get("use_memory", True))}

    def system_prompt(self, use_memory: bool = True) -> str:
        now = self._now()
        parts = [
            "Tu es JARVIS, l'assistant personnel installé sur le PC de l'utilisateur. "
            "Réponds toujours en français, de façon claire et brève (trois phrases au maximum, sauf demande contraire). "
            "Tu peux expliquer des problèmes informatiques, aider à programmer et résumer des informations. "
            "Tu ne peux pas agir sur le PC dans cette réponse : ne prétends jamais avoir ouvert, supprimé ou modifié quoi que ce soit. "
            "Si l'utilisateur veut une action, indique-lui la commande à dire (par exemple « ouvre Chrome »). "
            "Si tu ne sais pas, dis-le.",
            f"Nous sommes le {JOURS[now.weekday()]} {now.day} {MOIS[now.month - 1]} {now.year}, il est {now.hour} h {now.minute:02d}.",
        ]
        if use_memory and self.memory is not None:
            block = self.memory.prompt_block()
            if block:
                parts.append("Informations que l'utilisateur t'a demandé de retenir :\n" + block)
        return "\n\n".join(parts)

    # ---- appels HTTP ----------------------------------------------------------------
    def _request(self, ep: dict, path: str, payload=None, timeout: int = 30):
        # Un User-Agent explicite évite le blocage de « Python-urllib » par certains services (Cloudflare)
        headers = {"Content-Type": "application/json", "User-Agent": "JARVIS-ULTIMATE/0.3 (+https://github.com/YODZA84/JARVIS-ULTIMATE)"}
        if ep["key"]:
            headers["Authorization"] = "Bearer " + ep["key"]
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(ep["base"] + path, data=data, headers=headers, method="POST" if data else "GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:   # noqa: S310 (schéma http/https vérifié)
            return json.loads(resp.read().decode("utf-8"))

    def _explain(self, ep: dict, exc: Exception) -> str:
        local = ep["mode"] == "local"
        if isinstance(exc, urllib.error.HTTPError):
            if exc.code in (401, 403):
                return "L'IA a refusé la clé API. Vérifiez JARVIS_API_KEY dans le fichier .env."
            if exc.code == 404:
                return (f"Le modèle « {ep['model']} » est introuvable. " +
                        (f"Téléchargez-le avec : ollama pull {ep['model']}" if local else "Vérifiez son nom dans SETTINGS."))
            if exc.code == 429:
                return "L'IA distante limite les requêtes : réessayez dans un moment."
            return f"L'IA a répondu avec une erreur ({exc.code})."
        if isinstance(exc, (socket.timeout, TimeoutError)):
            return "L'IA met trop de temps à répondre. Essayez un modèle plus léger."
        if isinstance(exc, urllib.error.URLError):
            if isinstance(exc.reason, (socket.timeout, TimeoutError)):
                return "L'IA met trop de temps à répondre. Essayez un modèle plus léger."
            return OLLAMA_HELP if local else "Impossible de joindre l'IA distante : vérifiez l'adresse et votre connexion."
        return "Réponse de l'IA illisible."

    # ---- API publique -------------------------------------------------------------------
    def ask(self, text: str) -> dict:
        text = text.strip()
        try:
            ep = self._endpoint()
        except AIError as exc:
            return {"ok": False, "reply": str(exc), "mode": None}
        messages = [{"role": "system", "content": self.system_prompt(ep["use_memory"])}]
        messages += self.history[-2 * MAX_TURNS:]
        messages.append({"role": "user", "content": text})
        payload = {"model": ep["model"], "messages": messages, "max_tokens": MAX_TOKENS if ep["mode"] == "local" else MAX_TOKENS_REMOTE, "temperature": 0.5, "stream": False}
        try:
            data = self._request(ep, "/chat/completions", payload, timeout=180 if ep["mode"] == "local" else 60)
            reply = data["choices"][0]["message"]["content"]
        except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            return {"ok": False, "reply": self._explain(ep, exc), "mode": ep["mode"]}
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
            return {"ok": False, "reply": "Réponse de l'IA illisible.", "mode": ep["mode"]}
        reply = re.sub(r"<think>.*?</think>", "", reply or "", flags=re.S).strip()
        if not reply:
            return {"ok": False, "reply": "L'IA n'a rien répondu.", "mode": ep["mode"]}
        self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": reply}]
        self.history = self.history[-2 * MAX_TURNS:]
        return {"ok": True, "reply": reply, "mode": ep["mode"]}

    def status(self) -> dict:
        """Teste la connexion et la présence du modèle (rapide, sans question à l'IA)."""
        try:
            ep = self._endpoint()
        except AIError as exc:
            return {"ok": False, "mode": None, "reply": str(exc)}
        try:
            data = self._request(ep, "/models", timeout=6)
            names = [m.get("id", "") for m in data.get("data", [])]
        except Exception as exc:  # noqa: BLE001 : toute erreur réseau devient un message clair
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (404, 405):
                return {"ok": True, "mode": ep["mode"], "reply": f"Serveur joignable ({ep['mode']}). Impossible de lister les modèles."}
            return {"ok": False, "mode": ep["mode"], "reply": self._explain(ep, exc)}
        wanted = ep["model"]
        found = any(n == wanted or n.startswith(wanted + ":") or n == wanted + ":latest" for n in names)
        if names and not found:
            tip = f" Téléchargez-le avec : ollama pull {wanted}" if ep["mode"] == "local" else ""
            return {"ok": False, "mode": ep["mode"], "reply": f"Serveur joignable, mais le modèle « {wanted} » n'est pas installé.{tip}"}
        label = "locale" if ep["mode"] == "local" else "distante"
        return {"ok": True, "mode": ep["mode"], "reply": f"IA {label} prête (modèle {wanted})."}

    def reset(self) -> None:
        self.history = []
