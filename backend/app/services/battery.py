"""Battery watcher: remind the user to plug in the charger when the battery drops below the threshold."""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, Optional

import psutil

from app.audio.hub import EventHub
from app.config import Settings

logger = logging.getLogger("zimba.battery")


class BatteryWatcher:
    def __init__(
        self,
        settings: Settings,
        hub: EventHub,
        voice: Optional[Any] = None,
        sensor: Optional[Any] = None,
    ) -> None:
        self.settings = settings
        self.hub = hub
        self.voice = voice
        self._sensor = sensor if sensor is not None else getattr(psutil, "sensors_battery", None)
        self._notified = False
        self._last_message = ""
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.latest: Dict[str, Any] = {
            "available": False,
            "percent": None,
            "charging": None,
            "low": False,
            "threshold": settings.battery_threshold,
            "notified": False,
            "message": "",
            "checked_at": None,
        }

    @property
    def notified(self) -> bool:
        return self._notified

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="zimba-battery", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.poll()
            except Exception:
                logger.exception("battery poll failed")
            self._stop.wait(max(1, self.settings.battery_poll_seconds))

    def poll(self) -> Dict[str, Any]:
        if not self.settings.battery_watch:
            return self.latest
        try:
            sensor = self._sensor() if callable(self._sensor) else None
        except Exception:
            sensor = None
        if sensor is None or getattr(sensor, "percent", None) is None:
            self.latest.update({"available": False, "checked_at": time.time()})
            return self.latest
        percent = float(sensor.percent)
        charging = bool(getattr(sensor, "power_plugged", False))
        threshold = self.settings.battery_threshold
        shown = max(0, min(100, int(percent)))
        low = (not charging) and percent < threshold
        message = ""
        if not low:
            self._notified = False
            self._last_message = ""
        elif not self._notified:
            self._notified = True
            message = (
                f"Sir, the battery is at {shown} percent, below {threshold} percent. "
                "Please plug in the charger."
            )
            self._last_message = message
            spoken = False
            if self.voice is not None:
                try:
                    self.voice.say(message, False)
                    spoken = bool(getattr(self.voice, "speech_ok", False))
                except Exception:
                    logger.exception("could not speak the battery reminder")
            self.hub.publish(
                "battery",
                percent=shown,
                charging=False,
                threshold=threshold,
                message=message,
                spoken=spoken,
            )
        # While the battery is still low, keep reporting the active reminder text; a new
        # reminder is only published once the battery recovers or is plugged in.
        message = self._last_message if low else ""
        self.latest = {
            "available": True,
            "percent": shown,
            "charging": charging,
            "low": low,
            "threshold": threshold,
            "notified": self._notified,
            "message": message,
            "checked_at": time.time(),
        }
        return self.latest
