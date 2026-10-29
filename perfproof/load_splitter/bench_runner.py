import concurrent.futures
import time
import requests
from typing import Any, Dict, List


class LoadSplitterBenchmark:
    """Simulates mixed concurrent traffic bursts to prove isolation and time windowing."""

    def __init__(self, target_url: str = "http://pp.localhost:8004"):
        self.target_url = target_url.rstrip("/")
        self.endpoint = f"{self.target_url}/api/method/perfproof.load_splitter.api.process_order"

    def run_benchmark(
        self,
        total_requests: int = 60,
        concurrency: int = 15,
    ) -> Dict[str, Any]:
        """
        Dispatches a heterogeneous mix of requests:
          - 40% Express Critical (1 item, express=1)
          - 40% Standard Interactive (5 items, express=0)
          - 20% Heavy Bulk Batch (30 items, express=0)
        """
        results_by_bucket: Dict[str, List[float]] = {
            "critical_express": [],
            "standard_interactive": [],
            "bulk_heavy_batch": [],
            "drained": [],
        }
        status_counts = {"COMPLETED": 0, "ACCEPTED_DRAINED": 0, "FAILED": 0}

        def send_request(req_id: int):
            t_start = time.time()
            # Determine traffic profile
            r_type = req_id % 10
            if r_type < 4:
                # Express Critical
                payload = {"items_count": 1, "express": 1}
                headers = {"x-express-order": "1"}
                expected_bucket = "critical_express"
            elif r_type < 8:
                # Standard Interactive
                payload = {"items_count": 5, "express": 0}
                headers = {}
                expected_bucket = "standard_interactive"
            else:
                # Heavy Bulk
                payload = {"items_count": 30, "express": 0}
                headers = {}
                expected_bucket = "bulk_heavy_batch"

            try:
                resp = requests.post(self.endpoint, json=payload, headers=headers, timeout=10)
                lat = (time.time() - t_start) * 1000.0

                if resp.status_code in (200, 201):
                    data = resp.json().get("message", {})
                    # Check if executed or drained
                    if data.get("status") == "ACCEPTED_DRAINED":
                        status_counts["ACCEPTED_DRAINED"] += 1
                        results_by_bucket["drained"].append(lat)
                    else:
                        status_counts["COMPLETED"] += 1
                        assigned_bucket = resp.headers.get("x-load-bucket") or expected_bucket
                        results_by_bucket.setdefault(assigned_bucket, []).append(lat)
                    return True
                elif resp.status_code == 202:
                    status_counts["ACCEPTED_DRAINED"] += 1
                    results_by_bucket["drained"].append(lat)
                    return True
                else:
                    status_counts["FAILED"] += 1
                    return False
            except Exception:
                status_counts["FAILED"] += 1
                return False

        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(send_request, i) for i in range(total_requests)]
            concurrent.futures.wait(futures)
        total_time = time.time() - t0

        # Calculate metrics per bucket
        bucket_metrics = {}
        for b_name, lats in results_by_bucket.items():
            if not lats:
                bucket_metrics[b_name] = {"count": 0, "mean_ms": 0, "p95_ms": 0}
                continue
            lats.sort()
            p95 = lats[int(len(lats) * 0.95)] if lats else 0
            bucket_metrics[b_name] = {
                "count": len(lats),
                "mean_ms": round(sum(lats) / len(lats), 2),
                "p95_ms": round(p95, 2),
            }

        return {
            "total_requests": total_requests,
            "concurrency": concurrency,
            "elapsed_seconds": round(total_time, 2),
            "throughput_rps": round(total_requests / max(total_time, 0.01), 1),
            "status_counts": status_counts,
            "buckets": bucket_metrics,
        }

