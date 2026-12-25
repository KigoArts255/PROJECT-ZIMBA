"""Clap detection on raw microphone audio. Pure Python, no model, works fully offline.

A clap is a sudden, loud burst that dies away quickly. Speech, music and humming rise gradually or
keep going, so they are rejected. A run of `clap_count` claps close together (three by default)
counts as the wake signal, and a longer run (applause, drumming, typing) is ignored until things
go quiet again.
"""
from __future__ import annotations

import array
import math
import sys
from collections import deque


class ClapDetector:
    """Feed 16-bit little-endian mono PCM with feed(); it returns True when the clap signal is heard."""

    def __init__(
        self,
        sample_rate: int = 16000,
        min_level: float = 0.05,
        ratio: float = 4.0,
        min_gap: float = 0.15,
        max_gap: float = 0.9,
        settle: float = 0.6,
        confirm: float = 0.1,
        decay: float = 0.4,
        cooldown: float = 1.5,
        frame_ms: int = 20,
        clap_count: int = 3,
    ) -> None:
        self.frame_len = max(1, sample_rate * frame_ms // 1000)
        per_second = 1000.0 / frame_ms
        self._clap_count = max(1, int(clap_count))
        self._min_level = min_level
        self._ratio = ratio
        self._min_gap = max(1, round(min_gap * per_second))
        self._max_gap = round(max_gap * per_second)
        self._settle = round(settle * per_second)
        self._confirm = max(2, round(confirm * per_second))
        self._decay = decay
        self._cooldown = round(cooldown * per_second)
        self._buffer = bytearray()
        self._t = 0
        self._history = deque([0.0, 0.0, 0.0], maxlen=3)
        self._floor = 0.005
        self._pending = None  # (start frame, peak loudness) of a sound that may be a clap
        self._onsets: list = []  # start frames of confirmed claps in the current attempt
        self._refractory_until = 0
        self._blocked_until = 0
        self._spoiled_until = 0
        self.last_level = 0.0
        self.claps_heard = 0  # confirmed single claps, used by the calibration tool

    @property
    def noise_floor(self) -> float:
        return self._floor

    def feed(self, pcm: bytes) -> bool:
        self._buffer.extend(pcm)
        size = self.frame_len * 2
        fired = False
        while len(self._buffer) >= size:
            chunk = bytes(self._buffer[:size])
            del self._buffer[:size]
            samples = array.array("h")
            samples.frombytes(chunk)
            if sys.byteorder == "big":
                samples.byteswap()
            rms = math.sqrt(sum(x * x for x in samples) / len(samples)) / 32768.0
            if self._step(rms):
                fired = True
        return fired

    def _step(self, level: float) -> bool:
        t = self._t
        self._t += 1
        self.last_level = level
        baseline = max(self._floor, sum(self._history) / len(self._history))
        if level < self._floor * 3 + 0.002:
            self._floor = self._floor * 0.98 + level * 0.02

        if self._pending is not None:
            start, peak = self._pending
            if t - start < 2:
                peak = max(peak, level)
                self._pending = (start, peak)
            if t - start >= self._confirm:
                self._pending = None
                if level <= peak * self._decay:  # died away quickly: a clap, not speech or music
                    self._confirmed(start)
                self._refractory_until = start + self._min_gap
        elif (
            level >= self._min_level
            and level >= self._ratio * max(baseline, 1e-4)
            and t >= self._refractory_until
            and t >= self._blocked_until
        ):
            self._pending = (t, level)
        self._history.append(level)

        if (
            len(self._onsets) == self._clap_count
            and self._pending is None
            and t - self._onsets[-1] >= self._settle
        ):
            self._onsets = []
            self._blocked_until = t + self._cooldown
            return True
        return False

    def _confirmed(self, start: int) -> None:
        if start < self._spoiled_until:
            self._spoiled_until = start + self._max_gap
            return
        self.claps_heard += 1
        if self._onsets and start - self._onsets[-1] > self._max_gap:
            self._onsets = []
        self._onsets.append(start)
        if len(self._onsets) > self._clap_count:  # too many in a row is applause or noise, not a signal
            self._onsets = []
            self._spoiled_until = start + self._max_gap
