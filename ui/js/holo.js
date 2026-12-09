/* Hologramme central : anneaux animés + visualiseur audio.
   Léger pour un GPU intégré : canvas 2D, limitation des images par seconde,
   pause quand la fenêtre est masquée. */
(function () {
  const canvas = document.getElementById("holo");
  const ctx = canvas.getContext("2d");
  const CYAN = "25,230,255";
  const BARS = 96;
  let w = 0, h = 0, dpr = 1;
  let state = "idle";
  let level = 0.08;          // niveau audio (0-1), alimenté plus tard par le micro
  let targetLevel = 0.08;
  let fps = 30, enabled = true, last = 0, t = 0;
  const bars = new Float32Array(BARS);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    const r = canvas.getBoundingClientRect();
    w = Math.max(200, r.width); h = Math.max(200, r.height);
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  new ResizeObserver(resize).observe(canvas);

  function ring(cx, cy, r, width, alpha, dash, rot) {
    ctx.save();
    ctx.translate(cx, cy); ctx.rotate(rot);
    ctx.lineWidth = width * 3.2; ctx.strokeStyle = `rgba(${CYAN},${alpha * 0.12})`;
    if (dash) ctx.setLineDash(dash);
    ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = width; ctx.strokeStyle = `rgba(${CYAN},${alpha})`;
    ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
  }
  function arc(cx, cy, r, width, alpha, from, len) {
    ctx.lineWidth = width * 3; ctx.strokeStyle = `rgba(${CYAN},${alpha * 0.14})`;
    ctx.beginPath(); ctx.arc(cx, cy, r, from, from + len); ctx.stroke();
    ctx.lineWidth = width; ctx.strokeStyle = `rgba(${CYAN},${alpha})`;
    ctx.beginPath(); ctx.arc(cx, cy, r, from, from + len); ctx.stroke();
  }

  function draw() {
    const cx = w / 2, cy = h / 2;
    const R = Math.min(w, h) * 0.42;
    ctx.clearRect(0, 0, w, h);

    const speed = state === "thinking" ? 2.4 : state === "speaking" ? 1.5 : state === "listening" ? 1.2 : 0.6;
    const pulse = 1 + Math.sin(t * 2) * 0.02 + level * 0.06;

    // réticule fin
    ctx.lineWidth = 1; ctx.strokeStyle = `rgba(${CYAN},0.12)`;
    ctx.beginPath(); ctx.moveTo(cx - R * 1.15, cy); ctx.lineTo(cx + R * 1.15, cy);
    ctx.moveTo(cx, cy - R * 1.15); ctx.lineTo(cx, cy + R * 1.15); ctx.stroke();

    // graduations extérieures
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(t * 0.12 * speed);
    for (let i = 0; i < 120; i++) {
      const a = (i / 120) * Math.PI * 2, long = i % 10 === 0;
      const r1 = R * 1.02, r2 = R * (long ? 1.11 : 1.065);
      ctx.strokeStyle = `rgba(${CYAN},${long ? 0.8 : 0.35})`; ctx.lineWidth = long ? 1.6 : 1;
      ctx.beginPath(); ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1); ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2); ctx.stroke();
    }
    ctx.restore();

    ring(cx, cy, R * 0.98, 1.4, 0.55, null, 0);
    ring(cx, cy, R * 0.86, 2, 0.5, [R * 0.18, R * 0.07], -t * 0.35 * speed);
    arc(cx, cy, R * 0.74, 3, 0.9, t * 0.9 * speed, Math.PI * 0.55);
    arc(cx, cy, R * 0.74, 3, 0.9, t * 0.9 * speed + Math.PI, Math.PI * 0.55);
    arc(cx, cy, R * 0.62, 2, 0.7, -t * 1.3 * speed, Math.PI * 0.8);
    ring(cx, cy, R * 0.5, 1, 0.35, [4, 6], t * 0.5 * speed);

    // visualiseur audio radial
    for (let i = 0; i < BARS; i++) {
      const wave = (Math.sin(i * 0.55 + t * 5 * speed) + Math.sin(i * 0.17 - t * 3)) * 0.25 + 0.5;
      const goal = (0.12 + wave * level * 1.6) * (0.6 + Math.random() * 0.4);
      bars[i] += (goal - bars[i]) * 0.35;
      const a = (i / BARS) * Math.PI * 2 - Math.PI / 2;
      const r1 = R * 0.38 * pulse, r2 = r1 + R * 0.12 + bars[i] * R * 0.34;
      ctx.strokeStyle = `rgba(${CYAN},${0.35 + bars[i] * 0.6})`; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1); ctx.lineTo(cx + Math.cos(a) * r2, cy + Math.sin(a) * r2); ctx.stroke();
    }

    // cœur lumineux
    const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, R * 0.34 * pulse);
    g.addColorStop(0, `rgba(190,250,255,${0.9})`); g.addColorStop(0.35, `rgba(${CYAN},0.55)`); g.addColorStop(1, `rgba(${CYAN},0)`);
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, R * 0.34 * pulse, 0, Math.PI * 2); ctx.fill();
    ctx.lineWidth = 1.5; ctx.strokeStyle = `rgba(${CYAN},0.9)`;
    ctx.beginPath(); ctx.arc(cx, cy, R * 0.16, 0, Math.PI * 2); ctx.stroke();
  }

  function frame(now) {
    requestAnimationFrame(frame);
    if (document.hidden || !enabled) return;
    if (now - last < 1000 / fps) return;
    const dt = Math.min((now - last) / 1000, 0.1); last = now;
    t += dt;
    level += (targetLevel - level) * 0.12;
    draw();
  }
  resize(); requestAnimationFrame(frame);
  if (reduced) { enabled = false; draw(); }

  window.Holo = {
    setState(s) {
      state = s;
      targetLevel = s === "speaking" ? 0.75 : s === "listening" ? 0.45 : s === "thinking" ? 0.25 : 0.08;
    },
    setLevel(v) { targetLevel = Math.max(0, Math.min(1, v)); },
    configure(opts) {
      if (opts.fps) fps = opts.fps;
      if (typeof opts.animations === "boolean") { enabled = opts.animations && !reduced; if (!enabled) draw(); }
    },
    redraw: draw,
  };
})();
