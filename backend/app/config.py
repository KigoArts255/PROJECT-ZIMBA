"""Configuration loading and validation. Fails fast with clear messages."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

VALID_PROVIDERS = ("offline", "openai", "anthropic", "ollama")
DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-5-5",
    "ollama": "llama3.1",
}
DEFAULT_URLS = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com",
    "ollama": "http://127.0.0.1:11434",
}


class ConfigError(ValueError):
    """Raised when configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    env: str
    log_level: str
    host: str
    port: int
    ai_provider: str
    ai_api_key: str
    ai_model: str
    ai_base_url: str
    data_dir: Path
    logs_dir: Path
    database_path: Path
    safe_dirs: tuple
    api_token: str
    allowed_hosts: tuple
    max_agent_steps: int
    max_agent_seconds: float
    rate_limit_per_minute: int
    max_permission_level: int
    confirmation_ttl_seconds: int
    voice_mode: str = "off"            # off | on  (resolved from ZIMBA_VOICE: auto = on for Windows only)
    wake_words: tuple = ("zimba", "zimbah", "zeemba", "simba", "zumba")
    clap_enabled: bool = True
    clap_min_level: float = 0.05       # smallest loudness (0-1) that can count as a clap
    awake_seconds: int = 30            # stays awake this long after the last thing you said
    command_seconds: int = 8           # how long to wait for you to speak after waking
    wake_confidence: float = 0.6       # 0-1, how sure the recognizer must be that it heard the wake word
    clap_count: int = 3                # number of claps in a row that wakes ZIMBA
    wake_greeting: str = "Welcome Sir"  # spoken when ZIMBA wakes without a same-breath command
    voice_gender: str = "male"          # male | female | any (offline SAPI voice preference)
    confirm_level: int = 2              # 2 = ask before level 2 and 3 actions; 3 = only level 3
    scan_apps: bool = True              # scan Windows Start Menu, Desktop and installed-app registry
    battery_watch: bool = True          # remind the user to plug in when the battery is low
    battery_threshold: int = 10         # battery percentage that triggers the charger reminder
    battery_poll_seconds: int = 30      # how often the battery is checked
    shell_timeout_seconds: int = 30     # default / maximum time an approved shell command may run


def _get_int(env: Mapping[str, str], key: str, default: int, low: int, high: int) -> int:
    raw = (env.get(key) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} must be an integer, got {raw!r}") from exc
    if not low <= value <= high:
        raise ConfigError(f"{key} must be between {low} and {high}, got {value}")
    return value


def _get_float(env: Mapping[str, str], key: str, default: float, low: float, high: float) -> float:
    raw = (env.get(key) or "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} must be a number, got {raw!r}") from exc
    if not low <= value <= high:
        raise ConfigError(f"{key} must be between {low} and {high}, got {value}")
    return value


def _get_bool(env: Mapping[str, str], key: str, default: bool) -> bool:
    raw = (env.get(key) or "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    raise ConfigError(f"{key} must be on or off, got {raw!r}")


def _load_token(env: Mapping[str, str], data_dir: Path) -> str:
    token = (env.get("ZIMBA_API_TOKEN") or "").strip()
    if token:
        if len(token) < 16:
            raise ConfigError("ZIMBA_API_TOKEN must be at least 16 characters long")
        return token
    path = data_dir / ".api_token"
    if path.exists():
        existing = path.read_text(encoding="utf-8").strip()
        if len(existing) >= 16:
            return existing
    data_dir.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    path.write_text(token, encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return token


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    if env is None:
        load_dotenv(BACKEND_DIR / ".env")
        env = os.environ

    provider = (env.get("AI_PROVIDER") or "offline").strip().lower()
    if provider not in VALID_PROVIDERS:
        raise ConfigError(f"AI_PROVIDER must be one of {', '.join(VALID_PROVIDERS)}")
    api_key = (env.get("AI_API_KEY") or "").strip()
    if provider in ("openai", "anthropic") and not api_key:
        raise ConfigError(f"AI_API_KEY is required when AI_PROVIDER={provider}")
    model = (env.get("AI_MODEL") or "").strip() or DEFAULT_MODELS.get(provider, "")
    base_url = ((env.get("AI_BASE_URL") or "").strip() or DEFAULT_URLS.get(provider, "")).rstrip("/")

    data_dir = Path(env.get("ZIMBA_DATA_DIR") or (PROJECT_DIR / "data")).expanduser().resolve()
    logs_dir = Path(env.get("ZIMBA_LOGS_DIR") or (PROJECT_DIR / "logs")).expanduser().resolve()

    db_url = (env.get("DATABASE_URL") or "").strip()
    if db_url:
        if not db_url.startswith("sqlite:///"):
            raise ConfigError("Only sqlite:/// DATABASE_URL values are supported in this version")
        raw = db_url[len("sqlite:///"):]
        if not raw:
            raise ConfigError("DATABASE_URL has no file path")
        db_path = Path(raw).expanduser()
        if not db_path.is_absolute():
            db_path = data_dir / db_path
    else:
        db_path = data_dir / "zimba.db"

    raw_dirs = (env.get("ZIMBA_SAFE_DIRS") or "").strip()
    parts = [p for p in raw_dirs.split(os.pathsep) if p.strip()] if raw_dirs else []
    if not parts:
        parts = [str(Path.home() / "Documents" / "ZIMBA")]
    safe_dirs = tuple(Path(p.strip()).expanduser().resolve() for p in parts)

    extra_hosts = [h.strip().lower() for h in (env.get("ZIMBA_ALLOWED_HOSTS") or "").split(",") if h.strip()]
    if "*" in extra_hosts:
        raise ConfigError("ZIMBA_ALLOWED_HOSTS must not contain '*'")
    allowed_hosts = tuple(dict.fromkeys(["127.0.0.1", "localhost", *extra_hosts]))

    voice_raw = (env.get("ZIMBA_VOICE") or "auto").strip().lower()
    if voice_raw not in ("auto", "on", "off"):
        raise ConfigError("ZIMBA_VOICE must be auto, on or off")
    voice_mode = ("on" if os.name == "nt" else "off") if voice_raw == "auto" else voice_raw
    wake_words = tuple(
        w.strip().lower() for w in (env.get("ZIMBA_WAKE_WORDS") or "zimba,zimbah,zeemba,simba,zumba").split(",") if w.strip()
    )
    if not wake_words or any(not w.replace(" ", "").isalpha() for w in wake_words):
        raise ConfigError("ZIMBA_WAKE_WORDS must be a comma-separated list of plain words")
    greeting = (env.get("ZIMBA_WAKE_GREETING") or "Welcome Sir").strip()
    if not greeting or len(greeting) > 80 or any(ch in greeting for ch in "\r\n"):
        raise ConfigError("ZIMBA_WAKE_GREETING must be 1 to 80 characters on one line")
    gender = (env.get("ZIMBA_VOICE_GENDER") or "male").strip().lower()
    if gender not in ("male", "female", "any"):
        raise ConfigError("ZIMBA_VOICE_GENDER must be male, female or any")

    return Settings(
        env=(env.get("ZIMBA_ENV") or "development").strip(),
        log_level=(env.get("LOG_LEVEL") or "INFO").strip().upper(),
        host=(env.get("ZIMBA_HOST") or "127.0.0.1").strip(),
        port=_get_int(env, "ZIMBA_PORT", 8000, 1, 65535),
        ai_provider=provider,
        ai_api_key=api_key,
        ai_model=model,
        ai_base_url=base_url,
        data_dir=data_dir,
        logs_dir=logs_dir,
        database_path=db_path,
        safe_dirs=safe_dirs,
        api_token=_load_token(env, data_dir),
        allowed_hosts=allowed_hosts,
        max_agent_steps=_get_int(env, "ZIMBA_MAX_STEPS", 4, 1, 10),
        max_agent_seconds=float(_get_int(env, "ZIMBA_MAX_SECONDS", 30, 5, 300)),
        rate_limit_per_minute=_get_int(env, "ZIMBA_RATE_LIMIT", 60, 1, 10000),
        max_permission_level=_get_int(env, "ZIMBA_MAX_PERMISSION_LEVEL", 3, 0, 3),
        confirmation_ttl_seconds=_get_int(env, "ZIMBA_CONFIRM_TTL", 120, 10, 900),
        voice_mode=voice_mode,
        wake_words=wake_words,
        clap_enabled=_get_bool(env, "ZIMBA_CLAP_WAKE", True),
        clap_min_level=_get_float(env, "ZIMBA_CLAP_LEVEL", 0.05, 0.005, 0.9),
        awake_seconds=_get_int(env, "ZIMBA_AWAKE_SECONDS", 30, 5, 600),
        command_seconds=_get_int(env, "ZIMBA_COMMAND_SECONDS", 8, 3, 30),
        wake_confidence=_get_float(env, "ZIMBA_WAKE_CONFIDENCE", 0.6, 0.0, 1.0),
        clap_count=_get_int(env, "ZIMBA_CLAP_COUNT", 3, 1, 5),
        wake_greeting=greeting,
        voice_gender=gender,
        confirm_level=_get_int(env, "ZIMBA_CONFIRM_FROM_LEVEL", 2, 2, 3),
        scan_apps=_get_bool(env, "ZIMBA_SCAN_APPS", True),
        battery_watch=_get_bool(env, "ZIMBA_BATTERY_WATCH", True),
        battery_threshold=_get_int(env, "ZIMBA_BATTERY_THRESHOLD", 10, 1, 50),
        battery_poll_seconds=_get_int(env, "ZIMBA_BATTERY_POLL_SECONDS", 30, 5, 3600),
        shell_timeout_seconds=_get_int(env, "ZIMBA_SHELL_TIMEOUT", 30, 1, 120),
    )
