from pathlib import Path

import pytest

from autoapply.performance import (
    PerformanceTracker,
    ProfileValidationError,
    validate_profile,
)


def valid_profile() -> dict[str, str]:
    return {
        "first_name": "Test",
        "last_name": "User",
        "email": "test@example.com",
        "phone": "0500000000",
        "resume_path": "/tmp/test-resume.pdf",
    }


def test_valid_profile_passes() -> None:
    validate_profile(valid_profile())


def test_missing_name_is_rejected() -> None:
    profile = valid_profile()
    profile["first_name"] = ""
    profile["last_name"] = ""

    with pytest.raises(ProfileValidationError, match="name"):
        validate_profile(profile)


def test_missing_email_is_rejected() -> None:
    profile = valid_profile()
    profile["email"] = ""

    with pytest.raises(ProfileValidationError, match="email"):
        validate_profile(profile)


def test_missing_resume_path_is_rejected() -> None:
    profile = valid_profile()
    profile.pop("resume_path")

    with pytest.raises(ProfileValidationError, match="resume_path"):
        validate_profile(profile)


def test_summary_file_is_created(tmp_path: Path) -> None:
    tracker = PerformanceTracker()
    tracker.record_success()
    tracker.record_failure()
    tracker.record_skipped()

    summary_path = tracker.save_summary(tmp_path)

    assert summary_path.exists()

    content = summary_path.read_text(encoding="utf-8")
    assert "Total jobs attempted: 2" in content
    assert "Successful: 1" in content
    assert "Failed: 1" in content
    assert "Skipped: 1" in content
    assert "Time taken:" in content
