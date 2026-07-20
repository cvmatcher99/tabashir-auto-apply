from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from time import perf_counter
from typing import Any


REQUIRED_SIMPLE_FIELDS = (
    "email",
    "phone",
    "resume_path",
)


class ProfileValidationError(ValueError):
    """Raised when required profile data is missing or empty."""


def validate_profile(profile: dict[str, Any]) -> None:
    """Check the required name, email, phone, and CV path fields."""
    if not isinstance(profile, dict):
        raise ProfileValidationError("Profile validation failed. Profile must be a dictionary.")

    missing_fields: list[str] = []

    first_name = str(profile.get("first_name", "")).strip()
    last_name = str(profile.get("last_name", "")).strip()
    if not first_name and not last_name:
        missing_fields.append("name")

    for field_name in REQUIRED_SIMPLE_FIELDS:
        if not str(profile.get(field_name, "")).strip():
            missing_fields.append(field_name)

    if missing_fields:
        field_list = ", ".join(missing_fields)
        raise ProfileValidationError(
            f"Profile validation failed. Missing or empty fields: {field_list}"
        )


@dataclass
class PerformanceTracker:
    """Track application results and write a summary after a run."""

    started_at: float = field(default_factory=perf_counter)
    attempted: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0

    def record_success(self) -> None:
        self.attempted += 1
        self.successful += 1

    def record_failure(self) -> None:
        self.attempted += 1
        self.failed += 1

    def record_skipped(self) -> None:
        self.skipped += 1

    def create_summary(self) -> str:
        elapsed_seconds = perf_counter() - self.started_at
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return (
            "TABASHIR AUTO-APPLY PERFORMANCE SUMMARY\n"
            "=======================================\n"
            f"Generated at: {generated_at}\n"
            f"Total jobs attempted: {self.attempted}\n"
            f"Successful: {self.successful}\n"
            f"Failed: {self.failed}\n"
            f"Skipped: {self.skipped}\n"
            f"Time taken: {elapsed_seconds:.2f} seconds\n"
        )

    def save_summary(self, logs_directory: str | Path = "logs") -> Path:
        logs_path = Path(logs_directory)
        logs_path.mkdir(parents=True, exist_ok=True)

        date_text = datetime.now().strftime("%Y-%m-%d")
        summary_path = logs_path / f"summary_{date_text}.txt"
        summary_text = self.create_summary()

        print("\n" + summary_text)
        summary_path.write_text(summary_text, encoding="utf-8")
        return summary_path
