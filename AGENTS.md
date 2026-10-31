# PerfProof — agent instructions

Spec: docs/PerfProof_FINAL.md. Read the relevant Part before coding.

THIS APP ALREADY EXISTS. Never run bench new-app. Never delete working code
except the explicit removals in Part B2. Start with Build step 1.

## Environment
Frappe v16 bench at ~/perfproof-bench, site pp.localhost (port 8004).
Python 3.14, Node 24, MariaDB 11.8, developer mode on.
Backend: perfproof/ (Python). Frontend: frontend/ (Vue 3 + Vite).
Always `bench start`, never `bench serve`.

## The product rule that beats every other preference
Every message the user sees says three things: what happened, why, and what to
do next. Plain English. No stack traces in the main view. If you cannot write a
clear suggested action for an error, the feature is not finished.

## Versions
PerfProof runs on v16 only. Targets may be v13-v16, reached over the web API.
- All version-specific code lives in perfproof/compat/ and nowhere else.
- Never assume a field exists on a target. Check the map, or read one record.
- If a check cannot run on a version, record that in the results. Never skip
  silently and never report a zero as if it had been measured.

## Hard rules
- Change only apps/perfproof and apps/slowlab. Never touch frappe or erpnext.
- Every test and audit entry point calls safety.guard first, and fails closed.
- The test-site check is a confirm-list, never a list of banned words.
- Preflight blockers stop a run. They are not warnings and cannot be bypassed.
- Never store a target's username and password - API key and secret only.
- Never log or display a git token or API secret, including inside errors.
- subprocess always takes an argument list. Never shell=True.
- Never guess a mandatory field value. Ask, with a suggested default.
- Never show a number that was not measured. No estimates dressed as results.
- Viewer role never receives source code or file paths from any API method.
- Frontend calls whitelisted API methods only, never the database.
- Stat tables: bulk_insert at drain, never row-by-row during a run.

## Working style
I am a business analyst, not a developer.
1. Explain the plan in plain English and wait for my go-ahead before coding.
2. One build step at a time. Never jump ahead.
3. After each change, give the exact commands and what I should see on screen.
4. Give me a test I can run myself in the browser, not only a unit test.
5. If the spec is unclear, ask. Do not invent behaviour.

## Commands
bench --site pp.localhost migrate
bench --site pp.localhost run-tests --app perfproof
cd frontend && yarn build
