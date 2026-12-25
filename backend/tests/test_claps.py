import array
import math
import random

from app.audio.claps import ClapDetector

RATE = 16000


def to_pcm(samples):
    return array.array("h", [max(-32768, min(32767, int(s * 32767))) for s in samples]).tobytes()


class Sound:
    """Builds a mono signal from timed events so tests read like a timeline."""

    def __init__(self, seconds, noise=0.004, seed=1):
        rng = random.Random(seed)
        self.n = int(seconds * RATE)
        self.samples = [rng.gauss(0, noise) for _ in range(self.n)]
        self.rng = rng

    def clap(self, at, amp=0.6):
        start = int(at * RATE)
        for i in range(int(0.12 * RATE)):
            if start + i < self.n:
                self.samples[start + i] += self.rng.gauss(0, 1) * amp * math.exp(-i / (0.012 * RATE))

    def tone(self, at, seconds, amp=0.1, freq=180.0, rise=0.15):
        start = int(at * RATE)
        for i in range(int(seconds * RATE)):
            if start + i < self.n:
                envelope = min(1.0, i / (rise * RATE))
                self.samples[start + i] += amp * envelope * math.sin(2 * math.pi * freq * i / RATE)

    def noise(self, at, seconds, amp=0.1):
        start = int(at * RATE)
        for i in range(int(seconds * RATE)):
            if start + i < self.n:
                self.samples[start + i] += self.rng.gauss(0, amp)

    def run(self, detector=None):
        detector = detector or ClapDetector(RATE)
        pcm = to_pcm(self.samples)
        fired = 0
        for offset in range(0, len(pcm), 640):  # 20 ms blocks, like the microphone callback
            if detector.feed(pcm[offset:offset + 640]):
                fired += 1
        return fired


def test_three_claps_fire_by_default():
    sound = Sound(5)
    sound.clap(1.0)
    sound.clap(1.4)
    sound.clap(1.8)
    assert sound.run() == 1


def test_two_claps_do_not_wake_by_default():
    sound = Sound(4)
    sound.clap(1.0)
    sound.clap(1.4)
    assert sound.run() == 0


def test_four_or_more_claps_in_a_run_are_ignored():
    sound = Sound(6)
    for at in (1.0, 1.4, 1.8, 2.2, 2.6):
        sound.clap(at)
    assert sound.run() == 0


def test_double_clap_fires_once():
    sound = Sound(4)
    sound.clap(1.0)
    sound.clap(1.4)
    assert sound.run(ClapDetector(RATE, clap_count=2)) == 1


def test_fast_and_slow_double_claps_both_work():
    for gap in (0.25, 0.7):
        sound = Sound(4)
        sound.clap(1.0)
        sound.clap(1.0 + gap)
        assert sound.run(ClapDetector(RATE, clap_count=2)) == 1, gap


def test_single_clap_does_nothing():
    sound = Sound(4)
    sound.clap(1.0)
    assert sound.run() == 0


def test_claps_too_far_apart_do_nothing():
    sound = Sound(6)
    sound.clap(1.0)
    sound.clap(3.0)
    assert sound.run() == 0


def test_applause_of_three_or_more_is_ignored():
    sound = Sound(8)
    for at in (1.0, 1.4, 1.8, 2.2, 2.6, 3.0):
        sound.clap(at)
    assert sound.run() == 0


def test_quiet_taps_below_the_level_are_ignored():
    sound = Sound(4)
    sound.clap(1.0, amp=0.02)
    sound.clap(1.4, amp=0.02)
    assert sound.run() == 0


def test_sensitivity_can_be_raised():
    sound = Sound(4)
    sound.clap(1.0, amp=0.15)
    sound.clap(1.4, amp=0.15)
    assert sound.run(ClapDetector(RATE, min_level=0.4, clap_count=2)) == 0
    assert sound.run(ClapDetector(RATE, min_level=0.03, clap_count=2)) == 1


def test_speech_like_sound_does_not_trigger():
    sound = Sound(6)
    for at in (0.5, 1.3, 2.1, 2.9, 3.7):
        sound.tone(at, 0.5, amp=0.3)  # voiced syllables: they swell and keep going
    assert sound.run() == 0


def test_steady_loud_noise_does_not_trigger():
    sound = Sound(6)
    sound.noise(0.5, 4.5, amp=0.2)
    assert sound.run() == 0


def test_can_fire_again_after_the_cooldown():
    sound = Sound(8)
    for at in (1.0, 1.4, 4.0, 4.4):
        sound.clap(at)
    assert sound.run(ClapDetector(RATE, clap_count=2)) == 2


def test_audio_in_odd_sized_chunks_gives_the_same_answer():
    sound = Sound(4)
    sound.clap(1.0)
    sound.clap(1.4)
    pcm = to_pcm(sound.samples)
    detector = ClapDetector(RATE, clap_count=2)
    fired = sum(1 for i in range(0, len(pcm), 250) if detector.feed(pcm[i:i + 250]))
    assert fired == 1
