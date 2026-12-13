import pytest

from app.config import ConfigError, load_settings
from app.memory.store import Store
from app.security.audit import redact


def test_defaults_are_safe(settings):
    assert settings.ai_provider == "offline"
    assert settings.host == "127.0.0.1"
    assert settings.allowed_hosts == ("127.0.0.1", "localhost")
    assert settings.database_path.name == "zimba.db"


@pytest.mark.parametrize(
    "patch",
    [
        {"AI_PROVIDER": "bogus"},
        {"AI_PROVIDER": "openai"},
        {"AI_PROVIDER": "anthropic", "AI_API_KEY": ""},
        {"ZIMBA_API_TOKEN": "short"},
        {"ZIMBA_ALLOWED_HOSTS": "*"},
        {"ZIMBA_PORT": "abc"},
        {"ZIMBA_PORT": "70000"},
        {"DATABASE_URL": "postgresql://x/y"},
        {"ZIMBA_MAX_PERMISSION_LEVEL": "9"},
    ],
)
def test_invalid_config_fails_fast(env, patch):
    with pytest.raises(ConfigError):
        load_settings({**env, **patch})


def test_database_url_relative_goes_in_data_dir(env):
    s = load_settings({**env, "DATABASE_URL": "sqlite:///./x.db"})
    assert s.database_path.parent == s.data_dir and s.database_path.name == "x.db"


def test_token_is_generated_and_reused(env, tmp_path):
    env = {k: v for k, v in env.items() if k != "ZIMBA_API_TOKEN"}
    first = load_settings(env).api_token
    assert len(first) >= 32 and load_settings(env).api_token == first


def test_provider_key_required_but_ollama_ok(env):
    assert load_settings({**env, "AI_PROVIDER": "ollama"}).ai_model == "llama3.1"


def test_store_messages_memories_and_reminders(tmp_path):
    s = Store(tmp_path / "t.db")
    c = s.create_conversation()
    for i in range(5):
        s.add_message(c, "user", f"m{i}")
    assert [m["content"] for m in s.get_messages(c, 3)] == ["m2", "m3", "m4"]
    assert s.conversation_exists(c) and not s.conversation_exists(999)
    mid = s.add_memory("likes tea")
    assert s.list_memories()[0]["text"] == "likes tea"
    assert s.delete_memory(mid) and not s.delete_memory(mid)
    s.add_reminder("past", 10.0)
    s.add_reminder("future", 1e12)
    due = s.due_reminders(now=100.0)
    assert [r["message"] for r in due] == ["past"]
    assert s.due_reminders(now=100.0) == []  # delivered exactly once


def test_redaction():
    out = redact({"api_key": "abc", "note": "token sk-abcdefghijklmnopqrstuv here", "n": {"password": "x"}, "long": "a" * 900})
    assert out["api_key"] == "***" and out["n"]["password"] == "***"
    assert "sk-abc" not in out["note"]
    assert len(out["long"]) < 600
