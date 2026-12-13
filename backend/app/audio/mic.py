"""Microphone capture for clap detection. Audio stays in memory and is never saved or sent anywhere."""
from __future__ import annotations

from typing import Callable

SAMPLE_RATE = 16000
BLOCK_FRAMES = 320  # 20 ms


class MicError(RuntimeError):
    """The microphone could not be opened."""


class Microphone:
    def __init__(self, on_audio: Callable[[bytes], None], device=None) -> None:
        self._on_audio = on_audio
        self._device = device
        self._stream = None

    def start(self) -> None:
        try:
            import sounddevice
        except Exception as exc:  # missing package or missing PortAudio
            raise MicError("The 'sounddevice' package is not installed, so clap wake is unavailable.") from exc

        def callback(indata, _frames, _time, _status):
            self._on_audio(bytes(indata))

        try:
            self._stream = sounddevice.RawInputStream(
                samplerate=SAMPLE_RATE, blocksize=BLOCK_FRAMES, channels=1, dtype="int16",
                device=self._device, callback=callback,
            )
            self._stream.start()
        except Exception as exc:
            self._stream = None
            raise MicError(f"Could not open the microphone: {exc}") from exc

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:  # already closed or device unplugged
                pass
