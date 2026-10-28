# PerfProof AI — Complete Build File

**AI-Powered Performance Intelligence & Go-Live Readiness Platform for Frappe and ERPNext**
*Find the slow code. Get the faster code. Prove it before go-live.*

Version 2.0 · 28 Oct 2026 · Tridots Tech
**This is the only file you need. Everything else is history.**

| Item | Value |
|---|---|
| Backend app | `perfproof` — Frappe app (Python) |
| Frontend | Vue 3 + Vite + frappe-ui, inside the same app at `frontend/` |
| Load runner | `perfproof-runner` — separate Python package (Locust) |
| Demo app | `slowlab` — deliberately bad app, the regression suite |
| Built on | Frappe **v16** · Python 3.14 · Node 24 · MariaDB 11.8 |
| Analyses | v14, v15, v16 client sites |
| Dashboard URL | `http://pp.localhost:8004/perfproof` |
| Built by | A business analyst directing a coding agent (Antigravity) |

---

# Table of contents

**Part A — Foundations**
1. What the product is · 2. Scope · 3. Two rules that never bend · 4. Architecture · 5. Environment · 6. Repository layout · 7. Roles

**Part B — Backend**
8. Data model (all DocTypes, all fields) · 9. hooks.py · 10. Safety layer · 11. Customization Scanner · 12. Load engine · 13. Tracer · 14. The 13 insights · 15. AI Fix Lab · 16. Capacity planning · 17. Surge Shield · 18. DeployTrace · 19. Readiness Report · 20. API layer

**Part C — Frontend**
21. Stack and integration · 22. Scaffold and config · 23. Serving from Frappe · 24. App entry, router, shell · 25. Calling the backend · 26. Live updates · 27. Charts · 28. Shared components · 29. The ten screens

**Part D — Delivery**
30. Multi-version support · 31. Testing · 32. Build order · 33. AGENTS.md · 34. Phase prompts · 35. Known limits

---

# PART A — FOUNDATIONS

## 1. What the product is

PerfProof AI proves, before go-live, how many users a Frappe/ERPNext system can carry, which customization breaks first, what code to replace it with, and what production hardware the fixed system then needs.

It installs on any bench (`bench get-app perfproof`) and works at framework level, so every installed app is covered with no client code change. It runs on stage/UAT sites only.

It is an AI product in exactly two places:
- **Scenario Builder** — turns a plain-words description of a busy period into a runnable test.
- **Fix Lab** — writes replacement code for each finding, then re-runs the load to prove it is faster.

### The seven things that exist nowhere else in the Frappe ecosystem

1. **Concurrency-aware code attribution** — a query taking 4 ms alone and 310 ms at 300 users, named to hook, app, file and line.
2. **A customization scanner that reads the database, not just the repo** — Server Scripts, Client Scripts, fetch chains, Notifications, Webhooks, Workflows, scheduler jobs. Invisible to git and to APM tools.
3. **The verified fix loop** — AI writes it, PerfProof applies it to a stage copy, re-runs, reports real before/after. Fixes that are not faster are shown as rejected.
4. **The evidence-labelled capacity ladder** — Measured / Calculated / Verified on every number.
5. **DeployTrace** — is the commit actually *active*, not just pulled.
6. **Surge Shield** — measures hot-request patterns, then coalesces, scales or isolates.
7. **Per-app health score and a CI regression gate.**

---

## 2. Scope

### In scope for v1

| Area | v1 |
|---|---|
| Framework | Build on Frappe v16; analyse v14, v15, v16 |
| Database | MariaDB only |
| Hosting | Self-hosted bench, Docker, private cloud benches where app install is allowed |
| Measurement | Server-side only |
| Apps covered | Every app installed on the site, automatically |

### Out of scope for v1

PostgreSQL · multi-site bench orchestration · browser-side (Client Script) timing · production monitoring/APM · auto-applying fixes to a repo · any SaaS component.

### What it must NEVER do

- **Never run on production.** Hard block, token file + site flag.
- **Never apply a fix by itself.** It suggests, it proves, a developer applies.
- **Never become an APM.** Pre-go-live only.
- **Never store raw query logs or customer values.** Aggregate patterns, mask values.
- **Never require data to leave the server.** Self-hosted AI model must be supported.
- **Never ask the user to write a script.** Plain words or nothing.
- **Never show an estimate as a measurement.**
- **Never close the core.** Open core, paid partner features and services.

---

## 3. Two rules that never bend

> **1. The tool never runs on a production site.** Every entry point checks this first.
>
> **2. Nothing is reported as faster unless it was measured faster.** The AI writes fixes; the runner proves them.

---

## 4. Architecture

```
                         BROWSER (what people use)
         ┌───────────────────────────────────────────────────┐
         │  PerfProof SPA — Vue 3 + frappe-ui + ECharts       │
         │  at  http://<site>/perfproof                       │
         │  Overview · Scenarios · Runs · Findings · Fix Lab  │
         │  Scanner · Capacity · DeployTrace · Reports        │
         └───────────────────────┬───────────────────────────┘
                                 │  whitelisted API methods only
                                 ▼
         ┌───────────────────────────────────────────────────┐
         │  BACKEND — Frappe app `perfproof` (Python)         │
         │  DocTypes · safety · scanner · tracer · insights · │
         │  fixlab · capacity · deploytrace · api/*           │
         └───────────────────────┬───────────────────────────┘
                                 │
    ┌────────────┬───────────────┴───────────┬─────────────────┐
    ▼            ▼                           ▼                 ▼
 MariaDB      Redis                   Load runners         AI provider
(site data) (trace buffer,          (Locust, separate     (masked code
             aggregates)             machines)             only)
```

---

## 5. Environment

- Frappe v16 bench at `~/perfproof-bench`, site `pp.localhost` (port 8004)
- Python 3.14 · Node 24 · MariaDB 11.8
- `sites/pp.localhost/site_config.json`:
```json
{
  "perfproof_mode": "stage",
  "developer_mode": 1
}
```

---

## 6. Repository layout

```
apps/perfproof/
├── pyproject.toml
├── AGENTS.md                      ← agent rules (section 33)
├── docs/
│   └── PerfProof_AI_Complete_Build.md   ← this file
├── perfproof/                     ← BACKEND
│   ├── hooks.py
│   ├── modules.txt
│   ├── install.py
│   ├── compat/                    ← ALL version-specific code
│   │   ├── __init__.py            ← picks v14/v15/v16 at import
│   │   ├── v14.py  v15.py  v16.py
│   │   └── internals.py           ← single entry point for the rest of the app
│   ├── safety/
│   │   ├── guard.py               ← assert_stage_site()
│   │   ├── signing.py             ← signed run header
│   │   ├── outbound_mock.py
│   │   ├── test_data.py           ← tracking + cleanup
│   │   └── snapshot.py
│   ├── scanner/
│   │   ├── python_rules.py        ← ast-based
│   │   ├── js_rules.py            ← esprima-based
│   │   ├── db_customizations.py   ← Custom Field, Notification, Webhook…
│   │   ├── dump_scan.py           ← v14/v15/v16 restored databases
│   │   └── risk_map.py
│   ├── tracer/
│   │   ├── request.py  sql.py  doc_hooks.py  jobs.py  locks.py
│   │   ├── metrics.py  buffer.py  drain.py
│   ├── analysis/                  ← one module per insight
│   ├── fixlab/
│   │   ├── providers.py  masker.py  context.py  verifier.py  prompts.py
│   ├── capacity/
│   │   ├── usl.py  workload.py  planner.py
│   ├── surge/                     ← Surge Shield (last)
│   ├── deploytrace_logic/
│   │   ├── checks.py  runtime.py
│   ├── api/
│   │   ├── dashboard.py           ← everything the SPA calls
│   │   ├── agent.py               ← runner ↔ controller
│   │   └── admin.py
│   ├── commands/                  ← bench perfproof <action>
│   ├── perfproof_core/            ← Frappe module folders (DocTypes live here)
│   ├── perfproof_scenario/
│   ├── perfproof_analysis/
│   ├── perfproof_fix_lab/
│   ├── perfproof_scanner/
│   ├── perfproof_capacity/
│   ├── deploytrace/
│   ├── templates/                 ← readiness report print format
│   ├── public/frontend/           ← built SPA (git-ignored)
│   └── www/
│       ├── perfproof.py           ← serves SPA, checks role
│       └── perfproof.html
├── frontend/                      ← FRONTEND (Vue 3 source)
│   ├── package.json  vite.config.js  index.html
│   └── src/
│       ├── main.js  router.js  App.vue  api.js
│       ├── components/  pages/  composables/
└── runner/                        ← separate package
    └── perfproof_runner/
```

---

## 7. Roles

| Role | Can do | Sees code/SQL? |
|---|---|---|
| **PerfProof Manager** | Everything: scenarios, runs, settings, AI keys, cleanup | Yes |
| **PerfProof Developer** | View runs, findings, Fix Lab, trigger verification | Yes |
| **PerfProof Viewer** | Dashboards and readiness reports only (PM, client) | **No** |

---

# PART B — BACKEND

## 8. Data model

### 8.1 Core (`perfproof_core`)
- **PerfProof Settings**: Single. `ai_provider`, `ai_base_url`, `ai_model`, `ai_api_key`, `send_code_to_ai`, `production_hosts`, `trace_redis_url`, `default_sla_read_ms`, `default_sla_write_ms`, `default_sla_pdf_ms`, `max_error_rate_pct`, `cleanup_strategy`, `runner_token`, `max_test_users`, `max_duration_minutes`.
- **PerfProof Environment**: `format:ENV-{####}`. `site_url`, `environment_type`, `frappe_version`, `apps_json`, `last_preflight`, `preflight_status`, `agent_api_key`.
- **PerfProof Runner**: `runner_name`, `host`, `max_users`, `last_seen`, `status`.
- **PerfProof Test User**: `user`, `role_key`, `template_user`, `password`, `environment`, `active`.
- **PerfProof Created Doc**: Hidden, `track_changes=0`. `run`, `ref_doctype`, `ref_name`, `docstatus_at_end`, `seq`.

### 8.2 Scenario (`perfproof_scenario`)
- **PerfProof Scenario**: `format:SCN-{####}`. `title`, `plain_description`, `scenario_json`, `load_profile`, `steps_users`, `stage_duration_sec`, `think_time_min`, `think_time_max`, `data_spread`, `validated`.
- **PerfProof Role Mix**: Child. `role_key`, `label`, `users_at_peak`, `template_user`, `flow`.
- **PerfProof Flow**: `flow_name`, `description`, `steps` (Table: Flow Step).
- **PerfProof Flow Step**: Child. `step_key`, `action`, `ref_doctype`, `mapper_method`, `report_name`, `print_format`, `child_rows_min`, `child_rows_max`, `payload_template`, `think_time_sec`, `weight`.

### 8.3 Analysis (`perfproof_analysis`)
- **PerfProof Run**: Submittable, `format:RUN-{####}`. `scenario`, `environment`, `status`, `code_snapshot`, `deploytrace_status`, `started_on`, `ended_on`, `peak_users_reached`, `breaking_point_users`, `first_failing_resource`, `summary_json`, `stages` (Table: Run Stage).
- **PerfProof Run Stage**: Child. `stage_no`, `users`, `duration_sec`, `requests`, `rps`, `p50_ms`, `p95_ms`, `p99_ms`, `error_pct`, `cpu_app_pct`, `cpu_db_pct`, `ram_pct`, `queue_wait_pct`, `lock_waits`, `passed_sla`.
- **PerfProof Step Stat**: Hidden. `run`, `stage_no`, `role_key`, `step_key`, `count`, `p50_ms`, `p95_ms`, `errors`, `db_ms_share`, `hook_ms_share`.
- **PerfProof Query Stat**: Hidden. `run`, `stage_no`, `fingerprint_hash`, `normalized_sql`, `callsite_file`, `callsite_line`, `app`, `count`, `total_ms`, `p95_ms`, `rows_examined_est`, `explain_json`.
- **PerfProof Hook Stat**: Hidden. `run`, `stage_no`, `ref_doctype`, `event`, `handler`, `app`, `count`, `total_ms`, `p95_ms`.
- **PerfProof Lock Event**: Hidden. `run`, `stage_no`, `table_name`, `index_name`, `lock_mode`, `wait_ms`, `waiting_callsite`, `blocking_callsite`, `waiting_sql`, `blocking_sql`, `is_deadlock`.
- **PerfProof Job Stat**: Hidden. `run`, `stage_no`, `queue`, `method`, `enqueued`, `completed`, `avg_wait_ms`, `avg_work_ms`, `backlog_peak`, `drain_time_sec`.
- **PerfProof Finding**: `format:FND-{#####}`. `run`, `insight`, `severity`, `title`, `app`, `file_path`, `line_no`, `ref_doctype`, `evidence_json`, `impact_ms_at_peak`, `status`.

### 8.4 Fix Lab (`perfproof_fix_lab`)
- **PerfProof Fix**: `format:FIX-{#####}`. `finding`, `original_code`, `suggested_code`, `explanation`, `frappe_apis_used`, `behaviour_risks`, `ai_provider_used`, `ai_model_used`, `patch_file`, `fix_branch`, `verification_status`, `before_p50_ms`, `before_p95_ms`, `after_p50_ms`, `after_p95_ms`, `speedup`, `verified_at_users`, `verification_run`.

### 8.5 Scanner and Capacity (`perfproof_scanner`, `perfproof_capacity`)
- **PerfProof Scan**: `format:SCAN-{####}`. `environment`, `source_mode`, `dump_database`, `detected_version`, `apps_scanned`, `started_on`, `items` (Table: Scan Item), `risk_map_json`.
- **PerfProof Scan Item**: Child. `rule_id`, `severity`, `source_type`, `source_name`, `app`, `file_path`, `line_no`, `ref_doctype`, `message`, `suggested_test_action`.
- **PerfProof Module Risk**: `scan`, `module`, `ref_doctype`, `customization_depth`, `transaction_volume`, `avg_child_rows`, `hook_count`, `finding_weight`, `risk_score`.
- **PerfProof Capacity Plan**: `format:CAP-{####}`. `run`, `named_users`, `peak_concurrent_users`, `transactions_per_hour` (Table), `largest_document_rows`, `reports_per_hour`, `growth_pct`, `workload_source`, `stage_safe_users`, `stage_break_users`, `first_failing_resource`, `plan_json`, `verification_run`, `label_legend`.

### 8.6 DeployTrace and Readiness Report
- **DeployTrace Check**: `format:DTC-{#####}`. `environment`, `checked_on`, `overall`, `apps` (Table: App Status).
- **DeployTrace App Status**: Child. `app`, `branch`, `head_commit`, `expected_commit`, `code_pulled`, `code_loaded_web`, `code_loaded_workers`, `migrated`, `assets_built`, `cache_fresh`, `fix_command`.
- **PerfProof Readiness Report**: Submittable. `run`, `capacity_plan`, `verdict`, `verdict_reasons`, `executive_summary`, `open_critical_findings`, `verified_fixes`, `prepared_by`, `approved_by`.

---

## 9. hooks.py
Declarative hooks routing to `tracer.request`, `tracer.jobs`, `safety.test_data`, `deploytrace_logic.checks`, `website_route_rules`, and fixtures.

---

## 10. Safety layer
- `guard.py`: `assert_stage_site()` checking `perfproof_mode == "stage"` and non-production hosts.
- `signing.py`: HMAC-SHA256 signature verification on `X-PerfProof-Run` and `X-PerfProof-Sig`.
- `outbound_mock.py`: Intercepting outgoing requests to GST portals, e-invoice, gateways.
- `test_data.py`: Bulk tracking of test records in `PerfProof Created Doc` and reverse-order cleanup.
- `snapshot.py`: Pre-run bench backup / post-run restore strategy.

---

## 11. Customization Scanner
- `python_rules.py` (ast): loop queries (PP-PY-001), commit in loops (PP-PY-002), unbounded get_all (PP-PY-003), uncached get_doc (PP-PY-004), cascading saves (PP-PY-005), raw SQL formatting (PP-PY-006), synchronous network calls (PP-PY-007), repeated master reads (PP-PY-008), uncommitted enqueues (PP-PY-009).
- `js_rules.py` (esprima): client calls in loops (PP-JS-001), unguarded refresh calls (PP-JS-002).
- `db_customizations.py`: deep fetch chains (PP-CF-001), missing indexes (PP-CF-002), unbounded reports (PP-RP-001), high-volume notifications (PP-NT-001), webhooks (PP-WH-001), frequent schedulers (PP-SJ-001), wildcards in doc_events (PP-HK-001).
- `dump_scan.py`: reading restored MariaDB dumps safely across v14/v15/v16.
- `risk_map.py`: Module Risk Heatmap computation.

---

## 12. Load engine
- `scenario/schema.json` and scenario validator.
- Metadata-driven data pack generation with stock-awareness.
- Real-role test user generation (cloning permissions, never Administrator).
- 1-user dry run preflight.
- Stepped load orchestration with Locust (`perfproof-runner`).

---

## 13. Tracer & 14. Insights
- Request, SQL, Doc events, RQ jobs, lock monitoring, and system metrics tracing.
- Buffer to Redis (`pp:{run}:{stage}:{kind}`) during load; zero MariaDB writes during test traffic.
- Drain window with `frappe.db.bulk_insert`.
- The 13 insights: Hook Cost Map, Lock Collision Map, Concurrency Sensitivity, Row Multiplier, Role Speed Difference, Repeated Work, Naming Series Pressure, Worker Wait vs Work Time, Print/PDF Breakdown, Queue Drain Time, App Health Card, Query in Loop, Missing Index.

---

## 15. AI Fix Lab
- Suggest → ast check / ruff / forbidden pattern validation → unified patch attachment.
- Micro-run re-test with bootstrap confidence interval.
- Behaviour check (saved fields, child rows, GL Entries, Stock Ledger Entries match).
- Verdict: Verified, Not faster, or Behaviour changed.

---

## 16. Capacity Planning
- Universal Scalability Law (USL) linearised fit.
- Little's Law for queueing and worker sizing.
- Evidence labels: Measured / Calculated / Verified.

---

## 17. Surge Shield
- Single-flight coalescing, worker auto-bursting, isolated queue routing, admission control.
- Clear plain-language diagnosis and sizing rules.

---

## 18. DeployTrace
- Checks: Git pulled commit, web process reload, worker reload, DocType migration, asset build, cache freshness.
- Per-app Green / Amber / Red status with exact remediation commands.

---

## 19. Readiness Report
- Executive summary, Go / Go with conditions / No-Go verdict, capacity ladder, sign-off block.

---

## 20. API Layer & Frontend (Parts C & D)
- `perfproof/api/dashboard.py`, `agent.py`, `admin.py`.
- Vue 3 + Vite + frappe-ui + ECharts SPA served at `/perfproof`.
- Overview, Scanner, DeployTrace, Scenarios, Runs, Run Live, Findings, Fix Lab, Capacity, Reports, Settings.
- Deliberately bad test app `slowlab`.
