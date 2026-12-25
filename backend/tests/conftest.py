import json
import sys

import pytest
from fastapi.testclient import TestClient

from app.config import load_settings
from app.main import create_app

TOKEN = "t" * 24
HEADERS = {"X-Zimba-Token": TOKEN}


@pytest.fixture
def env(tmp_path):
    return {
        "ZIMBA_DATA_DIR": str(tmp_path / "data"),
        "ZIMBA_LOGS_DIR": str(tmp_path / "logs"),
        "ZIMBA_SAFE_DIRS": str(tmp_path / "safe"),
        "ZIMBA_API_TOKEN": TOKEN,
        "ZIMBA_RATE_LIMIT": "1000",
        "ZIMBA_VOICE": "off",
        "ZIMBA_SCAN_APPS": "off",
        "ZIMBA_BATTERY_WATCH": "off",
    }


@pytest.fixture
def settings(env):
    return load_settings(env)


@pytest.fixture
def launched():
    return []


@pytest.fixture
def app(settings, launched):
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "apps.json").write_text(
        json.dumps({"applications": {"notepad": sys.executable, "ghost": "/definitely/not/here"}}), encoding="utf-8"
    )
    return create_app(settings, app_launcher=launched.append)


@pytest.fixture
def client(app):
    with TestClient(app, base_url="http://127.0.0.1:8000") as c:
        yield c


@pytest.fixture
def manager(app):
    return app.state.manager


@pytest.fixture
def safe(settings):
    settings.safe_dirs[0].mkdir(parents=True, exist_ok=True)
    return settings.safe_dirs[0]
