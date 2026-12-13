"""Start ZIMBA: python run.py"""
import uvicorn

from app.config import load_settings


def main() -> None:
    settings = load_settings()
    print(f"ZIMBA is starting at http://{settings.host}:{settings.port}  (provider: {settings.ai_provider}, voice: {settings.voice_mode})")
    uvicorn.run("app.main:create_app", factory=True, host=settings.host, port=settings.port, log_level="info")


if __name__ == "__main__":
    main()
