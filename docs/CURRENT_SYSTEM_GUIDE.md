# PerfProof AI — Current System Architecture & Developer Guide

This document explains how **PerfProof AI** works right now as implemented in the codebase (`/home/kesav/perfproof-bench/apps/perfproof`), including its frontend workflow, backend APIs, load testing engine, AI synthesis, safety hooks, MCP server, and known gaps as of **2026-12-05**.

---

## 1. High-Level Architecture

PerfProof AI is a Frappe v16 / ERPNext custom app paired with a Vue 3 Single Page Application (SPA) served at `/perfproof`, plus an external MCP server for AI-assisted testing and codebase operations.

```text
Browser (Vue 3 SPA at /perfproof)
   │  POST /api/method/perfproof.api.*
   ▼
Frappe Web Server (port 8004, site pp.localhost)
   ├── perfproof.api.connections       ──▶ Connect & probe target site
   ├── perfproof.api.prerequisites     ──▶ Inspect & provision test users/customers/items
   ├── perfproof.api.load_test         ──▶ Templates, AI plan builder, LoadTestExecutionManager,
   │                                       VABT, API Discovery, Slow Query EXPLAIN, PDF Report
   ├── perfproof.api.dashboard         ──▶ Runs, scenarios, settings
   └── perfproof.api.admin             ──▶ PerfProof Settings & SLA limits
   │
   ├── Background Threads (LoadTestExecutionManager)
   │      └── requests.Session() ──────▶ Live HTTP traffic against Target ERPNext Site
   │      └── Frappe Cache (Redis) ────▶ Live telemetry polling (`perfproof_load_test_<run_id>`)
   │      └── MariaDB (`PerfProof Run`, `PerfProof Step Stat`, `EXPLAIN`)
   │
External MCP Client (Claude)
   └── HTTP/SSE (:8088, X-API-Key) ────▶ perfproof_mcp_server.py
```

---

## 2. Repository & Module Map

### Frontend (`frontend/src/`)
| File | Route / Purpose |
|---|---|
| `App.vue` | 240px Frappe UI sidebar (`Go-live check` steps 1–4 + `Workspace`), 52px breadcrumb topbar |
| `router.js` | Routes `/connections`, `/prerequisites`, `/load-test`, `/runs`, `/runs/:name`, `/reports`, `/settings` |
| `api.js` | `callApi(method, args)` wrapper calling `/api/method/perfproof.api.<method>` with `X-Frappe-CSRF-Token` |
| `style.css` | Shared Frappe UI design system tokens, cards, 2×2 grids, sticky `.footbar`, tables, modals |
| `pages/Connections.vue` | Step 1 — Target site credentials, source path/git config, live probe, `Before you continue` checklist |
| `pages/Prerequisites.vue` | Step 2 — Workload presets, natural-language modal, readiness checks, provisioning & cleanup |
| `pages/LoadTest.vue` | Step 3 — 5 tabs (`Load Test & Cockpit`, `API Catalogue`, `VABT Suite`, `Worker Fleet`, `Slow Query Explainer`) + Live Execution Telemetry view (`?view=results`) |
| `pages/Reports.vue` | Step 4 — Go-live verdict strip, KPI cards, charts, `Results by request`, `Database findings`, PDF export |
| `pages/Runs.vue` / `RunLive.vue` | Test run history table & live run monitor view |
| `pages/Settings.vue` | AI provider settings, SLA thresholds, and Production Host Safeguard Blocklist |

### Backend (`perfproof/`)
| Module | Responsibility |
|---|---|
| `hooks.py` | Hooks `before_request`/`after_request` tracer, `before_job`/`after_job`, `* -> after_insert` test-data tracking, SPA route `/perfproof/<app_path>` |
| `www/perfproof.py` & `www/perfproof.html` | Authenticates user (`System Manager` or `PerfProof*` role), injects `window.boot` (user, roles, `csrf_token`), mounts compiled Vite SPA |
| `api/connections.py` | `list_connections`, `get_connection`, `save_connection`, `test_connection_live`, `ensure_local_admin_keys` |
| `connect/probe.py` | Probes target URL, Frappe version, installed apps, and source access |
| `api/prerequisites.py` | `parse_prerequisites`, `check_prerequisites`, `provision_prerequisites`, `validate_and_provision`, `cleanup_prerequisites` |
| `api/load_test.py` | Whitelisted endpoints for templates, plans, load execution, status, VABT, API catalogue, exports, AI plan, worker fleet, slow queries, executive PDF |
| `load_test/templates.py` | Built-in `TEMPLATES` (`sales_order_flow`, `concurrent_doctype_burst`, `rest_api_throughput`) |
| `load_test/ai_builder.py` | `generate_ai_test_plan(prompt)` — regex + live Frappe DocType schema introspection (`get_meta` + foreign key lookup) |
| `load_test/runner.py` | `LoadTestExecutionManager` — multi-threaded HTTP load runner, percentile/throughput calculator, cache updater, DB persister |
| `load_test/vabt_runner.py` | `VABTRunner` — 5 functional & boundary checks (`VABT-01` to `VABT-05`) |
| `load_test/api_discovery.py` | `APIDiscoveryEngine` — scans core DocTypes, mandatory fields, whitelisted endpoints, O2C/P2P chains |
| `load_test/distributed_nodes.py` | Worker fleet registry (`DEFAULT_WORKER_NODES`, cache-backed) & proportional telemetry distributor |
| `load_test/query_explainer.py` | Benchmark slow queries + live MariaDB `EXPLAIN` analyzer & index DDL generator |
| `load_test/executive_report.py` | Compiles `get_executive_report_data()` and generates downloadable PDF via `frappe.utils.pdf.get_pdf` |
| `load_test/exporter.py` | `ResultExporter.to_csv()`, `to_json()`, `to_html()` |
| `safety/guard.py` | `assert_stage_site()` production safeguard check |
| `api/admin.py` | `get_settings`, `save_settings` for `PerfProof Settings` |
| `api/dashboard.py` | `list_runs`, `get_run`, `list_scenarios`, `save_scenario`, findings endpoints |

### MCP Server (`/home/kesav/perfproof-bench/perfproof_mcp_server.py`)
- Starlette + `FastMCP` server listening on `0.0.0.0:8088` with dual transports:
  - Streamable HTTP: `/mcp`
  - SSE: `/sse` (with `/messages/`)
  - Health endpoint: `GET /`
- Protected by `TokenAuthASGIMiddleware` (`X-API-Key: <token>` or `Authorization: Bearer <token>`, stored in `.perfproof_mcp_token`).
- Exposes **14 tools**:
  - PerfProof diagnostics: `check_prerequisites`, `provision_prerequisites`, `explain_slow_query`, `get_slow_queries_benchmark`, `get_distributed_worker_fleet`, `get_executive_sign_off_report`
  - App code & build tools (scoped strictly to `apps/perfproof`): `list_project_files`, `search_code`, `read_code_file`, `edit_code_file`, `write_code_file`, `get_git_status_and_diff`, `build_perfproof`, `run_perfproof_tests`

---

## 3. End-to-End User Workflow (Step by Step)

### Step 1: Connect site (`/perfproof/connections`)
1. On load, `Connections.vue` calls `api.listConnections()`. If none exist, `useLocalDefaults()` calls `ensureLocalAdminKeys()` to provision/reuse Administrator API keys.
2. User configures `Connection name`, `Environment`, `Base URL`, `Site name (Host header)`, `API key`, `API secret`, optional `Source code` (`Local bench path` or `Git repository`), and confirms `"This is not a production site"`.
3. Clicking **Test connection** calls `connections.test_connection_live`, updating response latency, Frappe version, signed-in user, installed apps, and the `Before you continue` display checklist (`form.site_url && form.api_key`, `testResult?.status === 'Connected'`, `form.confirmed_test_site`).
4. Clicking **Save and continue →** calls `connections.save_connection` and navigates to `/perfproof/prerequisites`.

### Step 2: Prepare test data (`/perfproof/prerequisites`)
1. On load (and whenever workload presets change), `Prerequisites.vue` calls `prerequisites.check_prerequisites`, inspecting:
   - Virtual users (`perfproof_user_*@perfproof.test`)
   - Required roles (`Sales User`, `Accounts User`)
   - Default Company & Fiscal Year
   - Customers (`PerfProof Customer *`, optionally linked to `Address` & `Contact` via `Dynamic Link`)
   - Items & `Item Price` (`PERF-ITEM-*` in `Standard Selling`)
   - Warehouse stock (`Stores - PPS` / default warehouse)
2. Users can click **Describe in words instead**, enter plain English (e.g., *"30 customer detail along with the address and phone"*), and click **Apply & validate** → calls `prerequisites.validate_and_provision`, which parses quantities/flags, creates missing records, and refreshes readiness checks.
3. Users can clean up generated records via **··· → Remove test data** (`prerequisites.cleanup_prerequisites`).
4. Clicking **Continue to load test →** provisions any remaining missing items (`provisionPrerequisites`) and navigates to `/perfproof/load-test`.

### Step 3: Configure load test (`/perfproof/load-test`)
1. On load, `LoadTest.vue` calls `get_templates()` and `listConnections()`.
2. Users can:
   - Pick a scenario card (`Sales Order flow`, `Document create burst`, `Read benchmark`)
   - Click **Build from description** → calls `load_test.generate_ai_plan(prompt)` to dynamically introspect target DocTypes (`ai_builder.py`) and generate samplers + payloads
   - Adjust **Virtual users** (1–500 slider + input + quick picks), **Ramp-up time**, **Test duration**, **Think time**, **Loops per user**, **Ramp profile**, edit/add/delete requests, customize **Pass criteria**, or **Save as plan** (`load_test.save_plan` → `PerfProof Scenario`).
3. Clicking **Start load test →** calls `load_test.start_load_test(testPlan)` and switches to `?view=results` (`Execution Telemetry`):
   - Polls `load_test.get_run_status(run_id)` every `1200ms` until `status` is `Completed`, `Stopped`, or `Failed`.
   - Displays KPIs, **JMeter Aggregate Report** table, **View Results Tree**, Stop/Re-run controls, and **CSV** / **HTML** download links.
4. Additional Studio tabs on this page: **API Catalogue**, **VABT Suite**, **Worker Fleet**, **Slow Query Explainer**.

### Step 4: Go-live report (`/perfproof/reports`)
1. Calls `load_test.get_executive_report` → `get_executive_report_data()`.
2. Resolves the latest run from Frappe cache (`perfproof_load_test_*`) or database (`PerfProof Run` / `PerfProof Step Stat`).
3. Renders verdict banner, 4 KPI cards, charts, `Results by request`, `Database findings` (with `Copy` SQL DDL button), and **Export PDF** (`download_executive_pdf`).

---

## 4. How the Load Test Engine Works (`runner.py`)

When `start_load_test(plan_data)` is called:
1. `LoadTestExecutionManager` resolves target URL and `Authorization: token <api_key>:<api_secret>` from `PerfProof Connection` (or local `Administrator`). It blocks runs marked `Environment = Production` without `confirmed_test_site`.
2. Creates a background thread (`run()`) and generates a `run_id` (`RUN-YYYYMMDD-HHMMSS`).
3. Starts a resource monitor thread (`_monitor_resources`) sampling host CPU/RAM via `psutil` and MariaDB threads (`SELECT count(*) FROM information_schema.processlist`), updating Redis cache every 1 second.
4. Spawns `virtual_users` threads in `ThreadPoolExecutor`:
   - Each VU opens a `requests.Session()` with `X-PerfProof-Run` and `X-PerfProof-VU` headers.
   - Loops up to `iterations` (stopping early if `is_stopped` or `duration_sec` is reached).
   - Runs each sampler sequentially via `_execute_sampler()`, interpolating `{{var}}`, asserting `status_code == expected_status` and `latency_ms <= max_latency_ms`, and optionally extracting JSON dot-paths (`extract_variable` → `ctx[variable_name]`).
   - Sleeps `think_time_sec` between samplers.
5. `generate_aggregate_report()` computes per-sampler and `TOTAL` metrics directly from recorded latencies and `len(res.content)` (`average_ms`, `median_ms`, `p90_ms`, `p95_ms`, `p99_ms`, `min_ms`, `max_ms`, `error_pct`, `throughput_rps`, `received_kb_sec`).
6. `_finalize_run()` writes the final status to cache and persists `PerfProof Scenario`, `PerfProof Run`, and `PerfProof Step Stat` records to MariaDB.

---

## 5. Known Current Issues & Gaps (As-Is State)

The following verified bugs currently affect the system as an end user:

### Execution & JMeter Parity
1. **Templates stripped in UI (`LoadTest.vue:491-505`):** `payload`, `headers`, `extract_variable`, `variable_name`, and `max_latency_ms` are dropped when loading `get_templates()`, sending `{}` on POST templates.
2. **AI plans lose extractor variables in UI (`LoadTest.vue:380-390`):** `extract_variable` and `variable_name` are dropped during mapping, so `{{sales_order_id}}` is never extracted in browser-started runs (`404`).
3. **Missing Payload/Headers inputs in UI (`LoadTest.vue:334-348, 1514-1545`):** `Edit HTTP Request` modal and `addRequest()` have no JSON body, headers, or `variable_name` fields.
4. **View Results Tree key mismatch (`LoadTest.vue:1154-1203` vs `runner.py:265-277`):** Runner emits `sampler_name` and `response_preview` (no sent payload/headers); UI reads `s.label`, `response_body`, `request_headers`, and `payload` — resulting in blank titles and empty response/request previews.
5. **Stale hardcoded `delivery_date` (`templates.py:49,101`, `vabt_runner.py:208`):** Hardcoded `"2026-11-15"`, `"2026-11-20"`, and `"2026-12-01"` cause HTTP `417` validation errors.
6. **Silent Sales Order body injection (`runner.py:217-221`):** Injects `items` / `delivery_date` into Sales Order POSTs if missing, modifying user payloads silently.
7. **Ramp profiles unimplemented (`runner.py:130-133`):** All `concurrency_profile` options run the same linear ramp delay; distributed worker fleet nodes are not actually dispatched to by `LoadTestExecutionManager`.
8. **AI read-only prompt regex (`ai_builder.py:158`):** `\b(read|...)\b` misses `"reading"`/`"listing"`, generating `POST` plans instead of `GET`.

### Broken Studio Tabs, Reports & Navigation
9. **API Catalogue tab (`LoadTest.vue:1252` vs `api_discovery.py:19-25`):** UI checks `discoveryData.routes`; backend returns `endpoints` and `doctypes`.
10. **VABT Suite tab (`LoadTest.vue:1291-1308` vs `vabt_runner.py:58-65`):** UI reads `tests` / `status === 'PASS'`; backend returns `test_cases` / `'Passed'`.
11. **Worker Fleet tab (`LoadTest.vue:451-453, 1348-1354` vs `distributed_nodes.py:11-62`):** UI reads `node_id`/`host` instead of `id`/`ip` (causing `127.0.0.1` display and HTTP `500` on Ping).
12. **Slow Query Explainer tab (`LoadTest.vue:1402` vs `query_explainer.py:108`):** UI reads `customExplainResult.plan`; backend returns `explain_plan`.
13. **Static report elements (`Reports.vue:203,225,244-295`, `executive_report.py:155-160`, `exporter.py:109`):** Static `"Lock wait 1.8 s"`, `"11 failed · all HTTP 417"`, static SVG charts, hardcoded PDF signers, and hardcoded `pp.localhost:8004` in HTML exports.
14. **Sidebar links (`App.vue:189,207`):** `Test runs` links to `/reports` instead of `/runs`, and `Settings` links to `/connections` instead of `/settings`.
15. **Target DB schema on `pp.localhost`:** Creating a Sales Order for a customer with a linked `Address` (`PerfProof Customer 10`) raises `MySQLdb.OperationalError: (1054, "Unknown column 'tax_category' in 'SELECT'")`.

---

## 6. Local Development & Verification Commands

```bash
# Start Frappe Bench (web on :8004, socketio on :9004, redis on :11004/:13004, watch, worker, schedule)
cd /home/kesav/perfproof-bench && bench start

# Build Vue frontend & sync Frappe assets
export PATH="/home/kesav/.nvm/versions/node/v24.22.1/bin:$PATH"
cd /home/kesav/perfproof-bench/apps/perfproof/frontend && yarn build
cd /home/kesav/perfproof-bench && bench --site pp.localhost clear-cache && bench build --app perfproof

# Run PerfProof unit tests
cd /home/kesav/perfproof-bench && bench --site pp.localhost run-tests --app perfproof

# Start MCP Server (listens on 0.0.0.0:8088, token in .perfproof_mcp_token)
cd /home/kesav/perfproof-bench && /home/kesav/perfproof-bench/env/bin/python /home/kesav/perfproof-bench/perfproof_mcp_server.py
```
