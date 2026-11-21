"""Central configuration. All secrets come from environment variables / backend/.env."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


class Settings:
    @property
    def anthropic_api_key(self) -> str:
        return _get("ANTHROPIC_API_KEY")

    @property
    def anthropic_workspace_id(self) -> str:
        return _get("ANTHROPIC_WORKSPACE_ID")

    @property
    def claude_model(self) -> str:
        return _get("CLAUDE_MODEL") or "claude-sonnet-5-5"

    @property
    def claude_effort(self) -> str:
        return (_get("CLAUDE_EFFORT") or "low").lower()

    @property
    def jira_base_url(self) -> str:
        return _get("JIRA_BASE_URL").rstrip("/")

    @property
    def jira_email(self) -> str:
        return _get("JIRA_EMAIL")

    @property
    def jira_api_token(self) -> str:
        return _get("JIRA_API_TOKEN")

    @property
    def allowed_origins(self) -> list[str]:
        raw = _get("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def data_dir(self) -> Path:
        d = Path(_get("DATA_DIR") or (BACKEND_DIR / "data"))
        d.mkdir(parents=True, exist_ok=True)
        return d


settings = Settings()
