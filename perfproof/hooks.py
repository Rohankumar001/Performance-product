app_name = "perfproof"
app_title = "PerfProof AI"
app_publisher = "Tridots Tech"
app_description = "AI-Powered Performance Intelligence & Go-Live Readiness Platform for Frappe and ERPNext"
app_email = "perfproof@tridots.in"
app_license = "mit"

# ---- Tracing: no-ops unless a signed PerfProof run header is present ----
before_request = ["perfproof.tracer.request.before_request"]
after_request = ["perfproof.tracer.request.after_request"]

before_job = ["perfproof.tracer.jobs.before_job"]
after_job = ["perfproof.tracer.jobs.after_job"]

# ---- Test-data tracking for cleanup ----
doc_events = {
    "*": {
        "after_insert": "perfproof.safety.test_data.track_created_doc",
    }
}

# ---- Background upkeep ----
scheduler_events = {
    "cron": {
        "*/5 * * * *": [
            "perfproof.deploytrace_logic.checks.scheduled_refresh",
        ],
    },
    "hourly": ["perfproof.tracer.drain.cleanup_orphan_buffers"],
}

# ---- Dashboard SPA at /perfproof ----
website_route_rules = [
    {"from_route": "/perfproof/<path:app_path>", "to_route": "perfproof"},
]

# ---- Roles shipped with the app ----
fixtures = [
    {"dt": "Role", "filters": [["name", "like", "PerfProof%"]]},
]
