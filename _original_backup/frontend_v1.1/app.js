(() => {
  "use strict";

  const token = document.querySelector('meta[name="zimba-token"]').content;
  const $ = (id) => document.getElementById(id);
  const els = {
    mark: $("status-mark"), statusText: $("status-text"), banner: $("banner"), bannerText: $("banner-text"),
    bannerClose: $("banner-close"), transcript: $("transcript"), empty: $("empty"), ledger: $("ledger"),
    ledgerEmpty: $("ledger-empty"), ledgerCount: $("ledger-count"), clock: $("local-clock"), form: $("composer"), input: $("input"), send: $("send"), mic: $("mic"),
    speakToggle: $("speak-toggle"), listenToggle: $("listen-toggle"), stopSpeaking: $("stop-speaking"),
    conversation: document.querySelector(".conversation"),
  };

  const state = {
    conversationId: null, busy: false, online: false, speakOn: true,
    wantListening: false, listening: false, speaking: false, recognition: null,
  };
  // Offline voice (clap or "Zimba" wake, Windows speech engine) is run by the backend. This mirrors its state.
  const voice = { enabled: false, clap: false, speech: false, listening: true, awake: false, speaking: false, since: 0 };

  const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;

  // ---- helpers ------------------------------------------------------------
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

  function setMark(markState, text) {
    els.mark.dataset.state = markState;
    els.statusText.textContent = text;
  }

  function refreshStatus() {
    if (!state.online) return setMark("offline", "Offline. Can't reach the backend.");
    if (state.busy) return setMark("thinking", "Working on it");
    if (state.speaking || voice.speaking) {
      const interruptHint = voice.speech && voice.listening ? ' — say "Zimba" to interrupt' : "";
      return setMark("speaking", `Speaking${interruptHint}`);
    }
    if (voice.awake || state.listening) return setMark("listening", "Listening. Go ahead.");
    if (voice.enabled && voice.listening && (voice.clap || voice.speech)) {
      const how = voice.clap && voice.speech ? "Clap twice or say \"Zimba\""
        : voice.clap ? "Clap twice" : "Say \"Zimba\"";
      return setMark("idle", `Asleep. ${how} to wake me.`);
    }
    if (voice.enabled && !voice.listening) return setMark("idle", "Microphone is off");
    return setMark("idle", "Ready");
  }

  function showBanner(message) {
    els.bannerText.textContent = message;
    els.banner.hidden = false;
  }
  els.bannerClose.addEventListener("click", () => { els.banner.hidden = true; });

  function updateEmpty() { els.empty.hidden = els.transcript.children.length > 0; }

  function scrollToEnd() {
    els.conversation.scrollTop = els.conversation.scrollHeight;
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
    updateEmpty();
    scrollToEnd();
    return li;
  }

  function addSkeleton() {
    const li = document.createElement("li");
    li.className = "msg assistant";
    li.setAttribute("aria-label", "ZIMBA is replying");
    const sk = document.createElement("div");
    sk.className = "skeleton";
    sk.append(document.createElement("span"), document.createElement("span"));
    li.append(sk);
    els.transcript.append(li);
    updateEmpty();
    scrollToEnd();
    return li;
  }

  function addLedger(event) {
    const li = document.createElement("li");
    li.className = "entry";
    const head = document.createElement("div");
    head.className = "head";
    const tool = document.createElement("span");
    tool.className = "tool";
    tool.textContent = event.tool;
    const status = document.createElement("span");
    status.className = `state ${event.status}`;
    status.textContent = event.status.replace(/_/g, " ");
    head.append(tool, status);
    const detail = document.createElement("div");
    detail.className = "detail";
    detail.textContent = event.message;
    const meta = document.createElement("div");
    meta.className = "meta";
    const level = event.level === null || event.level === undefined ? "" : `Level ${event.level}, `;
    meta.textContent = level + new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    li.append(head, detail, meta);
    els.ledger.prepend(li);
    els.ledgerEmpty.hidden = true;
  }

  // ---- speech out ---------------------------------------------------------
  // Replies are spoken by the backend's offline engine when it has one. Otherwise the browser speaks,
  // preferring voices installed on this computer so that it still works with no internet.
  function localVoice() {
    const voices = window.speechSynthesis.getVoices();
    return voices.find((v) => v.localService && /^en/i.test(v.lang)) || voices.find((v) => v.localService) || null;
  }

  function stopSpeaking() {
    if (voice.speech) api("/api/voice/stop", { method: "POST" }).catch(() => {});
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    state.speaking = false;
    voice.speaking = false;
    els.stopSpeaking.hidden = true;
    refreshStatus();
  }

  function speak(text) {
    if (!state.speakOn || !text) return;
    if (voice.speech) {
      api("/api/voice/say", { method: "POST", body: JSON.stringify({ text: text.slice(0, 600), listen_after: true }) })
        .catch(() => {});
      return;
    }
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text.slice(0, 600));
    const chosen = localVoice();
    if (chosen) utterance.voice = chosen;
    const done = () => { state.speaking = false; els.stopSpeaking.hidden = true; refreshStatus(); };
    utterance.onstart = () => { state.speaking = true; els.stopSpeaking.hidden = false; refreshStatus(); };
    utterance.onend = done;
    utterance.onerror = done;
    window.speechSynthesis.speak(utterance);
  }

  // ---- chat ---------------------------------------------------------------
  function renderConfirmation(li, confirmation) {
    const box = document.createElement("div");
    box.className = "confirm";
    const what = document.createElement("div");
    what.className = "what";
    what.textContent = confirmation.description;
    const actions = document.createElement("div");
    actions.className = "confirm-actions";
    const yes = document.createElement("button");
    yes.type = "button"; yes.className = "go"; yes.textContent = "Confirm";
    const no = document.createElement("button");
    no.type = "button"; no.textContent = "Cancel";
    const result = document.createElement("div");
    result.className = "result";
    result.textContent = `Expires in ${Math.round((confirmation.expires_in || 120) / 60)} minutes.`;
    actions.append(yes, no);
    box.append(what, actions, result);
    li.append(box);
    scrollToEnd();

    async function resolve(approve) {
      yes.disabled = true; no.disabled = true;
      try {
        const outcome = await api("/api/confirm", {
          method: "POST",
          body: JSON.stringify({ token: confirmation.token, approve, conversation_id: state.conversationId }),
        });
        addLedger(outcome);
        result.textContent = outcome.message;
        actions.hidden = true;
        speak(outcome.message);
      } catch (err) {
        result.textContent = err.message + " Ask again to get a new confirmation.";
        actions.hidden = true;
      }
    }
    yes.addEventListener("click", () => resolve(true));
    no.addEventListener("click", () => resolve(false));
  }

  async function send(raw) {
    const text = (raw || "").trim();
    if (!text || state.busy) return;
    if (!state.online) { showBanner("ZIMBA is offline. Start the backend and try again."); return; }
    if (state.speaking || voice.speaking) stopSpeaking();
    addMessage("user", text);
    els.input.value = "";
    autosize();
    state.busy = true;
    els.send.disabled = true;
    refreshStatus();
    const skeleton = addSkeleton();
    try {
      const body = { message: text };
      if (state.conversationId) body.conversation_id = state.conversationId;
      const result = await api("/api/chat", { method: "POST", body: JSON.stringify(body) });
      state.conversationId = result.conversation_id;
      skeleton.remove();
      const li = addMessage("assistant", result.reply);
      result.tool_events.forEach(addLedger);
      if (result.confirmation) renderConfirmation(li, result.confirmation);
      speak(result.reply);
    } catch (err) {
      skeleton.remove();
      addMessage("assistant", err.message, "error");
      showBanner(err.message);
    } finally {
      state.busy = false;
      els.send.disabled = !state.online;
      refreshStatus();
      els.input.focus();
    }
  }

  // ---- composer -----------------------------------------------------------
  function autosize() {
    els.input.style.height = "auto";
    els.input.style.height = Math.min(els.input.scrollHeight, 152) + "px";
  }
  els.input.addEventListener("input", autosize);
  els.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(els.input.value); }
  });
  els.form.addEventListener("submit", (e) => { e.preventDefault(); send(els.input.value); });
  document.querySelectorAll(".example").forEach((b) => b.addEventListener("click", () => send(b.dataset.text)));

  // ---- speech in ----------------------------------------------------------
  // Fallback only: the browser's own recognizer. In Chrome it sends audio to Google, so it needs internet.
  function updateMic() {
    els.mic.setAttribute("aria-pressed", String(state.wantListening));
    els.mic.setAttribute("aria-label", state.wantListening ? "Stop voice input" : "Start voice input");
    refreshStatus();
  }

  function ensureRecognition() {
    if (state.recognition) return state.recognition;
    const rec = new SpeechRecognitionImpl();
    rec.lang = navigator.language || "en-US";
    rec.interimResults = false;
    rec.onstart = () => { state.listening = true; refreshStatus(); };
    rec.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i += 1) {
        if (e.results[i].isFinal) send(e.results[i][0].transcript.trim());
      }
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
    rec.onend = () => { state.listening = false; state.wantListening = false; voice.awake = false; updateMic(); };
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
    updateMic();
  }

  function stopBrowserListening() {
    state.wantListening = false;
    if (state.recognition) { try { state.recognition.stop(); } catch (_err) { /* not running */ } }
    updateMic();
  }

  els.mic.addEventListener("click", () => {
    if (voice.enabled && voice.speech) {
      api("/api/voice/wake", { method: "POST" }).catch((err) => showBanner(err.message));
    } else {
      (state.wantListening ? stopBrowserListening : startBrowserListening)();
    }
  });

  function renderListenToggle() {
    els.listenToggle.hidden = !voice.enabled;
    els.listenToggle.setAttribute("aria-pressed", String(voice.listening));
    const stateLabel = els.listenToggle.querySelector(".control-state");
    if (stateLabel) stateLabel.textContent = voice.listening ? "ON" : "OFF";
  }

  els.listenToggle.addEventListener("click", async () => {
    try {
      await api("/api/voice/listening", { method: "POST", body: JSON.stringify({ on: !voice.listening }) });
    } catch (err) { showBanner(err.message); }
  });

  els.speakToggle.addEventListener("click", () => {
    state.speakOn = !state.speakOn;
    els.speakToggle.setAttribute("aria-pressed", String(state.speakOn));
    const stateLabel = els.speakToggle.querySelector(".control-state");
    if (stateLabel) stateLabel.textContent = state.speakOn ? "ON" : "OFF";
    if (!state.speakOn) stopSpeaking();
  });
  els.stopSpeaking.addEventListener("click", stopSpeaking);

  // ---- offline voice events from the backend --------------------------------
  const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  async function loadVoiceStatus() {
    try {
      Object.assign(voice, await api("/api/voice/status"));
    } catch (_err) { /* backend not reachable yet; the next health check retries */ }
    renderListenToggle();
    refreshStatus();
  }

  function handleVoiceEvent(event) {
    switch (event.type) {
      case "wake":
        voice.awake = true;
        if (!voice.speech) startBrowserListening(); // no offline recognizer: fall back to the browser's
        break;
      case "sleep": voice.awake = false; break;
      case "heard": send(event.text); break;
      case "speech_start": voice.speaking = true; els.stopSpeaking.hidden = false; break;
      case "speech_done": voice.speaking = false; els.stopSpeaking.hidden = state.speaking ? false : true; break;
      case "listening": voice.listening = event.on; if (!event.on) voice.awake = false; renderListenToggle(); break;
      case "ready": loadVoiceStatus(); break;
      case "error": showBanner(event.message); break;
      default: break;
    }
    refreshStatus();
  }

  async function pollVoice() {
    let after = null;
    for (;;) {
      if (!state.online || !voice.enabled) { await pause(3000); continue; }
      if (after === null) after = voice.since;
      try {
        const body = await api(`/api/voice/events?after=${after}&wait=15`);
        after = body.last;
        body.events.forEach(handleVoiceEvent);
      } catch (_err) {
        await pause(2000);
      }
    }
  }

  // ---- health and reminders ----------------------------------------------
  async function checkHealth() {
    try {
      const response = await fetch("/api/health");
      state.online = response.ok;
    } catch (_err) {
      state.online = false;
    }
    els.send.disabled = !state.online || state.busy;
    refreshStatus();
  }

  async function pollReminders() {
    if (!state.online) return;
    try {
      const { reminders } = await api("/api/notifications");
      reminders.forEach((r) => {
        const text = `Reminder: ${r.message}`;
        addMessage("assistant", text);
        addLedger({ tool: "set_reminder", status: "ok", message: text, level: 1 });
        speak(text);
      });
    } catch (_err) { /* transient; next poll retries */ }
  }

  function updateClock() {
    if (!els.clock) return;
    const now = new Date();
    els.clock.textContent = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
  }

  updateClock();
  setInterval(updateClock, 1000);
  updateEmpty();
  checkHealth().then(loadVoiceStatus).then(pollReminders);
  pollVoice();
  setInterval(checkHealth, 20000);
  setInterval(loadVoiceStatus, 30000);
  setInterval(pollReminders, 10000);
  els.input.focus();
})();
