"""Performance benchmark verifying recommendation and core API endpoints respond under 2 seconds."""

from pathlib import Path
import statistics
import sys
import time

from fastapi.testclient import TestClient

from app.core.rate_limiter import rate_limiter
from app.database.connection import engine
from app.main import app


TARGET_MAX_MS = 2000.0
ITERATIONS = 15


def _measure(fn, n: int = ITERATIONS) -> dict:
    times_ms: list[float] = []
    for _ in range(n):
        rate_limiter.reset()
        t0 = time.perf_counter()
        res = fn()
        elapsed = (time.perf_counter() - t0) * 1000.0
        assert res.status_code in (200, 201), f"Unexpected HTTP {res.status_code}: {res.text}"
        times_ms.append(elapsed)
    times_sorted = sorted(times_ms)
    p95_idx = min(len(times_sorted) - 1, int(0.95 * len(times_sorted)))
    return {
        "min_ms": min(times_ms),
        "avg_ms": statistics.mean(times_ms),
        "p95_ms": times_sorted[p95_idx],
        "max_ms": max(times_ms),
    }


def run_benchmark() -> int:
    engine.dispose()
    db_file = Path("agrosense.db")
    if db_file.exists():
        db_file.unlink()

    try:
        with TestClient(app) as client:
            login = client.post(
                "/api/auth/login",
                json={"email": "rakesh@agrosense.ai", "password": "agrosense123"},
            )
            assert login.status_code == 200, login.text
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # Warm up & seed one analysis record for /recommendations/latest & PDF benchmarks
            warm = client.post(
                "/api/analysis/predict",
                headers=headers,
                json={
                    "crop": "Maize",
                    "soil_type": "Sandy",
                    "N": 45,
                    "P": 38,
                    "K": 35,
                    "ph": 6.4,
                    "moisture": 42,
                    "temp": 26,
                    "humidity": 60,
                    "save_record": True,
                },
            )
            assert warm.status_code == 200, warm.text

            suites = [
                (
                    "POST /api/analysis/predict (AI+STCR)",
                    lambda: client.post(
                        "/api/analysis/predict",
                        headers=headers,
                        json={
                            "crop": "Maize",
                            "soil_type": "Sandy",
                            "N": 45,
                            "P": 38,
                            "K": 35,
                            "ph": 6.4,
                            "moisture": 42,
                            "temp": 26,
                            "humidity": 60,
                            "save_record": False,
                        },
                    ),
                ),
                (
                    "POST /api/sensors/ingest",
                    lambda: client.post(
                        "/api/sensors/ingest",
                        headers=headers,
                        json={
                            "device_id": "BENCH-NODE-01",
                            "crop_name": "Maize",
                            "soil_type": "Sandy",
                            "N": 45,
                            "P": 38,
                            "K": 35,
                            "ph": 6.4,
                            "moisture": 42,
                            "temp": 26,
                            "humidity": 60,
                        },
                    ),
                ),
                ("GET /api/recommendations/latest", lambda: client.get("/api/recommendations/latest")),
                ("GET /api/recommendations/latest/report-pdf", lambda: client.get("/api/recommendations/latest/report-pdf")),
                (
                    "POST /api/assistant/ask (te)",
                    lambda: client.post("/api/assistant/ask", json={"question": "నా మొక్కజొన్న పంట స్థితి?", "language": "te"}),
                ),
            ]

            print(f"\n=== AgroSense AI Performance Benchmark ({ITERATIONS} runs/endpoint, SLA < {TARGET_MAX_MS:.0f} ms) ===")
            print(f"{'Endpoint':<42} {'Min(ms)':>9} {'Avg(ms)':>9} {'p95(ms)':>9} {'Max(ms)':>9} {'Status':>8}")
            print("-" * 92)

            all_ok = True
            for name, fn in suites:
                stats = _measure(fn, ITERATIONS)
                ok = stats["p95_ms"] < TARGET_MAX_MS and stats["max_ms"] < TARGET_MAX_MS
                if not ok:
                    all_ok = False
                tag = "PASS" if ok else "FAIL"
                print(
                    f"{name:<42} {stats['min_ms']:>9.1f} {stats['avg_ms']:>9.1f} "
                    f"{stats['p95_ms']:>9.1f} {stats['max_ms']:>9.1f} {tag:>8}"
                )

            print("-" * 92)
            return 0 if all_ok else 1
    finally:
        engine.dispose()
        if db_file.exists():
            db_file.unlink()


if __name__ == "__main__":
    sys.exit(run_benchmark())
