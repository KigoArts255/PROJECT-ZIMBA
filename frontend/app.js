(() => {
  "use strict";

  // ZIMBA home screen. The orb and caption are the interface; everything the backend can do
  // (chat, tools, confirmations, reminders, offline voice) is wired through the same API as before.
  // Model and tool output is only ever put on the page with textContent, never parsed as HTML.

  const token = document.querySelector('meta[name="zimba-token"]').content;
  const $ = (id) => document.getElementById(id);
  const els = {
    orb: $("orb"), stateLabel: $("state-label"), line: $("line"), confirms: $("confirms"),
    banner: $("banner"), bannerText: $("banner-text"), bannerClose: $("banner-close"),
    transcript: $("transcript"), transcriptEmpty: $("transcript-empty"),
    ledger: $("ledger"), ledgerEmpty: $("ledger-empty"), ledgerCount: $("ledger-count"),
    clock: $("clock"), connPill: $("conn-pill"), connText: $("conn-text"),
    form: $("composer"), input: $("input"), send: $("send"), mic: $("mic"),
    speakToggle: $("speak-toggle"), speakText: $("speak-text"),
    listenToggle: $("listen-toggle"), listenText: $("listen-text"), stopSpeaking: $("stop-speaking"),
    drawer: $("drawer"), drawerToggle: $("drawer-toggle"), drawerClose: $("drawer-close"),
    docsList: $("docs-list"), docsEmpty: $("docs-empty"),
    shock: $("shock"),
  };

  const state = {
    conversationId: null, busy: false, online: false, checked: false, provider: "", speakOn: true,
    wantListening: false, listening: false, speaking: false, speakPending: false, recognition: null,
    hearing: "", correction: false, docsLoaded: false, docsLoading: false,
  };
  // Offline voice (clap or "Zimba" wake, Windows speech engine) is run by the backend. This mirrors its state.
  const voice = {
    enabled: false, clap: false, speech: false, listening: true, awake: false, speaking: false,
    muted: false, clap_count: 3, voice_gender: "male", since: 0,
  };
  // What the caption is showing. A reply stays until the next command, a wake or a sleep.
  const ui = { reply: null, replyId: 0, replySpeaking: false, pending: 0, ledger: 0, lineKey: "", expiry: 0 };
  // Confirmation cards currently on screen, so a "so" typed or spoken answer can settle them.
  const openConfirms = [];

  const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;
  const reduce = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  // ===========================================================================================
  // Orb motion
  // Rings turn at a speed that eases between states. The core beats like a heart when idle and
  // swells with the voice level while speaking. The backend has no audio level, so a word-timed
  // envelope stands in for it (setLevel() is there for a real level later).
  // ===========================================================================================
  const PRESETS = {
    asleep:    { outer: 3,  dash: -2,  comet: 9,   bright: 0.98, halo: 0.9,  beat: 3.6,  depth: 0.06,  size: 1.3, wave: 0.55, part: 0 },
    idle:      { outer: 5,  dash: -4,  comet: 24,  bright: 0.88, halo: 0.7,  beat: 2.2,  depth: 0.05,  size: 1,   wave: 0.3,  part: 0 },
    listening: { outer: 9,  dash: -7,  comet: 52,  bright: 0.92, halo: 0.78, beat: 1.5,  depth: 0.065, size: 1,   wave: 0.3,  part: 0 },
    thinking:  { outer: 20, dash: -34, comet: 250, bright: 0.8,  halo: 0.62, beat: 0.8,  depth: 0.04,  size: 1,   wave: 0.4,  part: 0 },
    speaking:  { outer: 12, dash: -9,  comet: 70,  bright: 1,    halo: 0.95, beat: 1.25, depth: 0.02,  size: 1,   wave: 0.15, part: 1 },
  };
  let orbState = "asleep";
  const cur = Object.assign({}, PRESETS.asleep);
  const ang = { outer: 0, dash: 0, comet: 0 };
  let amp = 0, target = 0, last = performance.now();
  const clock0 = last;
  const waves = [$("w1"), $("w2"), $("w3")];
  const WAVE = [{ a: 26, f: 0.034, s: 1 }, { a: 18, f: 0.05, s: -1.3 }, { a: 12, f: 0.07, s: 1.7 }];
  const parts = { ticks: $("ticks"), major: $("ticksMajor"), comet: $("comet"), dash: $("dash"), core: $("core"), wrap: $("coreWrap"), halo: $("halo") };
  let wavesUntil = Infinity; // timestamp until which the sleep waves still need drawing

  // particle sphere (the speaking core)
  const pc = $("pcanvas");
  const px = pc.getContext("2d");
  const PN = window.innerWidth < 600 ? 1400 : 2600;
  const pts = [];
  let pcw = 0, dpr = 1, wph = 0, rotY = 0, drawn = false;
  (function build() {
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < PN; i += 1) {
      const y = 1 - 2 * (i + 0.5) / PN, rad = Math.sqrt(1 - y * y), ph = i * golden;
      pts.push({ x: Math.cos(ph) * rad, y, z: Math.sin(ph) * rad, th: Math.acos(y), ph });
    }
  })();

  function drawSphere(dt, level, t) {
    if (!px) return;
    const S = pc.clientWidth;
    if (!S) return;
    if (S !== pcw) {
      pcw = S; dpr = Math.min(2, window.devicePixelRatio || 1);
      pc.width = pc.height = Math.round(S * dpr);
      px.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    const m = reduce ? 0.25 : 1;
    wph += dt * (0.9 + level * 3.4) * m;
    rotY += dt * (0.35 + level * 0.5) * m;
    const rotX = 0.4 + 0.14 * Math.sin(t * 0.3);
    const cy = Math.cos(rotY), sy = Math.sin(rotY), cx = Math.cos(rotX), sx = Math.sin(rotX);
    const R = S * 0.36, c = S / 2, swell = 0.05 + 0.34 * level;
    px.clearRect(0, 0, S, S);
    px.globalCompositeOperation = "lighter";
    const cool = "rgb(104, 184, 255)", hot = "rgb(205, 237, 255)";
    let fill = "";
    for (let i = 0; i < pts.length; i += 1) {
      const q = pts[i], th = q.th, ph = q.ph;
      const w = 0.5 * Math.sin(3 * ph + wph) * Math.cos(2 * th - wph * 0.8)
        + 0.3 * Math.sin(5 * th + wph * 1.3 + 2 * ph)
        + 0.2 * Math.sin(7 * ph - wph * 1.9 + 3 * th);
      const r = R * (1 + swell * w + level * 0.12 * Math.sin(th * 9 - wph * 2.4));
      const x = q.x * r, y = q.y * r, z = q.z * r;
      const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
      const y2 = y * cx - z1 * sx, z2 = y * sx + z1 * cx;
      const k = 1 / (1 - z2 / (R * 5)), nz = Math.abs(z2) / r, rim = 1 - Math.min(1, nz);
      const a = (0.42 + 0.58 * Math.pow(rim, 1.7)) * (z2 < 0 ? 0.62 : 1);
      const size = 1.1 + 1.5 * rim + level * 0.5, tone = rim > 0.62 ? hot : cool;
      if (tone !== fill) { px.fillStyle = tone; fill = tone; }
      px.globalAlpha = a;
      px.fillRect(c + x1 * k - size / 2, c + y2 * k - size / 2, size, size);
    }
    px.globalAlpha = 1;
    drawn = true;
  }

  function beat(p) { // lub-dub
    return Math.exp(-Math.pow((p - 0.12) / 0.05, 2)) + 0.62 * Math.exp(-Math.pow((p - 0.31) / 0.06, 2));
  }

  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const k = 1 - Math.exp(-dt * 2.6), p = PRESETS[orbState];
    for (const key in p) cur[key] += (p[key] - cur[key]) * k;
    const m = reduce ? 0 : 1;
    ang.outer += cur.outer * dt * m; ang.dash += cur.dash * dt * m; ang.comet += cur.comet * dt * m;
    parts.ticks.style.transform = parts.major.style.transform = "rotate(" + ang.outer + "deg)";
    parts.dash.style.transform = "rotate(" + ang.dash + "deg)";
    parts.comet.style.transform = "rotate(" + ang.comet + "deg)";
    amp += (target - amp) * (1 - Math.exp(-dt * 13));
    const t = (now - clock0) / 1000, level = amp * (0.86 + 0.14 * Math.sin(t * 41));
    const pulse = cur.depth * beat((t % cur.beat) / cur.beat);
    const scale = (1 + pulse * (reduce ? 0.3 : 1) + level * (reduce ? 0.06 : 0.3)) * cur.size;
    parts.core.style.transform = "scale(" + scale.toFixed(4) + ")";
    parts.core.style.filter = "brightness(" + (cur.bright + level * 0.35).toFixed(3) + ")";
    parts.halo.style.opacity = Math.min(1, cur.halo + level * 0.4).toFixed(3);
    parts.halo.style.transform = "scale(" + (1 + level * 0.12 + pulse * 0.6).toFixed(4) + ")";
    parts.wrap.style.opacity = (1 - 0.8 * cur.part).toFixed(3);
    pc.style.opacity = cur.part.toFixed(3);
    if (cur.part > 0.01) drawSphere(dt, level, t);
    else if (drawn && px) { px.clearRect(0, 0, pc.width, pc.height); drawn = false; }
    if (now < wavesUntil) { // the sleep waves are invisible once awake, so stop redrawing them
      const wa = cur.wave + level * 0.9, phase = reduce ? 0 : t * (orbState === "asleep" ? 0.7 : 1.4);
      for (let wi = 0; wi < 3; wi += 1) {
        const w = WAVE[wi];
        let d = "";
        for (let x = 0; x <= 600; x += 6) {
          const env = Math.exp(-Math.pow((x - 300) / 175, 2));
          d += (x ? "L" : "M") + x + " " + (60 + Math.sin(x * w.f + phase * w.s + wi) * w.a * wa * env).toFixed(1);
        }
        waves[wi].setAttribute("d", d);
      }
    }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  function shock() {
    const r = els.orb.getBoundingClientRect();
    els.shock.style.left = (r.left + r.width / 2) + "px";
    els.shock.style.top = (r.top + r.height / 2) + "px";
    els.shock.classList.remove("go");
    void els.shock.offsetWidth; // restart the animation
    els.shock.classList.add("go");
  }

  function setOrb(next) {
    if (next === orbState) return;
    const was = orbState;
    document.documentElement.dataset.mode = next === "asleep" ? "sleep" : "awake";
    if (next === "asleep") wavesUntil = Infinity;
    else if (was === "asleep") wavesUntil = performance.now() + 2200;
    if (was === "asleep" && !reduce) shock();
    orbState = next;
    els.orb.dataset.state = next;
  }
  document.documentElement.dataset.mode = "sleep";
  els.orb.dataset.state = "asleep";

  // ===========================================================================================
  // Words on screen: the spoken reply is shown word by word, in step with the speech
  // ===========================================================================================
  let voiceTimers = [];
  let spans = [];
  const later = (fn, ms) => {
    const id = setTimeout(() => { voiceTimers = voiceTimers.filter((t) => t !== id); fn(); }, ms);
    voiceTimers.push(id);
    return id;
  };

  function stopVoiceVisual() {
    voiceTimers.forEach(clearTimeout);
    voiceTimers = [];
    target = 0;
    spans.forEach((s) => { s.classList.remove("now"); s.classList.add("said"); });
  }

  // Highlights the words of the reply being shown (if any) and drives the orb's level. It keeps going
  // until the real speech ends, so a reply that is spoken slower than estimated still moves the orb.
  function startVoiceVisual() {
    stopVoiceVisual();
    let i = 0;
    spans.forEach((s) => s.classList.remove("said", "now"));
    (function next() {
      if (i > 0 && spans[i - 1]) { spans[i - 1].classList.remove("now"); spans[i - 1].classList.add("said"); }
      let dur = 190, pause = 60;
      if (spans[i]) {
        const word = spans[i].textContent;
        spans[i].classList.add("now");
        dur = 140 + word.length * 52;
        pause = /[.,;:!?]$/.test(word) ? 280 : 50;
      }
      i += 1;
      target = 0.42 + Math.random() * 0.58;
      later(() => { target = 0.07; }, dur * 0.78);
      later(next, dur + pause);
    })();
  }

  function setLine(kind, text) {
    const key = kind + ":" + (kind === "reply" ? ui.replyId : text);
    if (key === ui.lineKey) return;
    ui.lineKey = key;
    spans = [];
    els.line.textContent = "";
    els.line.className = "line";
    els.line.scrollTop = 0;
    if (kind === "hint") {
      const hint = document.createElement("span");
      hint.className = "hint";
      hint.textContent = text;
      els.line.append(hint);
      return;
    }
    if (kind === "error") { els.line.classList.add("err"); els.line.textContent = text; return; }
    const long = text.length > 170 || text.indexOf("\n") !== -1;
    if (long) els.line.classList.add("long");
    const words = text.split(/\s+/).filter(Boolean);
    if (words.length > 160 || text.indexOf("\n") !== -1) { // long or formatted replies are shown as written
      els.line.textContent = text;
      return;
    }
    words.forEach((w, i) => {
      const span = document.createElement("span");
      span.className = "w said";
      span.textContent = w;
      els.line.append(span);
      if (i < words.length - 1) els.line.append(document.createTextNode(" "));
      spans.push(span);
    });
  }

  // ===========================================================================================
  // helpers
  // ===========================================================================================
  async function api(path, options = {}) {
    let response;
    try {
      response = await fetch(path, {
        ...options,
        headers: { "Content-Type": "application/json", "X-Zimba-Token": token, ...(options.headers || {}) },
      });
    } catch (_err) {
      throw new Error("Can't reach ZIMBA. Check that the backend is running.");
    }
    let body = null;
    try { body = await response.json(); } catch (_err) { /* non-JSON error body */ }
    if (!response.ok) {
      const detail = body && body.detail;
      const message = typeof detail === "string" ? detail
        : Array.isArray(detail) ? "That message isn't valid. Keep it between 1 and 4000 characters."
        : `Request failed (${response.status}).`;
      throw new Error(message);
    }
    return body;
  }

  let bannerTimer = 0;
  function showBanner(message, tone) {
    els.bannerText.textContent = message;
    if (tone) els.banner.dataset.tone = tone; else delete els.banner.dataset.tone;
    els.banner.hidden = false;
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => { els.banner.hidden = true; }, 12000);
  }
  els.bannerClose.addEventListener("click", () => { clearTimeout(bannerTimer); els.banner.hidden = true; });

  const isSpeaking = () => state.speaking || voice.speaking || state.speakPending;

  // ===========================================================================================
  // The one place that decides what the orb, label, caption and buttons show
  // ===========================================================================================
  function view() {
    if (!state.checked) return { orb: "asleep", label: "Connecting", hint: "Connecting to the local core" };
    if (!state.online) {
      return { orb: "idle", label: "Offline", tone: "bad", hint: "Can't reach the backend. Start ZIMBA and this page reconnects by itself." };
    }
    if (state.busy) return { orb: "thinking", label: "Thinking", hint: "Working on it" };
    if (isSpeaking() && ui.replySpeaking) {
      const hint = voice.speech && voice.listening ? 'Say "Zimba" to interrupt' : "";
      return { orb: "speaking", label: "Speaking", hint };
    }
    if (voice.awake || state.listening) {
      if (state.correction) return { orb: "listening", label: "Check the words", hint: "Edit the words in the box if needed, then press Send." };
      if (state.hearing) return { orb: "listening", label: "Listening", hint: `Hearing: ${state.hearing}` };
      return { orb: "listening", label: "Listening", hint: "Go ahead, I am listening." };
    }
    if (state.correction) return { orb: "idle", label: "Check the words", hint: "Edit the words in the box if needed, then press Send." };
    if (ui.pending > 0) return { orb: "idle", label: "Waiting for you", hint: "Confirm or cancel below." };
    if (voice.enabled && voice.listening && (voice.clap || voice.speech)) {
      if (ui.reply) return { orb: "idle", label: "Ready", hint: "" }; // keep the reply readable until it expires
      const claps = Number(voice.clap_count) > 0 ? Number(voice.clap_count) : 3;
      const how = voice.clap && voice.speech ? `Clap ${claps} times or say "Zimba"` : voice.clap ? `Clap ${claps} times` : 'Say "Zimba"';
      return { orb: "asleep", label: "Asleep", hint: how + " to wake me." };
    }
    if (voice.enabled && !voice.listening) return { orb: "idle", label: "Mic off", hint: "The microphone is closed. Type a command or turn it on." };
    return { orb: "idle", label: "Ready", hint: "Type a command, or press the microphone." };
  }

  function refresh() {
    const v = view();
    if (ui.pending > 0) document.documentElement.dataset.confirm = "1"; else delete document.documentElement.dataset.confirm;
    setOrb(v.orb);
    els.stateLabel.textContent = v.label;
    if (v.tone) els.stateLabel.dataset.tone = v.tone; else delete els.stateLabel.dataset.tone;

    if (ui.reply && v.orb !== "asleep" && state.online) setLine(ui.reply.error ? "error" : "reply", ui.reply.text);
    else setLine("hint", v.hint);

    // A reply that nothing else is using stays readable for a while, then the screen returns to its resting state.
    const holding = !!ui.reply && v.orb === "idle" && state.online;
    if (holding && !ui.expiry) {
      ui.expiry = setTimeout(() => { ui.expiry = 0; ui.reply = null; refresh(); }, Math.min(60000, 12000 + ui.reply.text.length * 45));
    } else if (!holding && ui.expiry) {
      clearTimeout(ui.expiry);
      ui.expiry = 0;
    }

    const speakingNow = v.orb === "speaking";
    if (speakingNow && !voiceTimers.length) startVoiceVisual();
    if (!speakingNow && voiceTimers.length) stopVoiceVisual();
    els.stopSpeaking.hidden = !isSpeaking();

    const micOn = state.wantListening || (voice.enabled && voice.speech && voice.awake);
    els.mic.setAttribute("aria-pressed", String(micOn));
    els.mic.setAttribute("aria-label", micOn ? "Stop voice input" : "Start voice input");

    els.send.disabled = !state.online || state.busy;
    renderConnection();
  }

  function renderConnection() {
    let text, tone;
    if (!state.online) { text = state.checked ? "Backend offline" : "Connecting"; tone = state.checked ? "bad" : "wait"; }
    else if (!state.provider || state.provider === "offline") { text = "Offline ready"; tone = "ok"; }
    else { text = `${state.provider} ready`; tone = "ok"; }
    els.connText.textContent = text;
    els.connPill.dataset.tone = tone;
  }

  const voiceOn = () => (voice.enabled ? !voice.muted : state.speakOn);

  function renderToggles() {
    els.listenToggle.hidden = !voice.enabled;
    els.listenToggle.setAttribute("aria-pressed", String(voice.listening));
    els.listenText.textContent = voice.listening ? "Mic on" : "Mic off";
    els.speakToggle.setAttribute("aria-pressed", String(voiceOn()));
    els.speakText.textContent = voiceOn() ? "Voice on" : "Voice muted";
  }

  // ===========================================================================================
  // reply, history and ledger
  // ===========================================================================================
  function setReply(text, error) {
    clearTimeout(ui.expiry);
    ui.expiry = 0;
    ui.replyId += 1;
    ui.reply = { text, error: !!error };
    ui.lineKey = ""; // force a rebuild even if the text repeats
  }

  function clearReply() {
    ui.reply = null;
    ui.replySpeaking = false;
  }

  function addMessage(role, text, extraClass) {
    const li = document.createElement("li");
    li.className = `msg ${role}${extraClass ? " " + extraClass : ""}`;
    const who = document.createElement("div");
    who.className = "who";
    who.textContent = role === "user" ? "You" : "ZIMBA";
    const body = document.createElement("div");
    body.className = "body";
    body.textContent = text; // textContent only: model and tool output is never parsed as HTML
    li.append(who, body);
    els.transcript.append(li);
    els.transcriptEmpty.hidden = true;
    if (!els.drawer.hidden) els.drawer.querySelector(".drawer-body").scrollTop = els.drawer.querySelector(".drawer-body").scrollHeight;
    return li;
  }

  function addLedger(event) {
    const status = String(event.status || "ok").replace(/[^a-z_]/gi, "").toLowerCase() || "ok";
    const li = document.createElement("li");
    li.className = "entry";
    const head = document.createElement("div");
    head.className = "head";
    const tool = document.createElement("span");
    tool.className = "tool";
    tool.textContent = event.tool || "tool";
    const stateEl = document.createElement("span");
    stateEl.className = `state ${status}`;
    stateEl.textContent = status.replace(/_/g, " ");
    head.append(tool, stateEl);
    const detail = document.createElement("div");
    detail.className = "detail";
    detail.textContent = event.message || "";
    const meta = document.createElement("div");
    meta.className = "meta";
    const level = event.level === null || event.level === undefined ? "" : `Level ${event.level}, `;
    meta.textContent = level + new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    li.append(head, detail, meta);
    els.ledger.prepend(li);
    els.ledgerEmpty.hidden = true;
    ui.ledger += 1;
    els.ledgerCount.textContent = String(ui.ledger);
  }

  // ===========================================================================================
  // speech out
  // ===========================================================================================
  // Replies are spoken by the backend's offline engine when it has one. Otherwise the browser speaks,
  // preferring voices installed on this computer so that it still works with no internet.
  const MALE_VOICE_NAMES = /\b(david|mark|george|james|daniel|alex|fred|guy|ryan|christopher|eric|roger|thomas|brian|matthew|liam|william|joe|aaron|adam|andrew|ben|brandon|jacob|nathan|oliver)\b/i;
  function localVoice() {
    const voices = window.speechSynthesis.getVoices();
    const english = voices.filter((v) => v.localService && /^en/i.test(v.lang));
    return english.find((v) => MALE_VOICE_NAMES.test(v.name)) || english[0] || voices.find((v) => v.localService) || null;
  }

  let pendingTimer = 0;
  function setPending(on) {
    clearTimeout(pendingTimer);
    state.speakPending = on;
    if (on) pendingTimer = setTimeout(() => { state.speakPending = false; ui.replySpeaking = false; refresh(); }, 4000);
  }

  function stopSpeaking() {
    if (voice.speech) api("/api/voice/stop", { method: "POST" }).catch(() => {});
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setPending(false);
    state.speaking = false;
    voice.speaking = false;
    ui.replySpeaking = false;
    refresh();
  }

  function speak(text) {
    if (!voiceOn() || !text) return;
    if (voice.enabled && voice.speech) {
      ui.replySpeaking = true;
      setPending(true);
      api("/api/voice/say", { method: "POST", body: JSON.stringify({ text: text.slice(0, 600), listen_after: true }) })
        .catch(() => { setPending(false); ui.replySpeaking = false; refresh(); });
      refresh();
      return;
    }
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text.slice(0, 600));
    const chosen = localVoice();
    if (chosen) utterance.voice = chosen;
    const done = () => { state.speaking = false; ui.replySpeaking = false; refresh(); };
    utterance.onstart = () => { setPending(false); state.speaking = true; refresh(); };
    utterance.onend = done;
    utterance.onerror = done;
    ui.replySpeaking = true;
    setPending(true);
    window.speechSynthesis.speak(utterance);
    refresh();
  }

  // ===========================================================================================
  // chat and confirmations
  // ===========================================================================================
  function renderConfirmation(confirmation) {
    const box = document.createElement("div");
    box.className = "confirm";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "Confirmation needed");
    const tag = document.createElement("p");
    tag.className = "tag";
    const level = confirmation.level === null || confirmation.level === undefined ? "" : ` (level ${confirmation.level})`;
    tag.textContent = `Confirmation needed${level}`;
    const what = document.createElement("div");
    what.className = "what";
    what.textContent = confirmation.description || "This action needs your confirmation.";
    const actions = document.createElement("div");
    actions.className = "confirm-actions";
    const yes = document.createElement("button");
    yes.type = "button"; yes.className = "go"; yes.textContent = "Confirm";
    const no = document.createElement("button");
    no.type = "button"; no.textContent = "Cancel";
    const result = document.createElement("div");
    result.className = "result";
    const seconds = Number(confirmation.expires_in) > 0 ? Number(confirmation.expires_in) : 120;
    const lifetime = `Expires in ${seconds >= 90 ? Math.round(seconds / 60) + " minutes" : seconds + " seconds"}.`;
    const canVoice = confirmation.voice_confirm === true;
    const how = canVoice
      ? 'You can also answer "so" aloud or type "so".'
      : "This is a level 3 action: only a click here confirms it, never your voice.";
    result.textContent = `${lifetime} ${how}`;
    actions.append(yes, no);
    box.append(tag, what, actions, result);
    els.confirms.append(box);
    ui.pending += 1;
    let settled = false;
    let expiry = 0;

    function finish(outcomeLabel, message) {
      if (settled) return;
      settled = true;
      clearTimeout(expiry);
      actions.hidden = true;
      tag.textContent = outcomeLabel;
      box.classList.add("done");
      box.setAttribute("aria-label", outcomeLabel);
      if (message) result.textContent = message;
      ui.pending = Math.max(0, ui.pending - 1);
      const index = openConfirms.indexOf(entry);
      if (index !== -1) openConfirms.splice(index, 1);
      setTimeout(() => box.remove(), 6000);
      refresh();
    }

    const entry = {
      tool: confirmation.tool || "",
      resolveFromChat(event) {
        const label = event.status === "ok" ? "Confirmed" : event.status === "cancelled" ? "Cancelled" : "Not completed";
        finish(label, event.message || "");
      },
    };
    if (entry.tool) openConfirms.push(entry);

    expiry = setTimeout(() => {
      if (settled) return;
      yes.disabled = true; no.disabled = true;
      finish("Expired", "This confirmation expired. Ask again to get a new one.");
    }, seconds * 1000);

    async function resolve(approve) {
      yes.disabled = true; no.disabled = true;
      try {
        const outcome = await api("/api/confirm", {
          method: "POST",
          body: JSON.stringify({ token: confirmation.token, approve, conversation_id: state.conversationId }),
        });
        addLedger(outcome);
        setReply(outcome.message, outcome.status === "failed" || outcome.status === "denied");
        addMessage("assistant", outcome.message);
        finish(approve ? (outcome.status === "ok" ? "Confirmed" : "Not completed") : "Cancelled", outcome.message);
        speak(outcome.message);
      } catch (err) {
        result.textContent = err.message + " Ask again to get a new confirmation.";
        finish("Not completed");
      }
    }
    yes.addEventListener("click", () => resolve(true));
    no.addEventListener("click", () => resolve(false));
    refresh();
  }

  async function send(raw) {
    const text = (raw || "").trim();
    if (!text || state.busy) return;
    if (!state.online) { showBanner("ZIMBA is offline. Start the backend and try again."); return; }
    if (isSpeaking()) stopSpeaking();
    clearReply();
    addMessage("user", text);
    els.input.value = "";
    state.hearing = "";
    state.correction = false;
    state.busy = true;
    refresh();
    try {
      const body = { message: text };
      if (state.conversationId) body.conversation_id = state.conversationId;
      const result = await api("/api/chat", { method: "POST", body: JSON.stringify(body) });
      state.conversationId = result.conversation_id;
      const reply = String(result.reply || "");
      setReply(reply || "Done.");
      addMessage("assistant", reply || "Done.");
      (result.tool_events || []).forEach((event) => {
        addLedger(event);
        if (event.status !== "confirmation_required" && event.status !== "confirmation_requested") {
          const index = openConfirms.findIndex((c) => c.tool === event.tool);
          if (index !== -1) openConfirms[index].resolveFromChat(event);
        }
      });
      state.busy = false;
      if (result.confirmation) renderConfirmation(result.confirmation);
      speak(reply);
    } catch (err) {
      setReply(err.message, true);
      addMessage("assistant", err.message, "error");
      showBanner(err.message);
    } finally {
      state.busy = false;
      refresh();
      if (!window.matchMedia("(pointer: coarse)").matches) els.input.focus();
    }
  }

  // ===========================================================================================
  // composer, suggestions, controls
  // ===========================================================================================
  els.form.addEventListener("submit", (e) => { e.preventDefault(); send(els.input.value); });
  document.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => send(b.dataset.text || b.textContent)));

  // Browser speech recognition is the fallback only. In Chrome it sends audio to Google, so it needs internet.
  function ensureRecognition() {
    if (state.recognition) return state.recognition;
    const rec = new SpeechRecognitionImpl();
    rec.lang = navigator.language || "en-US";
    rec.interimResults = true;
    rec.onstart = () => { state.listening = true; state.hearing = ""; state.correction = false; refresh(); };
    rec.onresult = (e) => {
      let interim = "", finalText = "";
      for (let i = e.resultIndex; i < e.results.length; i += 1) {
        const words = String(e.results[i][0].transcript || "").trim();
        if (e.results[i].isFinal) finalText += (finalText ? " " : "") + words;
        else interim += (interim ? " " : "") + words;
      }
      if (finalText) {
        // Leave the words in the box so they can be corrected before sending.
        state.hearing = "";
        state.correction = true;
        els.input.value = finalText;
        state.wantListening = false;
        if (!window.matchMedia("(pointer: coarse)").matches) els.input.focus();
      } else if (interim) {
        state.hearing = interim;
        els.input.value = interim;
      }
      refresh();
    };
    rec.onerror = (e) => {
      if (e.error === "not-allowed" || e.error === "service-not-allowed") {
        showBanner("Microphone access is blocked. Allow it in the browser's site settings, or type instead.");
      } else if (e.error === "network") {
        showBanner("This browser's speech recognition needs internet. Type your command, or use ZIMBA's offline voice on Windows.");
      } else if (e.error !== "no-speech" && e.error !== "aborted") {
        showBanner(`Voice input stopped (${e.error}). You can still type.`);
      }
    };
    rec.onend = () => { state.listening = false; state.wantListening = false; voice.awake = false; refresh(); };
    state.recognition = rec;
    return rec;
  }

  function startBrowserListening() {
    if (!SpeechRecognitionImpl) {
      showBanner("This browser has no speech recognition. Type your commands instead.");
      return;
    }
    const rec = ensureRecognition();
    rec.continuous = false;
    state.wantListening = true;
    try { rec.start(); } catch (_err) { /* already started */ }
    refresh();
  }

  function stopBrowserListening() {
    state.wantListening = false;
    if (state.recognition) { try { state.recognition.stop(); } catch (_err) { /* not running */ } }
    refresh();
  }

  els.mic.addEventListener("click", () => {
    if (voice.enabled && voice.speech) {
      const path = voice.awake ? "/api/voice/sleep" : "/api/voice/wake";
      api(path, { method: "POST" }).catch((err) => showBanner(err.message));
    } else {
      (state.wantListening ? stopBrowserListening : startBrowserListening)();
    }
  });

  els.listenToggle.addEventListener("click", async () => {
    try {
      await api("/api/voice/listening", { method: "POST", body: JSON.stringify({ on: !voice.listening }) });
    } catch (err) { showBanner(err.message); }
  });

  els.speakToggle.addEventListener("click", async () => {
    if (voice.enabled) {
      const next = !voice.muted;
      voice.muted = next;
      renderToggles();
      refresh();
      try {
        await api("/api/voice/muted", { method: "POST", body: JSON.stringify({ muted: next }) });
        if (next) stopSpeaking();
      } catch (err) {
        showBanner(err.message);
        loadVoiceStatus();
      }
      return;
    }
    state.speakOn = !state.speakOn;
    renderToggles();
    if (!state.speakOn) stopSpeaking();
  });
  els.stopSpeaking.addEventListener("click", stopSpeaking);

  // downloadable documents (SRS and change log) shown in the activity drawer
  const DOC_LABELS = { pdf: "PDF", docx: "Word", md: "Markdown" };
  function formatSize(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  async function downloadDoc(doc, fmt) {
    try {
      const response = await fetch(fmt.url, { headers: { "X-Zimba-Token": token } });
      if (!response.ok) throw new Error(`Download failed (${response.status}).`);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = fmt.filename;
      link.rel = "noopener";
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 4000);
      showBanner(`Downloaded ${fmt.filename}`, "info");
    } catch (err) {
      showBanner(err.message || "Download failed.");
    }
  }
  function renderDocs(documents) {
    els.docsList.textContent = "";
    let total = 0;
    (documents || []).forEach((doc) => {
      const li = document.createElement("li");
      li.className = "doc-item";
      const title = document.createElement("span");
      title.className = "doc-title";
      title.textContent = doc.title || doc.name;
      li.appendChild(title);
      const formats = document.createElement("span");
      formats.className = "doc-formats";
      (doc.formats || []).forEach((fmt) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "doc-btn";
        const label = DOC_LABELS[fmt.format] || String(fmt.format).toUpperCase();
        const size = formatSize(Number(fmt.size));
        button.textContent = size ? `${label} | ${size}` : label;
        button.setAttribute("aria-label", `Download ${doc.title} as ${label}`);
        button.addEventListener("click", () => downloadDoc(doc, fmt));
        formats.appendChild(button);
        total += 1;
      });
      li.appendChild(formats);
      els.docsList.appendChild(li);
    });
    els.docsEmpty.hidden = total > 0;
    if (total === 0) els.docsEmpty.textContent = "No documents are available yet.";
  }
  async function loadDocs() {
    if (state.docsLoading || state.docsLoaded) return;
    state.docsLoading = true;
    try {
      const body = await api("/api/docs");
      renderDocs(body.documents);
      state.docsLoaded = true;
    } catch (err) {
      state.docsLoaded = false;
      els.docsEmpty.hidden = false;
      els.docsEmpty.textContent = err.message || "Could not load documents.";
    } finally {
      state.docsLoading = false;
    }
  }

  // activity drawer
  function setDrawer(open) {
    els.drawer.hidden = !open;
    els.drawerToggle.setAttribute("aria-expanded", String(open));
    if (open) {
      els.drawerClose.focus();
      const body = els.drawer.querySelector(".drawer-body");
      body.scrollTop = 0;
      loadDocs();
    } else {
      els.drawerToggle.focus();
    }
  }
  els.drawerToggle.addEventListener("click", () => setDrawer(els.drawer.hidden));
  els.drawerClose.addEventListener("click", () => setDrawer(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !els.drawer.hidden) setDrawer(false);
  });

  // ===========================================================================================
  // offline voice events from the backend
  // ===========================================================================================
  const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  async function loadVoiceStatus() {
    try {
      const status = await api("/api/voice/status");
      Object.assign(voice, status);
      if (!voice.speaking && !state.speaking && !state.speakPending) ui.replySpeaking = false;
    } catch (_err) { /* backend not reachable yet; the next health check retries */ }
    renderToggles();
    refresh();
  }

  function handleVoiceEvent(event) {
    switch (event.type) {
      case "wake":
        // A wake also cuts off anything being spoken, so clear the speaking flags the backend will not repeat.
        voice.awake = true; voice.speaking = false; state.speaking = false; ui.replySpeaking = false;
        state.hearing = ""; state.correction = false;
        setPending(false);
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        clearReply();
        if (!voice.speech) startBrowserListening(); // no offline recognizer: fall back to the browser's
        break;
      case "sleep":
        voice.awake = false;
        state.hearing = "";
        break;
      case "hearing":
        // Stream partial words while listening so they can be seen and corrected.
        if (event.text) {
          state.hearing = String(event.text);
          state.correction = false;
          els.input.value = state.hearing;
        }
        break;
      case "heard":
        // Put the final words in the box for correction instead of sending them immediately.
        state.hearing = "";
        state.correction = true;
        els.input.value = String(event.text || "");
        if (!window.matchMedia("(pointer: coarse)").matches) els.input.focus();
        break;
      case "speech_start": voice.speaking = true; setPending(false); break;
      case "speech_done": voice.speaking = false; if (!state.speaking) ui.replySpeaking = false; break;
      case "listening": voice.listening = !!event.on; if (!event.on) voice.awake = false; renderToggles(); break;
      case "muted":
        voice.muted = !!event.muted;
        renderToggles();
        if (voice.muted && "speechSynthesis" in window) window.speechSynthesis.cancel();
        break;
      case "battery": {
        const message = String(event.message || "The battery is low. Please plug in the charger.");
        setReply(message);
        addMessage("assistant", message);
        addLedger({ tool: "battery", status: "ok", message, level: 0 });
        showBanner(message, "warn");
        if (!event.spoken) speak(message);
        break;
      }
      case "ready": loadVoiceStatus(); break;
      case "error": showBanner(event.message || "The voice system reported an error."); break;
      default: break;
    }
    refresh();
  }

  async function pollVoice() {
    let after = null;
    for (;;) {
      if (!state.online) { await pause(3000); continue; }
      if (after === null) after = voice.since;
      try {
        const body = await api(`/api/voice/events?after=${after}&wait=15`);
        if (body.last < after) { // the backend restarted and its counter began again
          after = body.last;
          loadVoiceStatus();
          continue;
        }
        after = body.last;
        body.events.forEach(handleVoiceEvent);
      } catch (_err) {
        await pause(2000);
      }
    }
  }

  // ===========================================================================================
  // health, reminders, clock
  // ===========================================================================================
  async function checkHealth() {
    const was = state.online;
    try {
      const ctl = new AbortController();
      const killer = setTimeout(() => ctl.abort(), 5000);
      let response;
      try { response = await fetch("/api/health", { signal: ctl.signal }); } finally { clearTimeout(killer); }
      state.online = response.ok;
      if (response.ok) {
        try { state.provider = String((await response.json()).provider || ""); } catch (_err) { /* keep the last value */ }
      }
    } catch (_err) {
      state.online = false;
    }
    state.checked = true;
    if (state.online && !was) await loadVoiceStatus();
    if (state.online) loadDocs();
    refresh();
    setTimeout(checkHealth, state.online ? 20000 : 4000);
  }

  async function pollReminders() {
    if (!state.online) return;
    try {
      const { reminders } = await api("/api/notifications");
      (reminders || []).forEach((r) => {
        const text = `Reminder: ${r.message}`;
        setReply(text);
        addMessage("assistant", text);
        addLedger({ tool: "set_reminder", status: "ok", message: text, level: 1 });
        showBanner(text, "info");
        speak(text);
      });
      if ((reminders || []).length) refresh();
    } catch (_err) { /* transient; next poll retries */ }
  }

  function updateClock() {
    const d = new Date();
    els.clock.textContent = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) + "  " +
      d.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" });
  }

  // ===========================================================================================
  // start
  // ===========================================================================================
  window.zimbaOrb = { setLevel: (v) => { target = Math.max(0, Math.min(1, Number(v) || 0)); } };
  renderToggles();
  updateClock();
  setInterval(updateClock, 15000);
  refresh();
  checkHealth().then(pollReminders);
  pollVoice();
  setInterval(loadVoiceStatus, 30000);
  setInterval(pollReminders, 10000);
})();
