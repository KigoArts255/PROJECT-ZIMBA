"""Microphone check for clap wake. Run: scripts\\calibrate.ps1  (or python calibrate.py in this folder)

Clap the configured number of times (three by default) a few times, speak normally, and stay quiet.
It shows how loud each sound is and tells you when ZIMBA would have woken, then suggests a
ZIMBA_CLAP_LEVEL for backend\\.env if one is needed.
"""
import sys
import time

from app.audio.claps import ClapDetector
from app.audio.mic import MicError, Microphone, SAMPLE_RATE
from app.config import load_settings

SECONDS = 25


def main() -> int:
    settings = load_settings()
    detector = ClapDetector(SAMPLE_RATE, min_level=settings.clap_min_level, clap_count=settings.clap_count)
    stats = {"peak": 0.0, "signals": 0, "since_print": 0.0}
    claps = settings.clap_count

    def on_audio(pcm: bytes) -> None:
        if detector.feed(pcm):
            stats["signals"] += 1
            print(f"\r{' ' * 70}\r>>> {claps} CLAPS heard: ZIMBA would wake now")
        level = detector.last_level
        stats["peak"] = max(stats["peak"], level)
        stats["since_print"] = max(stats["since_print"], level)

    mic = Microphone(on_audio)
    try:
        mic.start()
    except MicError as exc:
        print(f"Cannot open the microphone: {exc}")
        print("Check Settings > Privacy & security > Microphone: allow desktop apps to use it.")
        return 1
    print(f"Listening for {SECONDS} seconds. Clap {claps} times a few times, then talk normally.")
    print(f"Claps needed to wake: {claps}   Current clap level setting: {settings.clap_min_level}  (a clap must be at least this loud)\n")
    end = time.time() + SECONDS
    try:
        while time.time() < end:
            time.sleep(0.1)
            level = stats["since_print"]
            stats["since_print"] = 0.0
            bar = "#" * min(40, int(level * 80))
            mark = "  <- loud enough" if level >= settings.clap_min_level else ""
            print(f"\r{level:5.3f} {bar:<40}{mark:<18}", end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        mic.stop()

    print("\n\n--- Result ---")
    print(f"Quiet-room noise level : {detector.noise_floor:.3f}")
    print(f"Loudest sound          : {stats['peak']:.3f}")
    print(f"Single claps recognized: {detector.claps_heard}")
    print(f"Wake signals ({claps} claps) recognized: {stats['signals']}")
    if stats["peak"] < settings.clap_min_level:
        suggestion = max(0.01, round(stats["peak"] * 0.6, 3))
        print(f"\nYour claps were quieter than the level setting. Add this to backend\\.env:\nZIMBA_CLAP_LEVEL={suggestion}")
    elif stats["signals"] == 0 and detector.claps_heard > 0:
        print(f"\nClaps were heard but no run of {claps}. Clap sharply, about half a second apart, with a pause before and after.")
    elif detector.claps_heard == 0:
        print("\nNo claps were recognized. Clap closer to the microphone, or lower ZIMBA_CLAP_LEVEL in backend\\.env.")
    elif stats["signals"] > 0:
        print("\nWorking. If it wakes by accident from other noises, raise ZIMBA_CLAP_LEVEL a little (for example 0.08).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
