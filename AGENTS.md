# PerfProof AI — agent instructions

The complete spec is docs/PerfProof_AI_Complete_Build.md. Read the relevant
Part before writing code.

## Environment
Frappe v16 bench at ~/perfproof-bench, site pp.localhost (port 8004),
Python 3.14, Node 24, MariaDB 11.8, developer mode on.
Backend: perfproof/ (Python). Frontend: frontend/ (Vue 3 + frappe-ui + ECharts).

## Versions
Developed on v16; must analyse v14/v15/v16 client data.
- Scanner/report code uses public API only (frappe.db.get_all, frappe.get_doc,
  frappe.qb, SQL on documented tables). No private framework internals.
- Internals-touching code lives only in perfproof/compat/v14.py, v15.py, v16.py.
- Never assume a column exists; check first and degrade gracefully.

## Hard rules
- Change only apps/perfproof. Never modify frappe or erpnext.
- This app reads and reports. Never write to site data without asking me first.
- Every load/scan/cleanup entry point calls assert_stage_site() first.
- Never add frappe.db.commit() inside doc events.
- Never use ignore_permissions in user-facing APIs.
- Viewer role must never receive code, SQL or file paths from any API method.
- Create DocTypes with field names exactly as the spec lists them.
- Frontend calls whitelisted API methods only — never the DB directly.
- Stat tables: bulk_insert at drain, never row-by-row during load.

## Working style
I am a business analyst, not a developer.
1. Explain the plan in plain English and wait for my go-ahead before coding.
2. One task at a time; never jump ahead to a later milestone.
3. After each change, give the exact bench commands to run and what I should
   see in the browser if it worked.
4. Write a test I can run myself from the UI, not only a unit test.
5. If the spec is ambiguous, ask — do not invent behaviour.

## Commands
- Tests: bench --site pp.localhost run-tests --app perfproof
- Build UI: cd frontend && yarn build
- After DocType change: bench --site pp.localhost migrate
- After JS/CSS change: bench build && bench --site pp.localhost clear-cache

