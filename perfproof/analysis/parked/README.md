# Parked Analysers

These 10 analysers require an agent running inside the target Frappe site (e.g., to inspect private hook events, SQL lock contention, nginx request-start headers, and worker thread state). Over a web API they report zeros.

Parked analysers:
1. `hook_cost.py` (Hook execution cost)
2. `lock_collision.py` (Database lock collisions)
3. `repeated_work.py` (Redundant query work)
4. `row_multiplier.py` (Child row query multiplier)
5. `naming_series.py` (Series lock contention)
6. `queue_drain.py` (Background queue drain)
7. `print_pdf.py` (Print format breakdown)
8. `app_health.py` (App health scoring)
9. `worker_wait.py` (Nginx to Gunicorn wait time)
10. `concurrency_sensitivity.py` (SQL fingerprint concurrency)

They are preserved here for a future build where an in-site agent is deployed.
