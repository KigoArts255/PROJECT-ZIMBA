"""Runs scripts/speech_host.ps1: offline speech recognition and speech output via Windows SAPI."""
from __future__ import annotations

import base64
import json
import logging
import os
import subprocess
import threading
from pathlib import Path
from typing import Callable, Iterable

logger = logging.getLogger("zimba.voice")


class HostError(RuntimeError):
    """The speech host could not be started."""


class SpeechHost:
    def __init__(
        self,
        script: Path,
        on_event: Callable[[dict], None],
        wake_words: Iterable[str],
        wake_confidence: float,
        powershell: str = "powershell.exe",
        voice_gender: str = "male",
    ) -> None:
        self._script = script
        self._on_event = on_event
        self._words = ",".join(wake_words)
        self._confidence = wake_confidence
        self._powershell = powershell
        self._gender = voice_gender if voice_gender in ("male", "female", "any") else "male"
        self._proc = None
        self._lock = threading.Lock()
        self._stderr_tail: list = []

    @property
    def alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self) -> None:
        if os.name != "nt":
            raise HostError("Offline speech needs Windows. It is not available on this system.")
        if not self._script.is_file():
            raise HostError(f"Speech script not found: {self._script}")
        command = [
            self._powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", str(self._script), "-WakeWords", self._words,
            "-WakeConfidence", str(self._confidence), "-VoiceGender", self._gender,
        ]
        try:
            self._proc = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            raise HostError(f"Could not start PowerShell: {exc}") from exc
        threading.Thread(target=self._read_stdout, name="zimba-host-out", daemon=True).start()
        threading.Thread(target=self._read_stderr, name="zimba-host-err", daemon=True).start()

    def _read_stdout(self) -> None:
        proc = self._proc
        for raw in proc.stdout:
            line = raw.decode("utf-8", errors="replace").strip().lstrip("﻿")
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                logger.debug("Ignoring non-JSON host output: %r", line[:200])
                continue
            if isinstance(event, dict) and isinstance(event.get("type"), str):
                self._on_event(event)
        self._on_event({"type": "host_exit", "detail": " ".join(self._stderr_tail[-3:])})

    def _read_stderr(self) -> None:
        for raw in self._proc.stderr:
            line = raw.decode("utf-8", errors="replace").strip()
            if line:
                self._stderr_tail = (self._stderr_tail + [line])[-10:]
                logger.warning("speech host: %s", line[:300])

    def _send(self, line: str) -> None:
        with self._lock:
            if not self.alive:
                return
            try:
                self._proc.stdin.write((line + "\n").encode("utf-8"))
                self._proc.stdin.flush()
            except OSError:
                logger.warning("Could not write to the speech host")

    def set_mode(self, mode: str) -> None:
        if mode in ("wake", "command", "barge", "off"):
            self._send(f"MODE {mode}")

    def say(self, text: str) -> None:
        text = (text or "").strip()
        if text:
            self._send("SAY " + base64.b64encode(text.encode("utf-8")).decode("ascii"))

    def stop_speaking(self) -> None:
        self._send("STOP")

    def close(self) -> None:
        if self._proc is None:
            return
        self._send("QUIT")
        try:
            self._proc.stdin.close()
        except OSError:
            pass
        try:
            self._proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self._proc.kill()
