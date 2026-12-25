"""The always-ready voice layer: wake by clapping or by saying "Zimba", then listen, then sleep.

Everything runs offline. Claps are detected from raw microphone audio. Speech recognition and spoken
replies use the speech engine built into Windows, through scripts/speech_host.ps1.

All state changes happen on one worker thread, so the pieces never race each other.
"""
from __future__ import annotations

import logging
import queue
import re
import threading
import time
import webbrowser
from typing import Callable, Optional

from app.audio.claps import ClapDetector
from app.audio.hub import EventHub
from app.audio.host import HostError, SpeechHost
from app.audio.mic import SAMPLE_RATE, Microphone, MicError
from app.config import PROJECT_DIR, Settings

logger = logging.getLogger("zimba.voice")


class VoiceService:
    def __init__(
        self,
        settings: Settings,
        hub: EventHub,
        host_factory: Callable[[Callable[[dict], None]], object],
        mic_factory: Callable[[Callable[[bytes], None]], object],
        open_ui: Optional[Callable[[], None]] = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings
        self.hub = hub
        self.clock = clock
        self._host_factory = host_factory
        self._mic_factory = mic_factory
        self._open_ui = open_ui or (lambda: None)
        self.detector = ClapDetector(
            SAMPLE_RATE, min_level=settings.clap_min_level, clap_count=settings.clap_count
        )
        self._strip = re.compile(
            r"^(?:(?:hey|ok|okay)\s+)?(?:" + "|".join(re.escape(w) for w in settings.wake_words) + r")\b[\s,.:;!-]*",
            re.IGNORECASE,
        )
        self.host = None
        self.mic = None
        self.listening = True          # the privacy switch: off means the microphone is closed
        self.awake = False
        self.speaking = False
        self.muted = False             # mute stops spoken replies; listening still works
        self.clap_ok = False
        self.speech_ok = False
        self.errors: list = []
        self._deadline: Optional[float] = None       # when to give up waiting for a command
        self._awake_until = 0.0
        self._listen_after_speech = False
        self._last_open = -1e9
        self._queue: "queue.Queue" = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._threaded = False
        self._closing = False

    # ---- lifecycle -----------------------------------------------------------------------------
    def start(self, threaded: bool = True) -> None:
        if self.host is not None:  # already running: starting twice must not open a second microphone
            return
        self._threaded = threaded
        self.host = self._host_factory(lambda event: self.submit("host", event))
        self.mic = self._mic_factory(self._on_audio)
        if self.settings.clap_enabled:
            self._start_mic()
        try:
            self.host.start()
        except HostError as exc:
            self._error(str(exc))
        if threaded:
            self._thread = threading.Thread(target=self._run, name="zimba-voice", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._closing = True
        self._queue.put(None)
        if self._thread:
            self._thread.join(timeout=3)
        if self.mic:
            self.mic.stop()
        if self.host:
            self.host.close()

    def _start_mic(self) -> None:
        try:
            self.mic.start()
            self.clap_ok = True
        except MicError as exc:
            self.clap_ok = False
            self._error(str(exc))

    def _error(self, message: str) -> None:
        logger.warning("voice: %s", message)
        self.errors = (self.errors + [message])[-5:]
        self.hub.publish("error", message=message)

    # ---- inputs (safe to call from any thread) -------------------------------------------------
    def submit(self, kind: str, *args) -> None:
        if self._threaded:
            self._queue.put((kind, args))
        else:
            self._handle(kind, args)

    def _on_audio(self, pcm: bytes) -> None:
        if self.listening and self.detector.feed(pcm):
            self.submit("wake", "claps", "")

    def wake(self, source: str = "button") -> None:
        self.submit("wake", source, "")

    def say(self, text: str, listen_after: bool = True) -> None:
        self.submit("say", text, listen_after)

    def stop_speaking(self) -> None:
        self.submit("stop")

    def sleep(self) -> None:
        self.submit("sleep", "manual")

    def set_listening(self, on: bool) -> None:
        self.submit("listening", bool(on))

    def set_muted(self, muted: bool) -> None:
        self.submit("muted", bool(muted))

    # ---- worker --------------------------------------------------------------------------------
    def _run(self) -> None:
        while not self._closing:
            try:
                item = self._queue.get(timeout=0.25)
            except queue.Empty:
                item = ("tick", ())
            if item is None:
                return
            try:
                self._handle(*item)
            except Exception:  # a bad event must never kill the voice thread
                logger.exception("voice event failed")

    def _handle(self, kind: str, args: tuple) -> None:
        getattr(self, "_on_" + kind)(*args)

    def _on_tick(self) -> None:
        now = self.clock()
        if self.speaking or not self.awake:
            return
        if self._deadline is not None and now >= self._deadline:
            self._go_to_sleep("timeout")
        elif self._deadline is None and now >= self._awake_until:
            self._go_to_sleep("idle")

    def _on_wake(self, source: str, rest: str = "") -> None:
        if not self.listening and source != "button":
            return
        now = self.clock()
        if self.speaking and self.host:
            self.host.stop_speaking()
            self.speaking = False
        self.awake = True
        self._awake_until = now + self.settings.awake_seconds
        self._deadline = None
        self._listen_after_speech = False
        self.hub.publish("wake", source=source)
        self._ensure_ui(now)
        if rest.strip():
            self._on_heard_text(rest)
            return
        if self.speech_ok and self.host and not self.muted:
            self._listen_after_speech = True
            self.host.set_mode("command")
            self.host.say(self.settings.wake_greeting or "Welcome Sir")
        elif self.speech_ok and self.host:
            # Muted: no spoken greeting, but still listen for the command.
            self.host.set_mode("command" if self.listening else "off")
            self._deadline = now + self.settings.command_seconds
        else:
            self._deadline = now + self.settings.command_seconds  # the page listens instead

    def _on_say(self, text: str, listen_after: bool) -> None:
        if self.muted:
            return
        if not (self.speech_ok and self.host and text.strip()):
            return
        self._listen_after_speech = bool(listen_after and self.awake and self.listening)
        # Keep only the wake grammar active during playback. This enables spoken
        # barge-in without treating ordinary background speech as a command.
        self.host.set_mode("barge" if self.listening else "off")
        self.host.say(text[:600])

    def _on_stop(self) -> None:
        # A manual stop while awake should return to command capture, not leave
        # the recognizer disabled. When asleep, restore wake-word detection.
        self._listen_after_speech = bool(self.awake and self.listening)
        if self.host:
            self.host.stop_speaking()
            self.host.set_mode("command" if self.awake and self.listening else
                               "wake" if self.listening else "off")

    def _on_sleep(self, reason: str = "manual") -> None:
        self._go_to_sleep(reason)

    def _on_listening(self, on: bool) -> None:
        self.listening = on
        if on:
            if self.settings.clap_enabled and not self.clap_ok:
                self._start_mic()
            if self.host:
                self.host.set_mode("wake")
        else:
            if self.mic:
                self.mic.stop()
                self.clap_ok = False
            if self.host:
                self.host.set_mode("off")
            self.awake = False
            self._deadline = None
        self.hub.publish("listening", on=on)

    def _on_muted(self, muted: bool) -> None:
        self.muted = bool(muted)
        if self.muted and self.host and self.speaking:
            self.host.stop_speaking()
            self.speaking = False
            if self.listening:
                self.host.set_mode("command" if self.awake else "wake")
        self.hub.publish("muted", muted=self.muted)

    def _go_to_sleep(self, reason: str) -> None:
        was_awake = self.awake
        self.awake = False
        self._deadline = None
        self._listen_after_speech = False
        if self.host and self.speech_ok:
            self.host.set_mode("wake" if self.listening else "off")
        if was_awake:
            self.hub.publish("sleep", reason=reason)

    def _ensure_ui(self, now: float) -> None:
        if self.hub.seconds_since_poll() > 15 and now - self._last_open > 20:
            self._last_open = now
            try:
                self._open_ui()
            except Exception:
                logger.exception("could not open the browser")

    # ---- events from the speech host -----------------------------------------------------------
    def _on_host(self, event: dict) -> None:
        kind = event.get("type")
        now = self.clock()
        if kind == "ready":
            self.speech_ok = True
            if self.listening:
                self.host.set_mode("wake")
            self.hub.publish("ready", speech=True, clap=self.clap_ok)
        elif kind == "wake":
            self._on_wake("voice", str(event.get("rest") or ""))
        elif kind == "hearing":
            text = str(event.get("text") or "").strip()
            if text and self.awake and self.listening and not self.speaking:
                self.hub.publish("hearing", text=text)
        elif kind == "heard":
            if self.awake and self._deadline is not None:
                self._on_heard_text(str(event.get("text") or ""))
        elif kind == "speech_start":
            self.speaking = True
            self.hub.publish("speech_start")
        elif kind == "speech_done":
            self.speaking = False
            self.hub.publish("speech_done")
            if self.awake and self._listen_after_speech:
                self._listen_after_speech = False
                self._awake_until = now + self.settings.awake_seconds
                self._deadline = now + self.settings.command_seconds
                self.host.set_mode("command")
            elif self.host:
                # Speech may have been a reminder delivered while asleep.
                self.host.set_mode("wake" if self.listening else "off")
        elif kind == "error":
            if event.get("where") == "start":
                self.speech_ok = False
            self._error(str(event.get("message") or "Speech engine error"))
        elif kind == "host_exit":
            if not self._closing:
                self.speech_ok = False
                detail = str(event.get("detail") or "").strip()
                self._error("The offline speech engine stopped." + (f" {detail}" if detail else ""))

    def _on_heard_text(self, text: str) -> None:
        now = self.clock()
        text = self._strip.sub("", text.strip(), count=1).strip()
        if not text:  # only the wake word was heard: keep waiting for the command
            if self.host and self.speech_ok:
                self.host.set_mode("command")
            self._deadline = now + self.settings.command_seconds
            return
        self._deadline = None
        self._awake_until = now + self.settings.awake_seconds
        self.hub.publish("heard", text=text)

    # ---- status --------------------------------------------------------------------------------
    def status(self) -> dict:
        return {
            "enabled": True,
            "clap": self.clap_ok,
            "speech": self.speech_ok,
            "listening": self.listening,
            "awake": self.awake,
            "speaking": self.speaking,
            "muted": self.muted,
            "wake_words": list(self.settings.wake_words),
            "clap_count": self.settings.clap_count,
            "voice_gender": self.settings.voice_gender,
            "errors": list(self.errors),
            "since": self.hub.replay_from(),
        }


def build_voice_service(settings: Settings, hub: EventHub) -> VoiceService:
    """The real service: Windows speech engine plus the real microphone, opening the page in a browser."""
    url = f"http://{settings.host}:{settings.port}/"

    def host_factory(on_event):
        return SpeechHost(
            PROJECT_DIR / "scripts" / "speech_host.ps1", on_event, settings.wake_words,
            settings.wake_confidence, voice_gender=settings.voice_gender,
        )

    def mic_factory(on_audio):
        return Microphone(on_audio)

    return VoiceService(settings, hub, host_factory, mic_factory, open_ui=lambda: webbrowser.open(url))
