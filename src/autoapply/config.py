"""Central configuration loaded from environment (.env aware)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Environment-driven settings.

    Precedence: process env > .env file > defaults.
    Anything not set here belongs in a subsystem's own config.
    """

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM ---
    llm_provider: Literal["anthropic", "openai", "deepseek"] = "anthropic"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-5"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o"
    deepseek_api_key: str | None = None
    deepseek_model: str = "deepseek-chat"

    # --- Paths ---
    user_profile_path: Path = Field(default=PROJECT_ROOT / "user_profile.json")
    artifacts_dir: Path = Field(default=PROJECT_ROOT / "artifacts")

    def model_post_init(self, __context: object) -> None:
        """Resolve relative paths against PROJECT_ROOT so they work regardless
        of the current working directory when the script is invoked."""
        if not self.user_profile_path.is_absolute():
            object.__setattr__(
                self, "user_profile_path", PROJECT_ROOT / self.user_profile_path
            )
        if not self.artifacts_dir.is_absolute():
            object.__setattr__(
                self, "artifacts_dir", PROJECT_ROOT / self.artifacts_dir
            )

    # --- Agent ---
    agent_max_steps: int = 60
    headless: bool = False
    
    # --- Retry Handler ---
    retry_attempts: int = 3
    retry_delay_seconds: int = 5

    # --- Submit policy ---
    submit_threshold: int = 75
    trust_build_threshold: int = 90
    trust_build_count: int = 20

    # --- Tabashir database ---
    db_host: str = ""
    db_port: int = 5432
    db_name: str = "tabashir"
    db_user: str = "postgres"
    db_password: str = ""

    # --- CV storage (SSH/SFTP) ---
    ssh_host: str = ""
    ssh_user: str = ""
    ssh_password: str = ""
    cv_remote_dir: str = "/var/www/AI_Job_Matching_and_Apply/CVs"

    def db_config(self) -> dict[str, object]:
        """psycopg2 connection kwargs. Raises if the .env is not filled in so a
        missing credential fails immediately instead of at the first query."""
        missing = [
            name
            for name, value in (
                ("DB_HOST", self.db_host),
                ("DB_PASSWORD", self.db_password),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(
                f"{' and '.join(missing)} not set.\n"
                "Copy .env.example to .env and fill in the database credentials."
            )
        return {
            "host": self.db_host,
            "port": self.db_port,
            "database": self.db_name,
            "user": self.db_user,
            "password": self.db_password,
        }


def get_settings() -> Settings:
    """Returns a fresh Settings read. Kept as a function (not module-level
    singleton) so tests can override env and re-import without surprises."""
    return Settings()
