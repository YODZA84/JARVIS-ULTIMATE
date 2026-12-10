"""Routeur de commandes en langage naturel (français).

handle()       : heure, date, CPU, RAM, disque, batterie, GPU, aide.
parse_action() : actions sur le PC (applications, dossiers, volume, fenêtres, recherche).
L'IA conversationnelle arrive à l'étape 4.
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


# Questions de culture générale : elles vont à l'IA, pas aux commandes de mesure du PC
EXPLAIN = re.compile(r"^(explique|expliquer|c['’ ]?est quoi|qu['’ ]?est[- ]ce|pourquoi|comment|a quoi sert|definis|raconte|peux[- ]tu|pourrais[- ]tu|qui est|dis[- ]moi (pourquoi|comment))")
OWN_PC = re.compile(r"\b(mon|ma|mes|j['’ ]?ai|utilise|reste|libre)\b")

ART = r"(?:l |le |la |les |mon |ma |mes |un |une |du |de la |des )*"


def parse_action(text: str):
    """Retourne {"intent": ..., "arg": ...} pour une action sur le PC, sinon None."""
    t = normalize(text)
    if not t:
        return None
    if re.search(r"(coupe|mets? en sourdine|desactive).{0,12}(son|volume)|\bmute\b|\bmuet\b|remets? le son", t):
        return {"intent": "volume_mute"}
    if re.search(r"(augmente|monte|plus fort|hausse|remonte).{0,15}(volume|son)|(volume|son).{0,10}(plus fort|plus haut)", t):
        return {"intent": "volume_up"}
    if re.search(r"(baisse|diminue|descends?|reduis).{0,15}(volume|son)|(volume|son).{0,10}(moins fort|plus bas)", t):
        return {"intent": "volume_down"}
    if re.search(r"(quelles?|liste).{0,25}(applications?|fenetres?|programmes?).{0,20}(ouvertes?|actives?|lancees?)|fenetres? ouvertes?", t):
        return {"intent": "list_windows"}
    m = re.match(rf"(?:bascule|passe|va|retourne|mets?)(?: moi)?(?: sur| vers| a| au premier plan)? {ART}(?:fenetre )?(.+?)(?: au premier plan)?$", t)
    if m and re.match(r"(bascule|passe sur|passe vers|va sur|va vers|retourne sur|mets? .+ au premier plan)", t):
        return {"intent": "switch_window", "arg": m.group(1)}
    m = re.match(rf"(?:ferme|fermer|quitte|quitter|arrete|stoppe)(?: moi)? {ART}(.+)$", t)
    if m:
        return {"intent": "close_app", "arg": m.group(1)}
    m = re.match(rf"(?:ouvre|ouvrir|lance|lancer|demarre|demarrer|execute|va sur|affiche)(?: moi)? {ART}(.+)$", t)
    if m:
        target = m.group(1)
        target = re.sub(r"^(dossier |site |application |appli |logiciel |jeu )", "", target).strip()
        if re.match(r"(?:mon |mes |le |les |l )?dossier", m.group(1)) or target.split(" ")[-1] in (
                "telechargements", "documents", "bureau", "images", "musique", "videos"):
            return {"intent": "open_folder", "arg": target}
        return {"intent": "open_app", "arg": target}
    m = re.match(rf"(?:cherche|recherche|trouve|google)(?: moi)?(?: sur (?:google|internet|le web))? {ART}(.+?)(?: sur (?:google|internet|le web))?$", t)
    if m:
        return {"intent": "search", "arg": m.group(1)}
    return None


def handle(text: str, now: datetime = None) -> dict:
    """Retourne {"intent": str|None, "reply": str}."""
    now = now or datetime.now()
    t = normalize(text)
    if not t:
        return {"intent": None, "reply": "Je vous écoute."}
    if EXPLAIN.match(t) and not OWN_PC.search(t):
        return {"intent": None, "reply": "Je ne connais pas cette commande."}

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
        return {"intent": "help", "reply": "Je donne l'heure, la date et l'état de votre PC, j'ouvre ou je ferme vos "
                "applications, j'ouvre vos dossiers, je règle le volume, je change de fenêtre et je fais des "
                "recherches. La voix et la conversation arrivent aux prochaines étapes."}
    return {"intent": None, "reply": "Je ne connais pas cette commande."}
