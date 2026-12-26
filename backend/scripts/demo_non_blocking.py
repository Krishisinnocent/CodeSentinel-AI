"""Demo + test for: "long-running analysis doesn't block FastAPI".

    python -m scripts.demo_non_blocking https://github.com/we45/Vulnerable-Flask-App

1. POST /audits           -> must answer fast (202) even though the analysis takes a while
2. While the Celery worker clones + analyzes, hammer GET /health and record response times
3. Wait for the analysis to finish and print the findings summary

Needs: API on :8000, `celery -A app.celery_app worker` running, Redis and PostgreSQL up.
Exit code 0 = the API stayed responsive the whole time.
"""
import statistics
import sys
import time

import httpx

BASE = "http://localhost:8000/api/v1"
MAX_HEALTH_LATENCY_S = 0.5     # the API must answer health checks well within this while a job runs
MAX_SUBMIT_LATENCY_S = 5.0     # POST /audits only registers + queues; it must not wait for the analysis


def main(repo_url: str) -> int:
    with httpx.Client(timeout=30) as client:
        t0 = time.perf_counter()
        res = client.post(f"{BASE}/audits", json={"repo_url": repo_url})
        submit_s = time.perf_counter() - t0
        res.raise_for_status()
        job = res.json()
        print(f"POST /audits -> {res.status_code} in {submit_s:.2f}s  {job}")

        analysis_id = job["analysis_id"]
        latencies, polls, status = [], 0, "queued"
        start = time.perf_counter()
        while status not in ("completed", "failed") and time.perf_counter() - start < 900:
            t = time.perf_counter()
            client.get(f"{BASE}/health").raise_for_status()
            latencies.append(time.perf_counter() - t)
            time.sleep(0.1)
            polls += 1
            if polls % 10 == 0:
                status = client.get(f"{BASE}/analyses/{analysis_id}").json()["status"]

        total = time.perf_counter() - start
        summary = client.get(f"{BASE}/analyses/{analysis_id}/summary").json()

    print(f"\nanalysis {analysis_id} {status} after {total:.1f}s")
    print(f"{len(latencies)} /health calls while it ran: "
          f"median {statistics.median(latencies) * 1000:.0f} ms, max {max(latencies) * 1000:.0f} ms")
    print(f"score={summary['score']} total={summary['total']} by_severity={summary['by_severity']} "
          f"by_tool={summary['by_tool']}")
    if summary.get("error_message"):
        print("notes:", summary["error_message"])

    ok = status == "completed" and submit_s < MAX_SUBMIT_LATENCY_S and max(latencies) < MAX_HEALTH_LATENCY_S
    print("\nRESULT:", "PASS - API stayed responsive during analysis" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "https://github.com/we45/Vulnerable-Flask-App"))
