# Tabashir Auto-Apply System — Work Placement Setup Notes

During my work placement at Tabashir, I worked on setting up and testing the Tabashir Auto-Apply System MVP on macOS. The project is a Python-based automated job application system that uses browser automation through Playwright.

## Work Completed

- Installed and configured the correct Python version required by the project.
- Created and activated a Python virtual environment.
- Installed the project dependencies using editable installation.
- Installed Playwright Chromium for browser automation testing.
- Created a safe local environment configuration file from `.env.example`.
- Prepared a local `user_profile.json` file for testing.
- Set the submit threshold to 101 for safe testing without automatic job submission.
- Ran the command-line workflow using `scripts/apply_one.py`.
- Verified the project using dry-run mode.
- Identified that the README instructions did not fully match the current repository structure.
- Confirmed that `tabashir_auto_apply.py` is mainly for database/client integration, while `scripts/apply_one.py` is suitable for single-job local testing.

## Testing Evidence

The project was tested locally using:

```bash
python scripts/apply_one.py "https://example.com" --profile user_profile.json --submit-threshold 101 --dry-run

```

This confirmed that the system could load the profile, generate the application task, and create the required artifacts folder without submitting real applications.

## Safety Notes

- Real API keys were not committed to GitHub.
- The `.env` file was not committed.
- Personal profile files, resumes, and cover letters were not committed.
- Testing was performed safely using dry-run mode and submit threshold 101.
- Real browser application testing requires a valid LLM API key.
