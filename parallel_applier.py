"""
parallel_applier.py
====================
Parallel job application dispatcher built on top of job_applier.py.

Each worker thread gets its own Playwright browser context (and its own page),
so threads never share browser state. Results are collected into a thread-safe
queue and drained by the main thread after all workers finish.

Usage (drop-in replacement for the sequential run):

    from parallel_applier import ParallelJobApplier

    applier = ParallelJobApplier(profile, max_workers=3, headless=True)
    results = applier.run(job_urls)

Configuration
-------------
MAX_WORKERS   – number of parallel browser workers (default: 3).
                Keep this low: each worker launches a full browser context.
                Recommended range: 2–5.
"""

import queue
import threading
from datetime import datetime

from playwright.sync_api import sync_playwright

# Re-use everything from the original module.
from job_applier import (
    SUBMIT_FORMS,
    SCREENSHOTS_DIR,
    JobApplier,
    ensure_dirs,
    log_result,
)

# ─────────────────────────────────────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────────────────────────────────────

MAX_WORKERS = 3   # Number of parallel browser workers.


# ─────────────────────────────────────────────────────────────────────────────
# Thread-safe result collector
# ─────────────────────────────────────────────────────────────────────────────

class ResultCollector:
    """
    Wraps a queue.Queue so worker threads can push results without
    touching shared lists directly. The main thread drains it after
    all workers are done.
    """

    def __init__(self):
        self._q = queue.Queue()

    def push(self, result):
        """Called from a worker thread."""
        self._q.put(result)

    def drain(self):
        """Called from the main thread after all workers finish. Returns list."""
        results = []
        while not self._q.empty():
            results.append(self._q.get_nowait())
        return results


# ─────────────────────────────────────────────────────────────────────────────
# Worker
# ─────────────────────────────────────────────────────────────────────────────

def _worker(
    job_urls,
    user_profile,
    headless,
    playwright_instance,
    collector,
    print_lock,
):
    """
    Runs inside a daemon thread. Each worker:
      1. Launches its own browser + context + page.
      2. Processes every URL assigned to it sequentially.
      3. Pushes each result into the shared ResultCollector.
      4. Closes the browser when done.

    Playwright's sync API is thread-safe as long as each thread has its
    own browser / context / page — which this function guarantees.
    """
    browser = playwright_instance.chromium.launch(headless=headless)
    context = browser.new_context()
    page = context.new_page()

    # Re-use the per-job logic from the original JobApplier.
    applier = JobApplier(user_profile, headless=headless)

    for url in job_urls:
        with print_lock:
            print(f"  [Thread-{threading.current_thread().name}] → {url}")

        result = applier.apply_to_job(page, url)

        with print_lock:
            print(f"  [Thread-{threading.current_thread().name}]   {result['status']}")
            if result["details"].get("reason"):
                print(f"  [Thread-{threading.current_thread().name}]   {result['details']['reason']}")

        # Mark applied and log — both methods are file-based and safe to call
        # from multiple threads because each call opens, writes, and closes the
        # file independently. For higher concurrency, replace with a DB layer.
        if result["status"] in ("SUCCESS", "UNCERTAIN"):
            applier._mark_applied(url, result["status"])

        log_result(result)
        collector.push(result)

    browser.close()


# ─────────────────────────────────────────────────────────────────────────────
# Parallel applier
# ─────────────────────────────────────────────────────────────────────────────

class ParallelJobApplier:
    """
    Drop-in replacement for JobApplier.run() that dispatches jobs across
    a thread pool. Each thread owns its own browser context.

    Parameters
    ----------
    user_profile : dict
        Profile loaded from user_profile.json.
    max_workers : int
        Number of parallel browser workers (default: MAX_WORKERS = 3).
    headless : bool
        Whether to run browsers headlessly (default: False).
    """

    def __init__(self, user_profile, max_workers=MAX_WORKERS, headless=False):
        self.profile = user_profile
        self.max_workers = max_workers
        self.headless = headless

    def _partition(self, urls):
        """
        Divide urls into max_workers roughly equal chunks.
        Round-robin assignment so each worker gets a balanced load.

        Example: 7 urls, 3 workers → [[0,3,6], [1,4], [2,5]]
        """
        chunks = [[] for _ in range(self.max_workers)]
        for i, url in enumerate(urls):
            chunks[i % self.max_workers].append(url)
        # Drop empty chunks (when len(urls) < max_workers).
        return [c for c in chunks if c]

    def run(self, job_urls):
        """
        Dispatch all job_urls across a thread pool.

        Returns
        -------
        list[dict]
            One result dict per URL, in arrival order (not input order).
        """
        ensure_dirs()

        if not job_urls:
            return []

        chunks = self._partition(job_urls)
        actual_workers = len(chunks)   # may be less than max_workers

        collector = ResultCollector()
        print_lock = threading.Lock()  # prevents interleaved console output

        print(f"\n=== Parallel mode: {actual_workers} worker(s), {len(job_urls)} job(s) ===\n")

        threads = []

        with sync_playwright() as p:
            for i, chunk in enumerate(chunks):
                t = threading.Thread(
                    target=_worker,
                    args=(chunk, self.profile, self.headless, p, collector, print_lock),
                    name=str(i + 1),
                    daemon=True,
                )
                threads.append(t)
                t.start()

            # Block until every worker finishes.
            for t in threads:
                t.join()

        # Drain the queue on the main thread — no race condition possible here
        # because all worker threads have already exited.
        results = collector.drain()
        return results


# ─────────────────────────────────────────────────────────────────────────────
# Entry point (standalone usage)
# ─────────────────────────────────────────────────────────────────────────────

def main():
    from job_applier import load_profile, load_job_urls

    print("=== Job Application Automation System (Parallel) ===")
    profile = load_profile()
    job_urls = load_job_urls()

    if not job_urls:
        print("No job URLs found in jobs.txt.")
        return

    print(f"Profile: {profile.get('first_name','')} {profile.get('last_name','')}")
    print(f"Jobs   : {len(job_urls)}")
    print(f"Workers: {MAX_WORKERS}")
    print(f"Submit : {SUBMIT_FORMS}")

    applier = ParallelJobApplier(profile, max_workers=MAX_WORKERS, headless=False)
    results = applier.run(job_urls)

    print("\n=== Summary ===")
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    for status, n in counts.items():
        print(f"  {status}: {n}")


if __name__ == "__main__":
    main()
