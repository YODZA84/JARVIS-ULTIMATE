/* Logique de l'interface. Utilise window.pywebview.api (Python) ou, dans un
   simple navigateur, une API simulée pour pouvoir prévisualiser l'interface. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
  const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  const STATES = { idle: "En veille", listening: "À l’écoute", thinking: "Réflexion", speaking: "Réponse", emergency: "Arrêt d’urgence" };

  /* ---------- API simulée (aperçu navigateur) ---------- */
  function mockApi() {
    let settings = { voice: { gender: "female", volume: 80, speed: 1 }, ai: { mode: "local", local_model_path: "", remote_base_url: "", remote_model: "" }, ui: { animations: true, fps: 30 }, security: { history_retention_days: 90 } };
    const hist = []; let emergency = false; let pending = [];
    const add = (action, level, details, outcome) => hist.unshift({ id: hist.length + 1, ts: Date.now() / 1000, action, level, details, outcome });
    return {
      version: async () => "0.3.0 (aperçu)",
      system: async () => ({ cpu_percent: 12 + Math.round(Math.random() * 20), cpu_cores: 4, ram_percent: 41, ram_used_gb: 5.7, ram_total_gb: 13.9, disk: { percent: 52, used_gb: 62.4, total_gb: 119.9 }, battery: null, uptime_s: 9876, processes: 148, os: "Windows 11" }),
      gpu: async () => [{ name: "AMD Radeon(TM) Vega 8 Graphics", driver: "aperçu" }],
      run_command: async (text) => { const d = new Date(); add("system.info", "simple", "Commande : " + text, "autorisée"); return { intent: "time", reply: "Il est " + d.getHours() + " heures " + String(d.getMinutes()).padStart(2, "0") + "." }; },
      pending: async () => pending,
      resolve: async (id, allow, phrase) => { pending = pending.filter((p) => p.id !== id); add("file.delete", "critique", "demo.txt", allow ? "autorisée par l’utilisateur" : "refusée"); return { ok: true }; },
      history: async () => hist.slice(0, 100),
      emergency_stop: async () => { emergency = true; add("emergency.stop", "simple", "Automatisations stoppées", "exécutée"); return true; },
      emergency_reset: async () => { emergency = false; return true; },
      emergency_state: async () => emergency,
      get_settings: async () => settings,
      save_settings: async (s) => { settings = s; return s; },
      ai_status: async () => ({ ok: true, reply: "IA locale prête (modèle qwen2.5:1.5b)." }), ai_reset: async () => true,
      memory_facts: async () => [{ id: 1, text: "mon chien s’appelle Rex" }, { id: 2, text: "j’habite à Flers" }], memory_add: async () => ({ ok: true, reply: "C’est noté." }),
      memory_delete: async () => ({ ok: true, reply: "Souvenir oublié." }), memory_clear: async () => ({ ok: true, reply: "J’ai tout oublié." }),
      tasks: async () => [{ id: 1, text: "acheter du pain", done: false }, { id: 2, text: "appeler le médecin", done: true }], task_add: async () => ({ ok: true, reply: "Tâche ajoutée." }),
      task_toggle: async () => ({ ok: true }), task_delete: async () => ({ ok: true }),
      apps: async () => [{ name: "Google Chrome", custom: false, closable: true }, { name: "Spotify", custom: false, closable: true }, { name: "Discord", custom: false, closable: true }, { name: "Bloc-notes", custom: false, closable: true }, { name: "Explorateur de fichiers", custom: false, closable: false }, { name: "Mon jeu", custom: true, closable: true }],
      folders: async () => ["Téléchargements", "Documents", "Bureau", "Images", "Musique", "Vidéos"],
      open_app: async (n) => ({ ok: true, reply: "J’ouvre " + n + "." }), close_app: async (n) => ({ ok: true, reply: n + " fermé." }),
      open_folder: async (n) => ({ ok: true, reply: "J’ouvre le dossier " + n + "." }), volume: async () => ({ ok: true, reply: "Volume modifié." }),
      windows: async () => [{ hwnd: 1, title: "YouTube - Google Chrome" }, { hwnd: 2, title: "Discord" }], focus_window: async () => ({ ok: true, reply: "Fenêtre au premier plan." }),
      add_custom_app: async () => ({ ok: true, reply: "Application ajoutée." }), remove_custom_app: async () => ({ ok: true, reply: "Application retirée." }),
      __demoPending: () => { pending = [{ id: 99, action: "file.delete", level: "critique", details: "C:\\Users\\Vous\\Documents\\demo.txt", needs_phrase: true }]; },
    };
  }
  let api = null;
  let settings = null;
  const messages = [];

  /* ---------- utilitaires ---------- */
  const fmtUptime = (s) => { const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60); return (d ? d + " j " : "") + h + " h " + String(m).padStart(2, "0"); };
  const setText = (id, v) => { const el = $(id); if (el) el.textContent = v; };
  function setState(name) {
    $("state").dataset.state = name; setText("state-label", STATES[name] || name);
    if (window.Holo) window.Holo.setState(name === "emergency" ? "idle" : name);
  }

  /* ---------- horloge ---------- */
  function tickClock() {
    const d = new Date();
    setText("clock-time", d.toLocaleTimeString("fr-FR"));
    setText("clock-date", JOURS[d.getDay()] + " " + d.getDate() + " " + MOIS[d.getMonth()] + " " + d.getFullYear());
  }

  /* ---------- navigation ---------- */
  function show(view) {
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + view));
    document.querySelectorAll("#nav button").forEach((b) => { if (b.dataset.view === view) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
    if (view === "control") refreshHistory();
    if (view === "apps") refreshApps();
    if (view === "memory") refreshMemory();
    if (view === "home" && window.Holo) setTimeout(window.Holo.redraw, 30);
  }

  /* ---------- gauges et système ---------- */
  function ring(id, valId, p) { $(id).style.setProperty("--p", p); setText(valId, p + "%"); }
  async function refreshSystem() {
    let s; try { s = await api.system(); } catch (e) { return; }
    ring("g-cpu", "v-cpu", s.cpu_percent); ring("g-ram", "v-ram", s.ram_percent);
    setText("m-cpu", s.cpu_cores + " threads"); setText("m-ram", s.ram_used_gb + " / " + s.ram_total_gb + " Go");
    if (s.disk) { ring("g-disk", "v-disk", s.disk.percent); setText("m-disk", s.disk.used_gb + " / " + s.disk.total_gb + " Go"); }
    setText("s-os", s.os); setText("s-up", fmtUptime(s.uptime_s)); setText("s-proc", s.processes);
    setText("sm-cpu", s.cpu_percent + " %"); setText("sm-cores", s.cpu_cores);
    setText("sm-ram", s.ram_used_gb + " / " + s.ram_total_gb + " Go"); setText("sm-ram-p", s.ram_percent + " %");
    setText("sm-disk", s.disk ? s.disk.used_gb + " / " + s.disk.total_gb + " Go" : "—"); setText("sm-disk-p", s.disk ? s.disk.percent + " %" : "—");
    setText("sm-bat", s.battery ? s.battery.percent + " % (" + (s.battery.plugged ? "en charge" : "sur batterie") + ")" : "Aucune batterie détectée (PC fixe).");
    setText("sm-os", s.os); setText("sm-up", fmtUptime(s.uptime_s));
    setText("cc-cpu", s.cpu_percent + " %"); setText("cc-ram", s.ram_percent + " %");
  }
  async function loadGpu() {
    try { const g = await api.gpu(); $("sm-gpu").textContent = g.length ? g.map((x) => x.name).join(", ") : "Informations GPU indisponibles."; }
    catch (e) { $("sm-gpu").textContent = "Informations GPU indisponibles."; }
  }

  /* ---------- conversation ---------- */
  function addMessage(role, text) {
    messages.push({ role, text });
    for (const logId of ["chat-log", "mini-log"]) {
      const log = $(logId); const m = document.createElement("div");
      m.className = "msg " + (role === "me" ? "me" : "jarvis"); m.textContent = text; log.appendChild(m); log.scrollTop = log.scrollHeight;
    }
  }
  async function send(text) {
    text = text.trim(); if (!text) return;
    addMessage("me", text); setState("thinking"); setText("say", "Je réfléchis…");
    let res; try { res = await api.run_command(text); } catch (e) { res = { reply: "Une erreur est survenue." }; }
    setText("say", res.reply); addMessage("jarvis", res.reply); setText("cc-last", text);
    setState("speaking"); setTimeout(() => setState($("state").dataset.state === "emergency" ? "emergency" : "idle"), Math.min(4000, 800 + res.reply.length * 45));
  }

  /* ---------- permissions ---------- */
  let currentPerm = null;
  const LABELS = { "app.close": "Fermer une application", "file.create_folder": "Créer un dossier", "file.copy": "Copier un fichier", "file.move": "Déplacer un fichier", "file.rename": "Renommer un fichier", "file.read_personal": "Lire un fichier personnel", "file.delete": "Supprimer un fichier", "web.download": "Télécharger un fichier", "automation.run": "Lancer une automatisation", "script.run": "Exécuter un script", "software.install": "Installer un logiciel", "system.settings": "Modifier un paramètre système", "network.change": "Modifier le réseau", "message.send": "Envoyer un message", "admin.action": "Action administrateur", "brightness.set": "Changer la luminosité", "power.shutdown": "Éteindre ou redémarrer le PC" };
  function openPerm(p) {
    currentPerm = p;
    $("perm-box").className = "perm-box " + p.level;
    setText("perm-title", LABELS[p.action] || p.action);
    setText("perm-level", p.level === "critique" ? "Action critique : une confirmation supplémentaire est nécessaire." : "Action sensible : JARVIS attend votre autorisation.");
    setText("perm-what", p.details || p.action); setText("perm-err", "");
    $("perm-phrase-wrap").hidden = !p.needs_phrase; $("perm-phrase").value = "";
    $("perm-modal").classList.add("open");
    $(p.needs_phrase ? "perm-phrase" : "perm-allow").focus();
  }
  async function answerPerm(allow) {
    if (!currentPerm) return;
    const r = await api.resolve(currentPerm.id, allow, $("perm-phrase").value);
    if (!r.ok) { setText("perm-err", r.error); return; }
    $("perm-modal").classList.remove("open"); currentPerm = null; refreshPending(); refreshHistory();
  }
  async function refreshPending() {
    let list = []; try { list = await api.pending(); } catch (e) { return; }
    const badge = $("nav-badge"); badge.hidden = list.length === 0; badge.textContent = list.length;
    const box = $("pending-list"); box.textContent = "";
    if (!list.length) box.textContent = "Aucune demande."; else list.forEach((p) => { const d = document.createElement("div"); d.className = "stat"; d.innerHTML = "<span></span><span></span>"; d.children[0].textContent = LABELS[p.action] || p.action; d.children[1].textContent = p.level; box.appendChild(d); });
    if (list.length && !currentPerm) openPerm(list[0]);
    if (!list.length && currentPerm) { $("perm-modal").classList.remove("open"); currentPerm = null; }
  }

  /* ---------- historique ---------- */
  async function refreshHistory() {
    let rows = []; try { rows = await api.history(100); } catch (e) { return; }
    const body = $("history-body"); body.textContent = "";
    rows.forEach((r) => {
      const tr = document.createElement("tr"); const d = new Date(r.ts * 1000);
      const cells = [d.toLocaleTimeString("fr-FR"), r.action, r.level, r.details || "", r.outcome];
      cells.forEach((c, i) => { const td = document.createElement("td"); td.textContent = c; if (i === 2) td.className = "lvl-" + r.level; if (i === 3) td.className = "wrap"; tr.appendChild(td); });
      body.appendChild(tr);
    });
  }

  /* ---------- APP CONTROL ---------- */
  function tile(label, buttons, extraClass) {
    const d = document.createElement("div"); d.className = "tile " + (extraClass || "");
    const n = document.createElement("span"); n.className = "name"; n.textContent = label; d.appendChild(n);
    buttons.forEach((b) => { const el = document.createElement("button"); el.textContent = b.text; if (b.cls) el.className = b.cls; el.title = b.title || b.text; el.addEventListener("click", b.fn); d.appendChild(el); });
    return d;
  }
  function appMsg(text) { setText("app-msg", text); clearTimeout(appMsg.t); appMsg.t = setTimeout(() => setText("app-msg", ""), 5000); }
  async function runApp(promise) { try { const r = await promise; appMsg(r.reply); refreshApps(); } catch (e) { appMsg("Une erreur est survenue."); } }
  async function refreshApps() {
    try {
      const apps = await api.apps(); const list = $("app-list"); list.textContent = "";
      apps.forEach((a) => {
        const b = [{ text: "Ouvrir", fn: () => runApp(api.open_app(a.name)) }];
        if (a.closable) b.push({ text: "Fermer", cls: "x", fn: () => runApp(api.close_app(a.name)) });
        if (a.custom) b.push({ text: "Retirer", cls: "x", title: "Retirer de la liste", fn: () => runApp(api.remove_custom_app(a.name)) });
        list.appendChild(tile(a.name, b));
      });
      const folders = await api.folders(); const fl = $("folder-list"); fl.textContent = "";
      folders.forEach((f) => fl.appendChild(tile(f, [{ text: "Ouvrir", fn: () => runApp(api.open_folder(f)) }])));
      const wins = await api.windows(); const wl = $("window-list"); wl.textContent = "";
      if (!wins.length) wl.textContent = "Aucune fenêtre détectée.";
      wins.slice(0, 12).forEach((w) => wl.appendChild(tile(w.title, [{ text: "Afficher", fn: () => runApp(api.focus_window(w.hwnd)) }], "win")));
    } catch (e) { /* module indisponible */ }
  }

  /* ---------- AI CORE ---------- */
  async function testAi() {
    setText("ai-status", "Vérification…");
    try { const r = await api.ai_status(); setText("ai-status", (r.ok ? "✔ " : "✖ ") + r.reply); } catch (e) { setText("ai-status", "Vérification impossible."); }
  }

  /* ---------- MEMORY CORE ---------- */
  async function refreshMemory() {
    try {
      const facts = await api.memory_facts(); const fl = $("fact-list"); fl.textContent = "";
      if (!facts.length) fl.textContent = "Aucun souvenir pour l’instant.";
      facts.forEach((f) => fl.appendChild(tile(f.text, [{ text: "Oublier", cls: "x", fn: async () => { await api.memory_delete(f.id); refreshMemory(); } }], "win")));
      const tasks = await api.tasks(); const tl = $("task-list"); tl.textContent = "";
      if (!tasks.length) tl.textContent = "Aucune tâche.";
      tasks.forEach((t) => {
        const el = tile(t.text, [{ text: t.done ? "Rouvrir" : "Terminer", fn: async () => { await api.task_toggle(t.id); refreshMemory(); } }, { text: "Supprimer", cls: "x", fn: async () => { await api.task_delete(t.id); refreshMemory(); } }], "win");
        if (t.done) el.querySelector(".name").style.textDecoration = "line-through", el.style.opacity = "0.6";
        tl.appendChild(el);
      });
    } catch (e) { /* module indisponible */ }
  }

  /* ---------- arrêt d'urgence ---------- */
  async function toggleEmergency() {
    const on = await api.emergency_state();
    if (on) { await api.emergency_reset(); setState("idle"); setText("cc-auto", "Actives"); $("emergency").textContent = "ARRÊT D’URGENCE"; }
    else { await api.emergency_stop(); setState("emergency"); setText("cc-auto", "Stoppées"); $("emergency").textContent = "Réactiver les automatisations"; }
    refreshHistory();
  }

  /* ---------- paramètres ---------- */
  function fillSettings() {
    const s = settings;
    $("voice-gender").value = s.voice.gender; $("voice-volume").value = s.voice.volume; $("voice-speed").value = Math.round(s.voice.speed * 100);
    $("ai-mode").value = s.ai.mode; $("ai-local-url").value = s.ai.local_base_url; $("ai-local-model").value = s.ai.local_model; $("ai-url").value = s.ai.remote_base_url; $("ai-model").value = s.ai.remote_model; $("ai-memory").checked = s.ai.use_memory;
    $("ui-anim").checked = s.ui.animations; $("ui-fps").value = s.ui.fps; $("sec-days").value = s.security.history_retention_days;
    syncLabels();
    if (window.Holo) window.Holo.configure({ fps: s.ui.fps, animations: s.ui.animations });
  }
  function syncLabels() {
    setText("voice-volume-v", $("voice-volume").value + " %"); setText("voice-speed-v", ($("voice-speed").value / 100).toFixed(2) + "×");
    setText("ui-fps-v", $("ui-fps").value); setText("sec-days-v", $("sec-days").value);
  }
  async function saveSettings(flagId) {
    const s = JSON.parse(JSON.stringify(settings));
    s.voice.gender = $("voice-gender").value; s.voice.volume = +$("voice-volume").value; s.voice.speed = $("voice-speed").value / 100;
    s.ai.mode = $("ai-mode").value; s.ai.local_base_url = $("ai-local-url").value; s.ai.local_model = $("ai-local-model").value; s.ai.remote_base_url = $("ai-url").value; s.ai.remote_model = $("ai-model").value; s.ai.use_memory = $("ai-memory").checked;
    s.ui.animations = $("ui-anim").checked; s.ui.fps = +$("ui-fps").value; s.security.history_retention_days = +$("sec-days").value;
    settings = await api.save_settings(s); fillSettings();
    setText(flagId, "Enregistré."); setTimeout(() => setText(flagId, ""), 2500);
  }

  /* ---------- démarrage ---------- */
  async function init() {
    api = (window.pywebview && window.pywebview.api) || mockApi();
    document.querySelectorAll("#nav button").forEach((b) => b.addEventListener("click", () => show(b.dataset.view)));
    for (const [formId, inputId] of [["cmd-home", "cmd-home-input"], ["cmd-ai", "cmd-ai-input"]]) {
      $(formId).addEventListener("submit", (e) => { e.preventDefault(); const i = $(inputId); const v = i.value; i.value = ""; send(v); });
    }
    $("perm-allow").addEventListener("click", () => answerPerm(true));
    $("perm-deny").addEventListener("click", () => answerPerm(false));
    $("perm-phrase").addEventListener("keydown", (e) => { if (e.key === "Enter") answerPerm(true); });
    $("emergency").addEventListener("click", toggleEmergency);
    $("ai-test").addEventListener("click", testAi);
    $("ai-reset").addEventListener("click", async () => { await api.ai_reset(); addMessage("jarvis", "Nouvelle conversation."); });
    $("fact-form").addEventListener("submit", async (e) => { e.preventDefault(); const r = await api.memory_add($("fact-input").value); setText("fact-msg", r.reply); if (r.ok) $("fact-input").value = ""; refreshMemory(); });
    $("task-form").addEventListener("submit", async (e) => { e.preventDefault(); const r = await api.task_add($("task-input").value); if (r.ok) $("task-input").value = ""; refreshMemory(); });
    $("fact-clear").addEventListener("click", async () => { const r = await api.memory_clear(); setText("fact-msg", r.reply); refreshMemory(); });
    document.querySelectorAll("[data-vol]").forEach((b) => b.addEventListener("click", () => runApp(api.volume(b.dataset.vol))));
    $("app-add").addEventListener("click", async () => {
      const r = await api.add_custom_app($("app-add-name").value, $("app-add-path").value);
      setText("app-add-msg", r.reply); if (r.ok) { $("app-add-name").value = ""; $("app-add-path").value = ""; refreshApps(); }
    });
    $("voice-save").addEventListener("click", () => saveSettings("voice-saved"));
    $("settings-save").addEventListener("click", () => saveSettings("settings-saved"));
    ["voice-volume", "voice-speed", "ui-fps", "sec-days"].forEach((id) => $(id).addEventListener("input", syncLabels));
    try { setText("ver", await api.version()); settings = await api.get_settings(); fillSettings(); } catch (e) { /* valeurs par défaut */ }
    if (await api.emergency_state()) { setState("emergency"); setText("cc-auto", "Stoppées"); $("emergency").textContent = "Réactiver les automatisations"; }
    tickClock(); setInterval(tickClock, 1000);
    refreshSystem(); setInterval(refreshSystem, 2000);
    refreshPending(); setInterval(refreshPending, 800);
    loadGpu();
    if (location.hash === "#demo-perm" && api.__demoPending) api.__demoPending();
  }
  if (window.pywebview) init(); else window.addEventListener("pywebviewready", init);
  setTimeout(() => { if (!api) init(); }, 600);   // aperçu hors pywebview
})();
