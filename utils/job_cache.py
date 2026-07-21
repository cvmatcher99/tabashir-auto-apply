"""
job_cache.py
Smart Caching Layer — Tabashir Auto-Apply
Owner: Amal (feature/job-cache)

Purpose:
    Prevent the bot from applying to the same job twice.
    Stores every applied job URL (plus a timestamp and status) in a
    JSON file. Before applying to a job, the main loop asks the cache
    "have we already applied here?" — if yes, it skips the job.

Why JSON and not SQLite:
    The cache only needs to answer one question fast: "is this URL in
    the set?" A flat JSON file is simplest to review, diff in PRs, and
    debug by eye. If the job list ever grows into the tens of
    thousands, swapping the storage backend for SQLite is a drop-in
    change — the rest of the codebase only talks to this class.

Thread-safety note:
    Eissa/Rashid's parallel-apply engine may call mark_applied() from
    multiple threads at once. A threading.Lock protects every read
    and write so two threads can never corrupt the cache file or
    race on the same check.
"""

import json
import os
import threading
from datetime import datetime, timezone


class JobCache:
    def __init__(self, cache_path="logs/applied_jobs_cache.json"):
        self.cache_path = cache_path
        self._lock = threading.Lock()
        self._data = self._load()

    # ---------- internal helpers ----------

    def _load(self):
        """Load the cache file if it exists, otherwise start empty."""
        if not os.path.exists(self.cache_path):
            return {}

        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return {}
                return json.loads(content)
        except json.JSONDecodeError:
            # Corrupted cache file — don't crash the whole run.
            # Back it up so nothing is silently lost, then start fresh.
            backup_path = self.cache_path + ".corrupted"
            os.replace(self.cache_path, backup_path)
            print(f"[job_cache] Cache file was corrupted. "
                  f"Backed up to {backup_path} and starting a new cache.")
            return {}

    def _save(self):
        """Write the current cache to disk."""
        os.makedirs(os.path.dirname(self.cache_path) or ".", exist_ok=True)
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)

    # ---------- public API ----------

    def is_applied(self, job_url: str) -> bool:
        """Return True if we've already applied to this job URL."""
        with self._lock:
            return job_url in self._data

    def mark_applied(self, job_url: str, status: str = "success"):
        """
        Record that we applied to a job.
        status: 'success' or 'failed' — failed applications are still
        cached so we don't hammer a job that's broken on their end,
        but they're flagged separately from real successes.
        """
        with self._lock:
            self._data[job_url] = {
                "status": status,
                "applied_at": datetime.now(timezone.utc).isoformat(),
            }
            self._save()

    def stats(self) -> dict:
        """Quick summary — useful for Hind's performance logger."""
        with self._lock:
            total = len(self._data)
            success = sum(1 for v in self._data.values() if v["status"] == "success")
            failed = total - success
            return {"cached_total": total, "cached_success": success, "cached_failed": failed}

    def clear(self):
        """Wipe the cache. Mainly for testing — not used in normal runs."""
        with self._lock:
            self._data = {}
            self._save()
