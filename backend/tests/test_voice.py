import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.audio.hub import EventHub
from app.audio.host import HostError, SpeechHost
from app.audio.mic import MicError
from app.audio.voice import VoiceService
from app.config import ConfigError, load_settings
from app.main import create_app
from tests.conftest import HEADERS
from tests.test_claps import RATE, Sound, to_pcm


class FakeHost:
    def __init__(self, on_event):
        self.on_event = on_event
        self.calls = []
        self.started = False
        self.closed = False
        self.fail = None

    def start(self):
        if self.fail:
            raise HostError(self.fail)
        self.started = True

    def set_mode(self, mode):
        self.calls.append(("mode", mode))

    def say(self, text):
        self.calls.append(("say", text))

    def stop_speaking(self):
        self.calls.append(("stop",))

    def close(self):
        self.closed = True

    def modes(self):
        return [c[1] for c in self.calls if c[0] == "mode"]

    def said(self):
        return [c[1] for c in self.calls if c[0] == "say"]


class FakeMic:
    def __init__(self, on_audio):
        self.on_audio = on_audio
        self.running = False
        self.fail = None

    def start(self):
        if self.fail:
            raise MicError(self.fail)
        self.running = True

    def stop(self):
        self.running = False


class Harness:
    def __init__(self, settings, host_fail=None, mic_fail=None, threaded=False):
        self.now = [100.0]
        self.opened = []
        self.hub = EventHub()
        holder = {}

        def host_factory(on_event):
            holder["host"] = FakeHost(on_event)
            holder["host"].fail = host_fail
            return holder["host"]

        def mic_factory(on_audio):
            holder["mic"] = FakeMic(on_audio)
            holder["mic"].fail = mic_fail
            return holder["mic"]

        self.service = VoiceService(
            settings, self.hub, host_factory, mic_factory,
            open_ui=lambda: self.opened.append(1), clock=lambda: self.now[0],
        )
        self.service.start(threaded=threaded)
        self.host = holder["host"]
        self.mic = holder["mic"]

    def host_says(self, **event):
        self.service.submit("host", event)

    def advance(self, seconds):
        self.now[0] += seconds
        self.service.submit("tick")

    def events(self, kind=None):
        events, _ = self.hub.wait(0, 0)
        return [e for e in events if kind is None or e["type"] == kind]


@pytest.fixture
def voice(settings):
    h = Harness(settings)
    h.host_says(type="ready", recognizer="en-US")
    return h


def test_three_claps_wake_and_greet(voice):
    sound = Sound(5)
    sound.clap(1.0)
    sound.clap(1.4)
    sound.clap(1.8)
    pcm = to_pcm(sound.samples)
    for i in range(0, len(pcm), 640):
        voice.mic.on_audio(pcm[i:i + 640])
    assert voice.service.awake
    assert [e["source"] for e in voice.events("wake")] == ["claps"]
    assert voice.host.said() == ["Welcome Sir"]
    assert voice.host.modes()[-1] == "command"
    assert voice.opened == [1]  # no page was open, so one was launched


def test_page_is_not_reopened_when_it_is_already_polling(voice):
    voice.hub.touch()
    voice.service.wake("voice")
    assert voice.opened == []


def test_full_conversation_then_sleep(voice):
    voice.host_says(type="wake", source="voice", rest="")
    assert voice.service.awake
    voice.host_says(type="speech_start")
    voice.host_says(type="speech_done")  # "Yes?" finished: now it listens
    assert voice.host.modes()[-1] == "command"
    voice.host_says(type="heard", text="zimba what time is it", confidence=0.8)
    assert [e["text"] for e in voice.events("heard")] == ["what time is it"]  # wake word removed

    voice.service.say("It is ten past three.", True)  # the page speaks the reply
    assert voice.host.said()[-1] == "It is ten past three."
    voice.host_says(type="speech_done")
    assert voice.host.modes()[-1] == "command"  # still awake, so it listens for a follow-up

    voice.advance(settings_seconds(voice, "command_seconds") + 1)  # nothing more is said
    assert not voice.service.awake
    assert voice.host.modes()[-1] == "wake"
    assert [e["reason"] for e in voice.events("sleep")] == ["timeout"]


def settings_seconds(voice, name):
    return getattr(voice.service.settings, name)


def test_wake_word_and_command_in_one_breath(voice):
    voice.host_says(type="wake", source="voice", rest="open notepad")
    assert [e["text"] for e in voice.events("heard")] == ["open notepad"]
    assert voice.host.said() == []  # no "Yes?" needed


def test_only_the_wake_word_keeps_waiting_for_a_command(voice):
    voice.host_says(type="wake", source="voice", rest="")
    voice.host_says(type="speech_done")
    voice.host_says(type="heard", text="hey zimba")
    assert voice.events("heard") == []
    assert voice.host.modes()[-1] == "command"


def test_idle_awake_state_times_out_after_a_command(voice):
    voice.host_says(type="wake", source="voice", rest="open notepad")
    voice.advance(settings_seconds(voice, "awake_seconds") + 1)
    assert not voice.service.awake
    assert [e["reason"] for e in voice.events("sleep")] == ["idle"]


def test_reminders_spoken_while_asleep_do_not_open_the_microphone(voice):
    voice.service.say("Reminder: stretch", True)
    assert voice.host.said() == ["Reminder: stretch"]
    voice.host_says(type="speech_done")
    assert voice.host.modes()[-1] == "wake"
    assert not voice.service.awake


def test_waking_interrupts_speech(voice):
    voice.host_says(type="speech_start")
    voice.service.wake("claps")
    assert ("stop",) in voice.host.calls
    assert voice.service.awake


def test_spoken_wake_interrupts_reply_and_can_include_a_command(voice):
    voice.service.wake("button")
    voice.service.say("Here is the information you requested.", True)
    assert voice.host.modes()[-1] == "barge"
    voice.host_says(type="speech_start")
    voice.host_says(type="wake", source="voice", rest="open notepad")
    assert ("stop",) in voice.host.calls
    assert [e["text"] for e in voice.events("heard")] == ["open notepad"]
    assert voice.service.awake


def test_manual_stop_restores_command_listening_when_awake(voice):
    voice.service.wake("button")
    voice.service.say("A longer response.", True)
    voice.service.stop_speaking()
    assert voice.host.modes()[-1] == "command"
    assert voice.service._listen_after_speech is True


def test_speech_host_accepts_barge_mode(tmp_path):
    sent = []
    host = SpeechHost(tmp_path / "x.ps1", lambda e: None, ["zimba"], 0.6)
    host._send = sent.append
    host.set_mode("barge")
    host.set_mode("invalid")
    assert sent == ["MODE barge"]


def test_privacy_switch_closes_the_microphone_and_ignores_wakes(voice):
    voice.service.set_listening(False)
    assert not voice.mic.running and voice.host.modes()[-1] == "off"
    voice.service.submit("wake", "claps", "")
    voice.host_says(type="wake", source="voice", rest="")
    assert not voice.service.awake
    voice.service.set_listening(True)
    assert voice.mic.running and voice.host.modes()[-1] == "wake"
    assert [e["on"] for e in voice.events("listening")] == [False, True]


def test_button_still_works_while_listening_is_off(voice):
    voice.service.set_listening(False)
    voice.service.wake("button")
    assert voice.service.awake


def test_without_a_speech_engine_claps_still_wake_the_page(settings):
    h = Harness(settings, host_fail="Offline speech needs Windows.")
    assert h.service.clap_ok and not h.service.speech_ok
    h.service.wake("claps")
    assert h.service.awake and h.host.said() == []
    assert any("needs Windows" in e["message"] for e in h.events("error"))
    h.service.say("hello", True)  # nothing to speak with: ignored, not a crash
    assert h.host.said() == []


def test_missing_microphone_is_reported_not_fatal(settings):
    h = Harness(settings, mic_fail="Could not open the microphone")
    assert not h.service.clap_ok
    assert any("microphone" in e["message"] for e in h.events("error"))


def test_speech_engine_crash_is_reported(voice):
    voice.host_says(type="host_exit", detail="boom")
    assert not voice.service.speech_ok
    assert "boom" in voice.service.status()["errors"][-1]


def test_status_reports_state(voice):
    status = voice.service.status()
    assert status["enabled"] and status["clap"] and status["speech"] and status["listening"]
    assert "zimba" in status["wake_words"]
    assert status["muted"] is False and status["clap_count"] == 3 and status["voice_gender"] == "male"


def test_mute_stops_spoken_replies_but_wake_still_listens(voice):
    voice.service.set_muted(True)
    assert [e["muted"] for e in voice.events("muted")] == [True]
    voice.service.say("hello", True)
    assert voice.host.said() == []

    voice.host_says(type="wake", source="voice", rest="")
    assert voice.service.awake
    assert voice.host.said() == []  # no "Welcome Sir" while muted
    assert voice.host.modes()[-1] == "command"
    assert voice.service._deadline is not None

    voice.service.set_muted(False)
    voice.service.say("hello again", True)
    assert voice.host.said() == ["hello again"]


def test_muting_interrupts_current_speech_and_returns_to_wake(voice):
    voice.service.wake("button")
    voice.service.say("Long reply", True)
    voice.host_says(type="speech_start")
    assert voice.host.said() == ["Welcome Sir", "Long reply"]
    voice.service.set_muted(True)
    assert ("stop",) in voice.host.calls
    assert voice.service.speaking is False
    assert voice.host.modes()[-1] == "command"
    voice.service.set_muted(False)
    voice.host_says(type="speech_start")
    voice.service.set_muted(True)  # muted while asleep restores wake mode
    assert voice.host.modes()[-1] == "command"


def test_hearing_words_stream_only_while_awake_and_not_speaking(voice):
    voice.host_says(type="hearing", text="open note")
    assert voice.events("hearing") == []

    voice.host_says(type="wake", source="voice", rest="")
    voice.host_says(type="speech_done")
    voice.host_says(type="hearing", text="open note")
    voice.host_says(type="hearing", text="open notepad")
    assert [e["text"] for e in voice.events("hearing")] == ["open note", "open notepad"]

    voice.host_says(type="speech_start")
    voice.host_says(type="hearing", text="ignored while speaking")
    assert [e["text"] for e in voice.events("hearing")] == ["open note", "open notepad"]


def test_worker_thread_processes_events(settings):
    threaded = Harness(settings, threaded=True)
    threaded.service.wake("button")
    deadline = time.time() + 3
    while time.time() < deadline and not threaded.service.awake:
        time.sleep(0.02)
    assert threaded.service.awake
    threaded.service.stop()
    assert threaded.host.closed


# ---- event hub ---------------------------------------------------------------------------------
def test_hub_returns_new_events_and_times_out_when_quiet():
    hub = EventHub()
    first = hub.publish("a")
    events, last = hub.wait(0, 0)
    assert [e["type"] for e in events] == ["a"] and last == first
    started = time.monotonic()
    assert hub.wait(last, 0.2)[0] == []
    assert time.monotonic() - started >= 0.15


def test_hub_wakes_a_waiting_poll():
    hub = EventHub()
    result = {}
    thread = threading.Thread(target=lambda: result.update(r=hub.wait(0, 5)))
    thread.start()
    time.sleep(0.1)
    hub.publish("wake")
    thread.join(2)
    assert [e["type"] for e in result["r"][0]] == ["wake"]


def test_hub_replay_includes_recent_events_only():
    hub = EventHub(replay_seconds=0.2)
    hub.publish("old")
    time.sleep(0.3)
    recent = hub.publish("new")
    assert hub.replay_from() == recent - 1
    time.sleep(0.3)
    assert hub.replay_from() == recent


# ---- the speech host wrapper -------------------------------------------------------------------
def test_speech_host_refuses_to_start_off_windows(tmp_path):
    host = SpeechHost(tmp_path / "x.ps1", lambda e: None, ["zimba"], 0.6)
    with pytest.raises(HostError):
        host.start()


def test_speech_host_parses_lines_and_reports_exit(tmp_path):
    seen = []

    class Proc:
        stdout = [b'\xef\xbb\xbf{"type":"ready"}\n', b"garbage\n", b'{"type":"heard","text":"hi"}\n', b"\n"]
        stderr = []

    host = SpeechHost(tmp_path / "x.ps1", seen.append, ["zimba"], 0.6)
    host._proc = Proc()
    host._read_stdout()
    assert [e["type"] for e in seen] == ["ready", "heard", "host_exit"]


def test_speech_host_encodes_text_safely(tmp_path):
    sent = []
    host = SpeechHost(tmp_path / "x.ps1", lambda e: None, ["zimba"], 0.6)
    host._send = sent.append
    host.say("héllo\nworld")
    host.say("   ")
    host.set_mode("bogus")
    host.set_mode("wake")
    assert len(sent) == 2 and sent[0].startswith("SAY ") and "\n" not in sent[0]
    assert sent[1] == "MODE wake"


# ---- settings ----------------------------------------------------------------------------------
def test_voice_defaults_are_off_outside_windows(env):
    cfg = load_settings(env)
    assert cfg.voice_mode == "off"
    assert load_settings({**env, "ZIMBA_VOICE": "on"}).voice_mode == "on"
    assert "zimba" in cfg.wake_words


@pytest.mark.parametrize("key,value", [
    ("ZIMBA_VOICE", "maybe"), ("ZIMBA_WAKE_WORDS", "zim;ba"), ("ZIMBA_CLAP_LEVEL", "5"),
    ("ZIMBA_CLAP_WAKE", "perhaps"), ("ZIMBA_AWAKE_SECONDS", "1"), ("ZIMBA_WAKE_CONFIDENCE", "high"),
])
def test_bad_voice_settings_are_rejected(env, key, value):
    with pytest.raises(ConfigError):
        load_settings({**env, key: value})


# ---- HTTP API ----------------------------------------------------------------------------------
@pytest.fixture
def voice_client(settings):
    h = Harness(settings)
    h.host_says(type="ready", recognizer="en-US")
    app = create_app(settings, voice=h.service)
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client, h


def test_voice_endpoints_need_the_token(voice_client):
    client, _ = voice_client
    for method, path in (("get", "/api/voice/status"), ("get", "/api/voice/events"), ("post", "/api/voice/wake"),
                         ("post", "/api/voice/say"), ("post", "/api/voice/listening")):
        assert getattr(client, method)(path).status_code == 401, path


def test_status_and_events_over_http(voice_client):
    client, h = voice_client
    assert client.get("/api/voice/status", headers=HEADERS).json()["speech"] is True
    assert client.post("/api/voice/wake", headers=HEADERS).status_code == 200
    body = client.get("/api/voice/events?after=0&wait=0", headers=HEADERS).json()
    assert [e["type"] for e in body["events"] if e["type"] == "wake"] == ["wake"]
    assert h.service.awake


def test_mute_endpoint_over_http(voice_client):
    client, h = voice_client
    r = client.post("/api/voice/muted", headers=HEADERS, json={"muted": True})
    assert r.status_code == 200 and r.json() == {"ok": True, "muted": True}
    assert h.service.muted is True
    assert client.get("/api/voice/status", headers=HEADERS).json()["muted"] is True
    events = client.get("/api/voice/events?after=0&wait=0", headers=HEADERS).json()["events"]
    assert any(e["type"] == "muted" and e["muted"] is True for e in events)
    client.post("/api/voice/muted", headers=HEADERS, json={"muted": False})
    assert h.service.muted is False


def test_say_stop_sleep_and_privacy_over_http(voice_client):
    client, h = voice_client
    assert client.post("/api/voice/say", headers=HEADERS, json={"text": "Hello there"}).status_code == 200
    assert h.host.said() == ["Hello there"]
    assert client.post("/api/voice/say", headers=HEADERS, json={"text": ""}).status_code == 422
    assert client.post("/api/voice/say", headers=HEADERS, json={"text": "x" * 601}).status_code == 422
    assert client.post("/api/voice/stop", headers=HEADERS).status_code == 200
    assert ("stop",) in h.host.calls
    assert client.post("/api/voice/listening", headers=HEADERS, json={"on": False}).json()["listening"] is False
    assert not h.service.listening
    assert client.post("/api/voice/sleep", headers=HEADERS).status_code == 200


def test_voice_disabled_gives_a_clear_answer(client):
    status = client.get("/api/voice/status", headers=HEADERS).json()
    assert status["enabled"] is False
    assert client.post("/api/voice/wake", headers=HEADERS).status_code == 409
    assert client.get("/api/voice/events?wait=0", headers=HEADERS).json()["events"] == []
