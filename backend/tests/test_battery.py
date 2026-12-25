from types import SimpleNamespace

from app.audio.hub import EventHub
from app.config import load_settings
from app.services.battery import BatteryWatcher


class FakeVoice:
    def __init__(self, speech_ok=True):
        self.speech_ok = speech_ok
        self.said = []

    def say(self, text, listen_after=True):
        self.said.append((text, listen_after))


def make(env, percent=80.0, plugged=False, voice=None, watch=True):
    cfg = load_settings({
        **env,
        "ZIMBA_BATTERY_WATCH": "on" if watch else "off",
        "ZIMBA_BATTERY_THRESHOLD": "10",
    })
    hub = EventHub()
    battery = SimpleNamespace(percent=percent, power_plugged=plugged)
    watcher = BatteryWatcher(cfg, hub, voice=voice, sensor=lambda: battery)
    return watcher, hub, battery


def battery_events(hub):
    return [e for e in hub.wait(0, 0)[0] if e["type"] == "battery"]


def test_below_ten_percent_reminds_once(env):
    voice = FakeVoice()
    watcher, hub, battery = make(env, percent=9.6, plugged=False, voice=voice)
    first = watcher.poll()
    assert first["available"] and first["percent"] == 9 and first["low"] is True
    assert first["notified"] is True and "9 percent" in first["message"]
    assert "plug in the charger" in first["message"]
    events = battery_events(hub)
    assert len(events) == 1
    assert events[0]["percent"] == 9 and events[0]["threshold"] == 10 and events[0]["spoken"] is True
    assert voice.said == [(first["message"], False)]  # reminder only, do not open the mic

    battery.percent = 7.0
    second = watcher.poll()
    assert second["low"] is True and second["notified"] is True
    assert second["message"] == first["message"]  # the active reminder stays visible in /api/battery
    assert second["percent"] == 7
    assert len(battery_events(hub)) == 1  # no spam while still low


def test_charging_above_threshold_resets_the_reminder(env):
    watcher, hub, battery = make(env, percent=8.0, plugged=False)
    watcher.poll()
    assert len(battery_events(hub)) == 1

    battery.power_plugged = True
    charging = watcher.poll()
    assert charging["low"] is False and charging["notified"] is False and charging["charging"] is True
    assert charging["message"] == ""

    battery.percent = 50.0
    battery.power_plugged = False
    watcher.poll()
    battery.percent = 6.0
    again = watcher.poll()
    assert again["low"] is True and again["notified"] is True
    assert len(battery_events(hub)) == 2


def test_threshold_is_strictly_below_ten(env):
    watcher, hub, _battery = make(env, percent=10.0, plugged=False)
    at_ten = watcher.poll()
    assert at_ten["low"] is False and at_ten["notified"] is False
    assert battery_events(hub) == []


def test_charging_battery_is_not_low(env):
    watcher, hub, _battery = make(env, percent=4.0, plugged=True)
    out = watcher.poll()
    assert out["low"] is False and out["notified"] is False and battery_events(hub) == []


def test_without_speech_engine_event_is_still_published(env):
    voice = FakeVoice(speech_ok=False)
    watcher, hub, _battery = make(env, percent=5.0, voice=voice)
    watcher.poll()
    events = battery_events(hub)
    assert len(events) == 1 and events[0]["spoken"] is False
    assert voice.said  # say() is called; the spoken flag reflects the engine state


def test_missing_or_failing_sensor_is_safe(env):
    cfg = load_settings({**env, "ZIMBA_BATTERY_WATCH": "on"})
    watcher = BatteryWatcher(cfg, EventHub(), sensor=lambda: None)
    assert watcher.poll()["available"] is False
    assert watcher.notified is False

    def boom():
        raise RuntimeError("no sensor")

    watcher._sensor = boom
    assert watcher.poll()["available"] is False


def test_watch_off_does_nothing(env):
    voice = FakeVoice()
    watcher, hub, _battery = make(env, percent=3.0, voice=voice, watch=False)
    out = watcher.poll()
    assert out["available"] is False and battery_events(hub) == [] and voice.said == []


def test_voice_say_failure_does_not_break_the_watcher(env):
    class BrokenToast:
        speech_ok = True

        def say(self, text, listen_after=True):
            raise RuntimeError("speaker gone")

    watcher, hub, _battery = make(env, percent=5.0, voice=BrokenToast())
    out = watcher.poll()
    assert out["low"] is True
    events = battery_events(hub)
    assert len(events) == 1 and events[0]["spoken"] is False
