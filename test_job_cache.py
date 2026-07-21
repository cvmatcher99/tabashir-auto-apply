"""
test_job_cache.py
Proves the success metric for the caching module:
"Running the bot twice on the same job list applies zero duplicates
the second time."

Run with:
    python test_job_cache.py
"""

from utils.job_cache import JobCache

TEST_CACHE_PATH = "logs/test_cache.json"

# Pretend job list — same list used on both "runs"
job_list = [
    "https://example.com/jobs/1001",
    "https://example.com/jobs/1002",
    "https://example.com/jobs/1003",
]


def simulate_run(cache: JobCache, run_label: str):
    applied_this_run = 0
    skipped_this_run = 0

    print(f"\n--- {run_label} ---")
    for url in job_list:
        if cache.is_applied(url):
            print(f"SKIP (already applied): {url}")
            skipped_this_run += 1
            continue

        # This is where the real bot would call apply_one.py
        print(f"APPLYING: {url}")
        cache.mark_applied(url, status="success")
        applied_this_run += 1

    print(f"Result: {applied_this_run} applied, {skipped_this_run} skipped")
    return applied_this_run, skipped_this_run


if __name__ == "__main__":
    cache = JobCache(cache_path=TEST_CACHE_PATH)
    cache.clear()  # start clean so the test is repeatable

    applied_1, skipped_1 = simulate_run(cache, "Run 1 (first time)")
    applied_2, skipped_2 = simulate_run(cache, "Run 2 (same job list again)")

    print("\n=== TEST RESULT ===")
    if applied_2 == 0 and skipped_2 == len(job_list):
        print("PASS — zero duplicate applications on the second run.")
    else:
        print("FAIL — duplicates were applied on the second run.")

    print("\nCache stats:", cache.stats())
