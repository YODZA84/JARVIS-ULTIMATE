"""Routeur de commandes en langage naturel (français).

Étape 1 : heure, date, CPU, RAM, disque, batterie, GPU, aide.
Les autres compétences (applications, fichiers, IA…) arrivent aux étapes suivantes.
"""
import re
import unicodedata
from datetime import datetime

from modules import system_monitor

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"^\s*(hey |ok |dis )?jarvis[\s,:!.]*", "", text)
    return re.sub(r"\s+", " ", text).strip(" .!?")


def format_time(now: datetime) -> str:
    return f"Il est {now.hour} heures {now.minute:02d}."


def format_date(now: datetime) -> str:
    return f"Nous sommes le {JOURS[now.weekday()]} {now.day} {MOIS[now.month - 1]} {now.year}."


def handle(text: str, now: datetime = None) -> dict:
    """Retourne {"intent": str|None, "reply": str}."""
    now = now or datetime.now()
    t = normalize(text)
    if not t:
        return {"intent": None, "reply": "Je vous écoute."}

    if re.search(r"\bheure\b|quelle heure", t):
        return {"intent": "time", "reply": format_time(now)}
    if re.search(r"\bdate\b|quel jour|on est le combien|quel jour sommes", t):
        return {"intent": "date", "reply": format_date(now)}
    if re.search(r"\bram\b|memoire", t):
        s = system_monitor.snapshot()
        return {"intent": "ram", "reply": f"Votre PC utilise {s['ram_used_gb']} Go de RAM sur "
                f"{s['ram_total_gb']} Go, soit {s['ram_percent']} %."}
    if re.search(r"\bcpu\b|processeur", t):
        s = system_monitor.snapshot()
        return {"intent": "cpu", "reply": f"Le processeur est utilisé à {s['cpu_percent']} % "
                f"sur {s['cpu_cores']} threads."}
    if re.search(r"\bdisque\b|stockage|espace", t):
        d = system_monitor.snapshot()["disk"]
        if not d:
            return {"intent": "disk", "reply": "Je ne peux pas lire l'état du disque."}
        return {"intent": "disk", "reply": f"Le disque est utilisé à {d['percent']} % "
                f"({d['used_gb']} Go sur {d['total_gb']} Go)."}
    if re.search(r"batterie|autonomie", t):
        b = system_monitor.battery_info()
        if not b:
            return {"intent": "battery", "reply": "Aucune batterie détectée : c'est un PC fixe."}
        etat = "en charge" if b["plugged"] else "sur batterie"
        return {"intent": "battery", "reply": f"Batterie à {b['percent']} %, {etat}."}
    if re.search(r"\bgpu\b|carte graphique|graphique", t):
        gpus = system_monitor.gpu_info()
        if not gpus:
            return {"intent": "gpu", "reply": "Je ne parviens pas à lire les informations GPU."}
        return {"intent": "gpu", "reply": "Carte graphique : " + ", ".join(g["name"] for g in gpus) + "."}
    if re.search(r"info(rmation)?s? systeme|etat du (pc|systeme)|diagnostic", t):
        return {"intent": "system", "reply": system_monitor.describe()}
    if re.search(r"\baide\b|que sais-tu|que peux-tu", t):
        return {"intent": "help", "reply": "Pour l'instant je donne l'heure, la date et l'état de votre PC "
                "(RAM, CPU, disque, batterie, GPU). Le contrôle des applications, la voix et l'IA "
                "arrivent aux prochaines étapes."}
    return {"intent": None, "reply": "Je ne connais pas encore cette commande. "
            "Le module AI CORE (conversation) sera ajouté à l'étape 4."}
