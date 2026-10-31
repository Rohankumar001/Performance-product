# PerfProof — Final Build Specification

**One Frappe app that proves a system is ready to go live.**

Version 5.0 · 31 Oct 2026 · Tridots Tech
**This is the only specification. It replaces every earlier document. Nothing else is needed to build this project.**

| | |
|---|---|
| App | `perfproof` — **already exists on this bench, continue with it** |
| Bench | `~/perfproof-bench` · site `pp.localhost` · port 8004 |
| Runs on | Frappe v16 · Python 3.14 · Node 24 · MariaDB 11.8 |
| Tests sites running | Frappe v13 – v16 (local, stage, pre-prod) |
| Backend | Python / Frappe |
| Frontend | Vue 3 + Vite, inside the same app |
| Opens at | `http://pp.localhost:8004/perfproof` |
| Demo app | `slowlab` — already exists, needs completing |

---

# PART A — ORIENTATION

## A1. What the product does

You point PerfProof at a Frappe or ERPNext system and ask a question like:

> *"Can 100 sales people create orders at the same time without the system slowing down?"*

PerfProof then:

1. **Looks at the system** — DocTypes, custom code, available APIs
2. **Checks it can give a real answer** — enough users, enough data, enough disk, enough machine
3. **Says honestly when it can't** — and offers what to do instead
4. **Runs the test** — real logins, real documents, real concurrency
5. **Reports in plain words** — how many users it holds, where it broke, what to fix

The person using it does not need to be a developer.

## A2. Who uses it

| Person | Uses it to | Sees |
|---|---|---|
| Business Analyst | Check a client system before go-live | "Holds 240 users, breaks at 310" |
| QA Lead | Re-test after each release | Same test, compared with last time |
| Developer | Find what to fix | The file and line |
| PM / Client | Decide go or no-go | One page, one verdict |

## A3. The rule that beats every other preference

> **Every message the user sees says three things: what happened, why, and what to do next.**
> Plain English. No stack traces in the main view. **If you cannot write a clear suggested action for an error, the feature is not finished.**

❌ `ValidationError: insufficient disk allocation in target environment`

✅
```
We can't run this test — the stage server is nearly full.

   You asked for:    100 users × 10 rounds = 3,000 sales orders
   That needs:       about 180 MB
   Server has free:   94 MB

   What you can do:
   • Run 1,000 orders instead (about 60 MB) — still finds the breaking point
   • Free up space on the stage server, then try again
   • Run a browsing-only test, which creates nothing
```

## A4. What this product does NOT claim

Honesty is the product's main asset. Never show a number that was not measured.

- No hook timings, SQL fingerprints or lock collisions — those need code running **inside** the target site, which is a later build.
- No production hardware sizing from a stage run.
- No estimate presented as a result.

---

# PART B — START HERE

## B1. The app already exists

**Never run `bench new-app`. Never start over. Never delete working code** except the explicit removals in B2.

Already built and kept: app skeleton, `hooks.py`, roles, ~20 DocTypes across 7 modules, the safety module files, the scanner (`python_rules`, `js_rules`, `db_customizations`, `risk_map`), the Locust runner package, the Vue frontend shell, `slowlab`, and git history on both apps.

## B2. Removals — do these first

These were interesting, but they make the product too big to finish and too fragile to trust.

| Remove | Why | Action |
|---|---|---|
| **Surge Shield** | Changes how a client's live system behaves. A testing tool must never alter the thing it measures. | `rm -rf perfproof/surge/` |
| **AI Fix Lab** | Writing code into a working bench is the riskiest thing in the plan, and it is not testing. | `rm -rf perfproof/fixlab/` |
| **USL maths + server sizing** | Produced `750 app cores` for a 264-user system — wrong by 3,600×. Extrapolating production hardware from a stage run is shaky even when the maths is right. | Delete `capacity/usl.py`, `capacity/planner.py`, and the `PerfProof Capacity Plan` / `Capacity Transaction` DocTypes |
| **8 of the 13 analysers** | Hook cost, lock collision, repeated work, row multiplier, naming series, queue drain, print breakdown, app health all need code inside the target. Over a web API they report zeros. | Move to `perfproof/analysis/parked/` with a README saying they need an in-site agent |
| **DeployTrace standalone** | Deployment checking, not testing. Two of its checks are genuinely needed before a test. | Keep only those two inside Preflight. Delete its screens, notifications and ticket search |
| **AI Scenario Builder** | Can invent DocTypes that don't exist. Session recording does the same job reliably. | Park it. Use the form + recording import |
| **Run queue / dispatcher** | Only matters when several people test several sites at once. | One run at a time, enforced with a Redis lock. Delete the queue DocTypes |
| **Distributed runners** | One machine produces several thousand users — enough for almost any real ERP. | One runner |

**Keep the 5 analysers that work over HTTP:** response-time percentiles, error rate, throughput, role speed difference, breaking point + first resource to saturate.

## B3. Repairs — do these second

### R1 · The safety check is backwards *(most important)*

It currently blocks site names containing `prod`, `live`, `.erpnext.com`. That is a **banned-word list**, so a production site called `books.acme.in` passes it and gets load-tested. One such accident ends the product.

**Invert it:** a site is testable only when someone has explicitly marked it as a test site *and* ticked a confirmation. Anything unknown is refused. Code in D1.

### R2 · A rate conversion is wrong by 3,600×

Transactions **per hour** were used as if they were **per second**.

```python
rate_per_second = transactions_per_hour / 3600.0     # the missing line
```

Most of that code is being deleted, but the same mistake must not reappear in preflight estimates. **Every rate calculation gets a unit test with a known input and expected output.**

### R3 · The dashboard shows invented numbers

It was built to match pictures, so it displays `erp-stage.acme.local`, `Frappe v15.42`, `450 users`, and app names that do not exist on this bench. **Delete every hardcoded value.** A screen with no data yet shows an empty state, never fake data.

### R4 · The demo app has 4 of 9 problems planted

`slowlab` is the fixture that proves the scanner works. Present: query-in-loop, wildcard hook, commit-in-loop, minute-scheduler. **Missing:**

5. An unindexed Link custom field used as a report filter
6. A Query Report with no mandatory date filter
7. A print format with three nested Jinja loops
8. A Server Script querying Item Price once per row
9. A synchronous Webhook on submit with a long timeout

Add all five, then keep a **planted-versus-found table** as the standing acceptance evidence.

### R5 · `bench serve` is being used instead of `bench start`

`bench serve` runs only the web process — the scheduler, background workers and live updates never start. **Always `bench start`.**

---

# PART C — ARCHITECTURE

## C1. The one idea to understand

Testing a Frappe system needs answers from two different places:

```
SOURCE    tells you WHAT to test
          (the app's code — on this bench, or cloned from git)

TARGET    is WHERE the test traffic goes
          (a running site, with a URL and a login)
```

On your own machine these are the same place. For a client's stage server, clone their code from git and point at their stage URL. **You need both** — a URL alone gives shallow tests; a repo alone has nothing to run against.

## C2. Three connection modes

| Mode | Source | Target | Use when |
|---|---|---|---|
| **A — Local** | this bench's `apps/` | this bench's site | Building; your own projects |
| **B — Remote + Git** | git clone of the client's app | client's stage URL | **Client work.** Nothing installed on their server |
| **C — Remote only** | none | client's stage URL | Quick check with no repo access |

**Credentials:** Frappe API key + secret, never a username and password. On the target: *User → API Access → Generate Keys*. Create a dedicated user, e.g. `perfproof@client.com`.

```
Authorization: token <api_key>:<api_secret>
```

## C3. What each mode can do — show this as a badge on every screen

| Capability | A | B | C |
|---|:---:|:---:|:---:|
| DocTypes, fields, child tables | ✅ | ✅ | ✅ |
| Custom Fields, Property Setters | ✅ | ✅ | ✅ |
| Server Scripts, Client Scripts | ✅ | ✅ | ✅ |
| Notifications, Webhooks, Workflows | ✅ | ✅ | ✅ |
| Reports and their queries | ✅ | ✅ | ✅ |
| Custom app Python source | ✅ | ✅ | ❌ |
| Static code rules | ✅ | ✅ | ❌ |
| `hooks.py` doc_events | ✅ | ✅ | ❌ |
| Payload blueprints | ✅ | ✅ | ✅ |
| Preflight checks | ✅ | ✅ | ⚠ disk asked, not read |
| Load testing | ✅ | ✅ | ✅ |
| Configuration audit | ✅ | ✅ | ✅ |

**Never hide a missing feature.** Grey it out with the reason.

## C4. Versions

> **The app runs on v16. The sites it tests can be v13 to v16.** Separating these is what makes version support easy.

Because PerfProof talks to a target over its web API instead of being installed on it, it never has to run on an old version. Frappe's REST API and settings tables behave the same from v13 to v16.

| Layer | Versions | How |
|---|---|---|
| PerfProof itself | v16 only | Your bench |
| Sites it tests | v13 – v16 | Web API |
| The differences | v13 – v16 | `perfproof/compat/` — one small file per version |

**Stable across v13–v16** (the backbone of the product):
```
/api/method/frappe.auth.get_logged_user
/api/method/frappe.client.get_list      (doctype, fields, filters, limit_page_length)
/api/method/frappe.client.get_count
/api/resource/<DocType>                 (GET, POST, PUT, DELETE)
/api/method/frappe.desk.form.load.getdoctype
```
Readable metadata: `DocType`, `DocField`, `Custom Field`, `Property Setter`, `Server Script`, `Client Script`, `Notification`, `Webhook`, `Workflow`, `Report`, `Print Format`, `Scheduled Job Type`, `Installed Application`, `Role`, `User Permission`.

**Three rules:**
1. Never assume a field exists on a target. Check the version map; if unsure, read one record with `fields=["*"]` and cache the keys on the Connection.
2. If a check cannot run on that version, record it in the results. **Never skip silently; never report a zero as if measured.**
3. All version-specific code lives in `compat/` and nowhere else.

**Known differences:** v16 can use Chrome instead of wkhtmltopdf for PDFs · v13 does not record scheduled-job duration · v14 reached end of life Jan 2026 but can still be analysed.

Declare in `pyproject.toml`:
```toml
[tool.bench.frappe-dependencies]
frappe = ">=16.0.0,<17.0.0"
```

## C5. The shape of the system

```
┌──────────────────────────────────────────────────────────┐
│  PERFPROOF  (one app, v16, on your bench)                │
│  CONNECT → ANALYSE → PREFLIGHT → TEST → REPORT           │
│                      AUDIT (separate, read-only)         │
│  ────────────────────────────────────────────────────    │
│  SAFETY   (every entry point calls it, fails closed)     │
│  COMPAT   (v13 / v14 / v15 / v16 adapters)               │
└───────────────────────┬──────────────────────────────────┘
                        │
      ┌─────────────────┼──────────────────┐
      ▼                 ▼                  ▼
 ┌─────────┐      ┌───────────┐     ┌───────────┐
 │ SOURCE  │      │  TARGET   │◀────│  RUNNER   │
 │ bench   │      │ v13..v16  │     │ (Locust)  │
 │ or git  │      │   site    │     │           │
 └─────────┘      └───────────┘     └───────────┘
```

---

# PART D — SAFETY

Every other module calls this. Build it first.

## D1. The test-site gate — a confirm-list, fails closed

```python
# perfproof/safety/guard.py
import frappe
from frappe import _

ALLOWED_ENVIRONMENTS = ("Local", "Stage", "Pre-Production")


class PerfProofBlocked(frappe.ValidationError):
    pass


def assert_target_is_testable(connection_name: str) -> None:
    """First call in every test and audit entry point. Fails closed."""
    conn = frappe.get_doc("PerfProof Connection", connection_name)

    if conn.environment_type not in ALLOWED_ENVIRONMENTS:
        frappe.throw(
            _("Testing is allowed only on Local, Stage or Pre-Production sites. "
              "This one is marked '{0}'.").format(conn.environment_type),
            PerfProofBlocked)

    if not conn.confirmed_test_site:
        frappe.throw(
            _("This site has not been confirmed as a test site. Open the "
              "connection and tick the confirmation. Never do this for a live system."),
            PerfProofBlocked)

    if conn.mode == "Local" and frappe.conf.get("perfproof_mode") != "stage":
        frappe.throw(
            _('Set perfproof_mode = "stage" in site_config.json on this site first.'),
            PerfProofBlocked)

    settings = frappe.get_single("PerfProof Settings")
    url = (conn.site_url or "").lower()
    for host in (h.strip().lower() for h in (settings.production_hosts or "").splitlines()):
        if host and host in url:
            frappe.throw(
                _("This URL matches a registered production host ({0}). Blocked.").format(host),
                PerfProofBlocked)
```

**Read-only analysis may run anywhere** (metadata only). Tests and audits may not. Say so in the UI.

## D2. Permission to test

For any site you do not own, an **active `PerfProof Authorisation`** must exist — signed document attached, today inside its valid dates — before a test or audit runs. Sites you own still need a record naming your own company; it keeps one clean trail.

```python
def assert_authorised(connection_name: str) -> None:
    auth = frappe.db.get_value(
        "PerfProof Authorisation",
        {"connection": connection_name, "status": "Active"},
        ["name", "valid_from", "valid_to"], as_dict=True)
    if not auth:
        frappe.throw(_("No signed authorisation on file for this site. Testing is blocked."),
                     PerfProofBlocked)
    today = frappe.utils.nowdate()
    if not (str(auth.valid_from) <= today <= str(auth.valid_to)):
        frappe.throw(_("The authorisation for this site is outside its valid dates."),
                     PerfProofBlocked)
```

## D3. During every test

| Guarantee | How |
|---|---|
| Emails and SMS held back | `mute_emails` for the run (Mode A) or a test user with no notification roles; every held message counted and shown |
| External services faked | Outbound HTTP from test traffic goes through an allow-list; tax portal, e-way bill and payment endpoints return canned replies |
| Test data removed | Every created document recorded in `PerfProof Created Doc` with a sequence; cleanup cancels then deletes in reverse order |
| Real numbering untouched | Test documents use `PP-SO-.#####` etc. |

Plus hard caps on users and duration, an always-visible Stop button, and auto-stop when error rate or p95 crosses the limit.

---

# PART E — PREFLIGHT

**This is the most important feature in the product.** It is what stops a test producing confident nonsense.

## E1. How it works

When someone asks for *"100 users each creating a sales order"*, nine checks run before anything starts.

```python
# perfproof/preflight/base.py
from dataclasses import dataclass, field

READY, WARNING, BLOCKER = "ready", "warning", "blocker"


@dataclass
class CheckResult:
    check_id: str          # "users"
    title: str             # "Do the users exist?"
    status: str            # READY | WARNING | BLOCKER
    headline: str          # "12 of 100 Sales Users exist"
    message: str           # the plain-English paragraph
    detail: dict = field(default_factory=dict)    # the numbers behind it
    actions: list = field(default_factory=list)   # [{"label":..., "action":..., "params":{...}}]
```

Each check is one file in `perfproof/preflight/`, exposing `run(connection, plan) -> CheckResult`.

| Result | Meaning | Effect |
|---|---|---|
| ✅ **Ready** | Fine | Continue |
| ⚠️ **Warning** | Will run, but results may mislead | Operator must tick to continue |
| ❌ **Blocker** | Cannot run | Run button stays disabled |

## E2. The nine checks

### 1 · `reachable.py` — Can we reach the site?
URL responds, login works, version detected.
> ❌ *"Can't sign in to stage.acme.com. The API key may have been switched off. Ask the client to generate new keys under User → API Access."*

### 2 · `test_site.py` — Is this a test site?
Calls `assert_target_is_testable`.
> ❌ *"This site has not been confirmed as a test site. Open the connection and tick the confirmation. Never do this for a live system."*

### 3 · `users.py` — Do the users exist?
Count enabled users holding each role the plan needs.
> ⚠️ *"You asked for 100 Sales Users. This site has 12.*
> *PerfProof can create 88 test users (deleted afterwards), or you can test with 12."*
> `[Create test users] [Test with 12] [Cancel]`

Auto-created users are **cloned from a real user of that role**, so permissions match reality.

### 4 · `master_data.py` — Is there enough data to work with?
A Sales Order needs Customers, Items with prices, a Warehouse, a Company, a Fiscal Year.
> ❌ *"Orders need Items with a selling price. This site has 3. The test needs at least 20 so users aren't all picking the same one."*

> ⚠️ *"8 Customers for 100 users. Everyone will reuse the same few records, which makes the system look slower than it is — they queue on the same rows. Results will be marked 'narrow data'."*

### 5 · `storage.py` — Is there room?

```python
GL_DOCTYPES  = {"Sales Invoice", "Purchase Invoice", "Payment Entry", "Journal Entry"}
SLE_DOCTYPES = {"Delivery Note", "Stock Entry", "Purchase Receipt", "Stock Reconciliation"}


def estimate_run_bytes(plan) -> int:
    """Rough, deliberately conservative. Calibrate against a real run and adjust."""
    per_round = 0
    for step in plan.steps:
        rows = (step.child_rows_min + step.child_rows_max) / 2
        doc = 2048 + rows * 1536                      # parent + child rows
        if step.ref_doctype in GL_DOCTYPES:
            doc += 5120                               # accounting entries
        if step.ref_doctype in SLE_DOCTYPES:
            doc += rows * 512                         # stock ledger entries
        per_round += doc
    total = per_round * plan.users * max(plan.rounds, 1)
    return int(total * 1.3)                           # indexes, versions, logs
```

Mode A reads free space with `shutil.disk_usage`. Modes B and C **ask the operator once** and store it on the Connection — a Frappe site does not report its own disk over the API. Never invent the figure.

> ❌ *"Not enough room on the stage server.*
> *You asked for: 100,000 users × 1 order = 100,000 orders*
> *That needs: about 6 GB of documents and accounting entries*
> *Server has free: 940 MB*
>
> *What you can do:*
> *• Test 2,000 users instead (about 120 MB) — enough to find the breaking point*
> *• Ask the client to free space or extend the disk*
> *• Run a browsing-and-reports test, which creates nothing"*

### 6 · `capacity.py` — Can this machine generate that much load?

```python
import os

def estimate_max_virtual_users(think_time_avg_sec: float) -> int:
    """A core sustains roughly 70 HTTP client requests/sec in Locust.
    A user who pauses T seconds between steps makes 1/T requests/sec."""
    cores = os.cpu_count() or 2
    requests_per_user = 1.0 / max(think_time_avg_sec, 1.0)
    return int(cores * 70 / requests_per_user)
```
*(4 cores, 14-second pauses → about 3,900 users.)*

> ❌ *"This machine has 4 cores, so it can simulate about 4,000 users. You asked for 100,000.*
> *Worth knowing: a system with 100,000 named users usually has 2,000–5,000 working at the same moment. That's the number that matters — test that instead."*

**This message does real work.** Named users and simultaneous users are different numbers, and almost everyone conflates them.

### 7 · `dry_run.py` — Does the test actually work?
One user, each step, once, for real. **This catches more real problems than the other eight combined** — a test where every request silently fails validation looks like it passed.
> ❌ *"Step 2 (Create Sales Order) failed: 'Delivery Date is required'.*
> *That field is mandatory on this site but the test doesn't fill it."*
> `[Add a value] [Use today + 7 days]`

### 8 · `code_fresh.py` — Is the code what you think it is?
Current commit vs expected; pending migrations.
> ⚠️ *"Stage has 3 database changes that haven't been applied (fields on Sales Order). Results may not match the finished code. Run `bench migrate` on stage first."*

### 9 · `safety_nets.py` — Are the guards on?
Emails held, external services faked, cleanup ready, test numbering set.
> ❌ *"Email sending is still active on this site. The test would send real emails to real customers. Fix this before running."*

## E3. What the operator sees

```
Preflight — "Month-end rush" on Acme Stage

✅  Site reachable             stage.acme.com · Frappe v15.42
✅  Confirmed test site        marked Stage, confirmed 12 Oct
⚠️  Users                      12 of 100 Sales Users exist
✅  Master data                240 Items · 86 Customers · 3 Warehouses
❌  Storage                    needs ~180 MB, 94 MB free
✅  Load capacity              4 cores → up to 4,000 users
✅  Dry run                    all 4 steps completed
⚠️  Code freshness             3 pending database changes
✅  Safety nets                email held · payments faked · cleanup ready

   1 blocker must be cleared before this test can run.
   [Show me what to do]   [Adjust the test]   [Cancel]
```

Each line expands to the full message with its buttons. **Blockers cannot be bypassed.** Warnings need an explicit tick.

---

# PART F — CONNECT

## F1. The probe — what "Test Connection" does

```
1. GET frappe.auth.get_logged_user           credentials valid?
2. GET frappe.client.get_list → Installed Application    version + apps
3. GET frappe.client.get_count → DocType     metadata readable?
4. Mode A: local_bench_path has apps/ and sites/
   Mode B: git ls-remote with the token      repo reachable?
5. Load the compat adapter for the detected version
6. Run the production checks → write available_capabilities
7. Save status, version, apps, field-map cache
```

## F2. Git clone rules

- `subprocess` with an **argument list**. Never `shell=True`, never string interpolation
- The token never appears in a log, an error message, or the UI
- Shallow clone (`--depth 1`)
- Clone into the site's private files, never `/tmp`

```python
def _run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        frappe.throw(_redact_tokens(result.stderr))
    return result.stdout
```

## F3. REST client

Paging (`limit_page_length=500`, `limit_start`), 100 ms pause between pages, retry with backoff on 5xx, clear errors on 401/403/404/timeout. **Never hammer a client's stage.**

---

# PART G — ANALYSE

## G1. The API catalogue

| Source | How found | Modes |
|---|---|---|
| DocType CRUD | `/api/resource/<DocType>` per non-single, non-child DocType | A B C |
| Whitelisted methods | `ast` scan for `@frappe.whitelist()` | A B |
| Guest-reachable methods | same scan, flagged separately | A B |
| Overridden methods | `override_whitelisted_methods` in `hooks.py` | A B |
| Reports + filters | `tabReport` | A B C |
| Print formats | `tabPrint Format` | A B C |
| Mapper methods | `ast` scan for `get_mapped_doc` | A B |
| Portal routes | `www/` + `tabWebsite Route` | A B C |

## G2. Payload blueprints — the thing JMeter cannot do

```json
{
  "doctype": "Sales Order",
  "naming": {"series": "SAL-ORD-.YYYY.-"},
  "mandatory": [
    {"fieldname": "customer", "fieldtype": "Link", "options": "Customer",
     "resolution": "pick_existing"},
    {"fieldname": "transaction_date", "resolution": "today"},
    {"fieldname": "delivery_date", "resolution": "today+7"}
  ],
  "child_tables": [
    {"fieldname": "items", "doctype": "Sales Order Item",
     "mandatory": [
       {"fieldname": "item_code", "resolution": "pick_existing"},
       {"fieldname": "qty", "resolution": "random:1-10"},
       {"fieldname": "rate", "resolution": "from_price_list"}
     ],
     "rows_min": 1, "rows_max": 50}
  ],
  "depends_on_setup": ["Company", "Fiscal Year", "Price List", "Warehouse"],
  "blockers": []
}
```

**Resolution strategies:** `pick_existing` (sample a real pool, spread by Zipf) · `today` / `today+N` · `random:min-max` · `from_default` · `from_price_list` · `fixed` (first valid Select option) · `ask_user`.

> **The rule that keeps results honest:** when a mandatory field resolves to `ask_user`, mark the endpoint **"Needs 1 value"** and ask. **Never guess, never skip.** A request that fails validation measures nothing, and a suite full of silent failures looks like it passed.

## G3. Static code rules (Modes A and B) — extend the existing scanner

| Rule | Severity | Pattern |
|---|---|---|
| PP-PY-001 | High | `get_doc` / `get_value` / `get_all` / `db.sql` inside a loop |
| PP-PY-002 | Critical | `frappe.db.commit()` inside a loop or doc event |
| PP-PY-003 | High | `get_all` on a transactional DocType with no filters and no limit |
| PP-PY-004 | Critical | `frappe.db.sql` built by string formatting |
| PP-PY-005 | High | outbound HTTP or email inside `validate` / `on_submit` |
| PP-PY-006 | Medium | `doc.save()` inside a loop in a doc event |
| PP-CFG-001 | High | guest-reachable whitelisted method that reads or writes data |
| PP-CFG-002 | High | `ignore_permissions=True` in a user-facing method |
| PP-HK-001 | High | `doc_events` registered on `"*"` in a non-core app |

Every finding carries a **recommendation** — what to do, not only what is wrong.

---

# PART H — THE TEST

## H1. What the operator sets

| Setting | Means |
|---|---|
| **Users** | How many people working at the same time |
| **Build up over** | Seconds from 0 to full, so it isn't an instant spike |
| **Rounds** | Times each user repeats the flow (0 = until the duration ends) |
| **Run for** | Total time; whichever limit comes first stops it |
| **Pause between steps** | What a real person takes — 8–20 seconds is realistic for ERP |
| **Step up in stages** | e.g. 10 → 50 → 100 → 200, to find exactly where it breaks |

## H2. What PerfProof handles automatically

These are the things that make people abandon JMeter:

Logging in and holding the session · CSRF tokens · filling every mandatory field correctly from the DocType · spreading across different items and customers · carrying the new document number into the next step · deleting everything afterwards.

## H3. Three features that make results trustworthy

**Carrying values forward (extractors).** Create a Sales Order, get `SAL-ORD-0042` back, use it for the Delivery Note. Without this nothing chains, and a chained flow is the only realistic test.

```json
{"variable_name": "so_name", "source": "body", "type": "json_path",
 "expression": "$.data.name", "default": "NOT_FOUND", "scope": "virtual_user"}
```
Referenced later as `{{so_name}}` in a path, payload or parameter. Types: `json_path`, `regex`, `header`, `cookie`.

**Checking the answer, not just the response.** A request can return 200 while the body carries a validation error. Without checking, that counts as success and the whole report is fiction. Types: `status_code`, `body_contains`, `body_not_contains`, `json_path_exists`, `max_duration_ms`. **Failed checks are counted separately from failed requests.**

**Recording a real session.** Open the site with browser developer tools recording, do the flow by hand once, export the `.har` file, upload it. PerfProof filters the noise (assets, heartbeat, `frappe.realtime`), keeps the real API calls, and builds a draft test — steps in order, pauses from the real gaps, and **extractors inferred automatically** where a document name from one response appears in a later payload. Works identically for local and remote targets, with no proxy or certificate setup.

This answers *"what should I even test?"* in five minutes.

## H4. One run at a time

Two tests against the same site at once produce two sets of meaningless numbers. Hold a Redis lock keyed on the connection for the duration of a run. A second attempt gets:
> *"A test is already running on this site (started 4 minutes ago). Wait for it to finish, or stop it first."*

---

# PART I — RESULTS AND REPORT

## I1. What is measured

Only what can honestly be seen from outside:

| Measure | Tells you |
|---|---|
| Response time: median, 90th, 95th, 99th | How slow it feels, including for the unlucky few |
| Requests per second | How much work it gets through |
| Error rate | How often it fails |
| Failed checks | How often it "succeeds" but is wrong |
| **Safe limit** | Most users where speed and errors stayed acceptable |
| **Breaking point** | Where it stopped coping |
| **What ran out first** | CPU, memory, database connections, or queue backlog |
| Role difference | Whether real users are slower than an administrator |

Defaults: reads under 1 s, writes under 2 s, PDFs under 3 s, errors under 1%.

## I2. The report

```
GO-LIVE READINESS — Acme Industries
Test: Month-end rush · 31 Oct 2026 · stage.acme.com

   VERDICT:  Ready, with conditions

   Holds comfortably:  240 users at the same time
   Starts struggling:  310 users
   What gave way:      database connections

   You asked for 200 at peak, so there is room.

   Before go-live:
   1. Raise database connections from 150 to 300   (owner: infra, by 5 Nov)
   2. Add a date filter to the Dispatch Register report — 48s under load

   Tested against: commit a3f9c1e · Frappe v15.42 · 240 items, 86 customers
   Prepared by: ______________   Accepted by: ______________
```

Verdicts: **Ready** · **Ready, with conditions** · **Not ready** — each listing its reasons. Exports to PDF.

---

# PART J — CONFIGURATION AUDIT

Separate, read-only, no load. Reports what differs from Frappe's own recommendations.

| Area | Reviews |
|---|---|
| Access | DocTypes with no permission rules; guest-reachable methods that read or write; roles with unexpectedly broad access |
| Sessions and login | expiry, attempt limits, two-factor availability vs defaults |
| Transport | HTTPS in use, security response headers present |
| Deployment hygiene | developer mode left on, `server_script_enabled` state, apps behind their supported release |
| Data exposure | fields visible through list APIs on sensitive DocTypes, portal routes exposing records |

Each finding says what to change and links to the Frappe documentation. **It only reads** — it sends no crafted traffic and attempts nothing.

---

# PART K — DATA MODEL

## K1. New DocTypes

**PerfProof Connection**
`connection_name` · `mode` (Local / Remote + Git / Remote Only) · `environment_type` (Local / Stage / Pre-Production / Production) · `site_url` · `api_key` · `api_secret` (Password) · `verify_ssl` (Check, default 1) · `confirmed_test_site` (Check) · `git_repo_url` · `git_branch` · `git_token` (Password) · `local_bench_path` · `source_path` · `detected_frappe_version` · `detected_apps` (Small Text, JSON) · `field_map_cache` (Long Text, JSON) · `available_capabilities` (Small Text, JSON) · `free_disk_mb` (Int, operator-entered for remote) · `connection_status` (Not Tested / Connected / Failed / Blocked) · `last_tested_on`

**PerfProof Authorisation**
`connection` · `client_legal_name` · `authorised_by_name` · `authorised_by_designation` · `authorised_by_email` · `authorisation_document` (Attach, **required**) · `scope_description` · `valid_from` · `valid_to` · `allowed_test_types` (Table MultiSelect) · `status` (Draft / Active / Expired / Revoked)

**PerfProof Preflight**
`test_plan` · `connection` · `run_on` · `overall` (Ready / Has Warnings / Blocked) · `blocker_count` · `warning_count` · `items` (Table)

**PerfProof Preflight Item** (child)
`check_id` · `title` · `status` (Ready / Warning / Blocker) · `headline` · `message` (Small Text) · `detail_json` (Code) · `actions_json` (Code) · `acknowledged` (Check)

**PerfProof Extractor** (child of Flow Step)
`variable_name` · `source` (body / header / cookie) · `type` (json_path / regex) · `expression` · `default_value` · `scope` (virtual_user / global)

**PerfProof Assertion** (child of Flow Step)
`assertion_type` (status_code / body_contains / body_not_contains / json_path_exists / max_duration_ms) · `expected`

**PerfProof API Endpoint**
`analysis` · `method_path` · `http_method` · `source_type` · `app` · `file_path` · `line_no` · `allow_guest` (Check) · `required_params` (Code) · `is_mapper` (Check)

**PerfProof Payload Blueprint**
`analysis` · `ref_doctype` · `blueprint_json` (Code) · `needs_user_input` (Check) · `blockers` (Small Text)

**PerfProof Request Log** (hidden, sampled)
`run` · `step_key` · `status_code` · `duration_ms` · `assertion_result` · `error_message`

## K2. Extend existing

| DocType | Add |
|---|---|
| **PerfProof Settings** | `production_hosts` (Small Text) · `max_users` · `max_duration_minutes` · `max_error_rate_pct` · `sla_read_ms` · `sla_write_ms` · `sla_pdf_ms` |
| **PerfProof Scenario** → Test Plan | `connection` (Link) · `users` · `ramp_up_sec` · `rounds` · `duration_sec` · `run_mode` (Stepped / Constant / Spike) · `steps_users` · `variables` (Code) |
| **PerfProof Flow Step** | `transaction_name` · `run_once` (Check) · `condition` · `extractors` (Table) · `assertions` (Table) |
| **PerfProof Run Stage** | `p90_ms` · `min_ms` · `max_ms` · `assertion_failures` |
| **PerfProof Finding** | `category` (Performance / Configuration) · `recommendation` (Small Text) |

## K3. Delete

`PerfProof Fix` · `PerfProof Capacity Plan` · `PerfProof Capacity Transaction` · run-queue DocTypes

## K4. Keep unchanged

`PerfProof Environment` · `PerfProof Runner` · `PerfProof Test User` · `PerfProof Created Doc` · `PerfProof Flow` · `PerfProof Run` · `PerfProof Scan` + `Scan Item` · `PerfProof Module Risk` · `PerfProof Readiness Report`

**Stat tables** stay hidden, `track_changes = 0`, indexed on `(run, stage_no)`, written with `frappe.db.bulk_insert` at drain — never row by row during a run.

---

# PART L — API LAYER

Everything the dashboard calls lives in `perfproof/api/dashboard.py`. Every method checks roles and strips source code and file paths for viewers.

```
connect:    list_connections · save_connection · test_connection · clone_source
analyse:    run_analysis · get_analysis · get_catalogue · get_blueprints · get_findings
plan:       list_plans · save_plan · build_plan_from_har · validate_plan
preflight:  run_preflight · get_preflight · apply_preflight_action · acknowledge_warning
run:        start_run · stop_run · get_run · get_live_stats · get_request_log
report:     generate_report · get_report
audit:      run_audit · get_audit
admin:      get_settings · save_settings · list_authorisations · save_authorisation
```

Return plain dicts and lists, never Document objects. Keep response shapes stable — the frontend binds to field names.

**Roles:** `PerfProof Manager` (everything) · `PerfProof Developer` (run tests, see code and findings) · `PerfProof Viewer` (reports only — **no code, no file paths, enforced server-side**).

---

# PART M — FRONTEND

Vue 3 + Vite inside the same app at `frontend/`, built to `perfproof/public/frontend/`, served by `www/perfproof.py` at `/perfproof`.

```js
// vite.config.js
build:  { outDir: '../perfproof/public/frontend', emptyOutDir: true }
server: { port: 8080,
          proxy: { '^/(app|api|assets|files)': {
            target: 'http://pp.localhost:8004', ws: true, changeOrigin: true } } }
```
```json
// package.json
"build": "vite build --base=/assets/perfproof/frontend/"
```

**Two things that cost a day each if missed:**
- `--base=/assets/perfproof/frontend/` — without it the page loads and every script 404s
- `website_route_rules` in `hooks.py` mapping `/perfproof/<path:app_path>` → `perfproof` — without it, refreshing on a sub-page 404s

```python
# perfproof/www/perfproof.py
import frappe
no_cache = 1

def get_context(context):
    if frappe.session.user == "Guest":
        frappe.throw("Please log in", frappe.PermissionError)
    roles = frappe.get_roles()
    if not any(r.startswith("PerfProof") for r in roles):
        frappe.throw("Not permitted", frappe.PermissionError)
    context.boot = {
        "csrf_token": frappe.sessions.get_csrf_token(),
        "user": frappe.session.user,
        "roles": roles,
        "can_see_code": bool({"PerfProof Manager", "PerfProof Developer"} & set(roles)),
    }
    return context
```

All data flows through `src/api.js` — **the only file that talks to the server.**

## Screens

| # | Screen | Shows |
|---|---|---|
| 1 | **Connections** | Add a site, test it, detected version, what's possible in this mode |
| 2 | **Analysis** | DocTypes, APIs, custom code findings, what each document needs |
| 3 | **Test Plans** | Users, build-up, rounds, duration, steps — or upload a recording |
| 4 | **Preflight** | The nine-line checklist, plain messages, action buttons |
| 5 | **Run** | Live numbers, chart, per-step table, Stop |
| 6 | **Results** | Percentiles, safe limit, breaking point, what ran out |
| 7 | **Report** | The one-page verdict, exportable |
| 8 | **Audit** | Configuration findings with recommendations |
| 9 | **Settings** | Test-site list, limits, authorisations |

---

# PART N — ENVIRONMENT

```bash
sudo service mariadb start
sudo service redis-server start
cd ~/perfproof-bench
bench start                 # NEVER bench serve
```

`sites/pp.localhost/site_config.json`:
```json
{ "perfproof_mode": "stage", "developer_mode": 1 }
```

Open `http://pp.localhost:8004/perfproof` — **use the hostname, never `127.0.0.1`**; Frappe picks the site by hostname.

**Daily commands**

| Command | When |
|---|---|
| `bench start` | Start everything (keep the terminal open) |
| `bench --site pp.localhost migrate` | After a DocType changes |
| `bench build` | After anything visual changes |
| `bench --site pp.localhost clear-cache` | When a change doesn't appear |
| `bench --site pp.localhost run-tests --app perfproof` | Tests |
| `cd frontend && yarn build` | After Vue changes |

**Three errors you will see**

| Symptom | Cause | Fix |
|---|---|---|
| `Redis ... Connection refused` | `bench start` not running | Start it first |
| `watch.1 stopped` kills everything | Node is not 24 | `nvm use 24 && bench setup requirements --node` |
| Browser: "Not Found, 127.0.0.1 does not exist" | Site picked by hostname | Use `pp.localhost` |

---

# PART O — BUILD ORDER

| Step | Work | Done when |
|---|---|---|
| **1 · Clean up** | All removals in B2 | `git status` shows them gone; dashboard shows empty states, not fiction |
| **2 · Repairs** | R1 safety inversion · R2 rate conversion · R4 complete `slowlab` | An unconfirmed site is refused by name; unit test passes; **9 of 9** planted problems found |
| **3 · Connect** | `compat/` · Connection DocType · REST client · probe · git clone · local source · Connections screen | Paste a stage URL and key → correct version and app list, for both a v15 and a v16 site |
| **4 · Preflight** | All nine checks · Preflight DocTypes · checklist screen | Ask for 100 users on a site with 12 → right warning, working buttons. Ask for 100,000 → clear blocker with alternatives |
| **5 · Analyse** | Catalogue · blueprints · extended scanner rules · Analysis screen | A generated Sales Order payload actually saves on the target |
| **6 · Test** | Plan fields · extractors · assertions · HAR import · run lock · Run screen | 50-user order-to-cash runs; the delivery note uses the order number; a deliberately wrong assertion shows as a **failed check**, not a failed request |
| **7 · Results & report** | Percentiles · safe limit · breaking point · verdict page | Three sample runs give the right verdict |
| **8 · Audit** | Configuration review · Audit screen | Findings with recommendations on a deliberately misconfigured site |

> **The rule for every screen:** done means you can see it working with **real data from a real site**. A screen built to match a picture looks finished and is not.

---

# PART P — AGENTS.md

Save at the repo root.

```markdown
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
```

---

# PART Q — PROMPTS, ONE AT A TIME

**Step 1 — Clean up**
```
Read docs/PerfProof_FINAL.md Part B.
The perfproof app already exists — do not recreate it.
Remove everything listed in B2: perfproof/surge/, perfproof/fixlab/,
capacity/usl.py, capacity/planner.py, the capacity and run-queue DocTypes, the
DeployTrace standalone screens, and every hardcoded sample value in frontend/src.
Move the 8 analysers named in B2 to perfproof/analysis/parked/ with a README
saying they need an in-site agent.
List what you will delete and wait for my go-ahead.
```

**Step 2 — Repairs**
```
Read Part B3 and Part D1. Fix in this order:
R1 rewrite safety/guard.py exactly as in D1 — a site is testable only when its
   environment type is Local, Stage or Pre-Production AND confirmed_test_site is
   ticked. Anything unknown is refused. Add a test proving that.
R2 add the per-hour to per-second conversion wherever a rate is calculated,
   with a unit test using a known input and expected output.
R4 add the five missing patterns to apps/slowlab listed in B3, then run the
   scanner and give me a planted-versus-found table.
```

**Step 3 — Connect**
```
Read Parts C and F. Build:
- perfproof/compat/ with v13, v14, v15, v16 and the field map
- the PerfProof Connection DocType with the fields in K1
- perfproof/connect/: client.py (paging, retry, clear errors), probe.py,
  git_source.py (argument-list subprocess, token never logged, --depth 1),
  local_source.py
- api/dashboard.py: list_connections, save_connection, test_connection,
  clone_source — never returning api_secret or git_token
Then the Connections screen in Vue showing real detected version and apps.
List the files first.
```

**Step 4 — Preflight**
```
Read Part E carefully — this is the most important feature in the product.
Build perfproof/preflight/ with one file per check, the CheckResult shape in E1,
the PerfProof Preflight and Preflight Item DocTypes from K1, and the checklist
screen in E3.
Every check returns Ready, Warning or Blocker with a plain-English message and
concrete actions, in the exact tone of the examples in E2.
Include estimate_run_bytes and estimate_max_virtual_users exactly as written.
Blockers disable the run button. Warnings need an explicit tick.
Test: ask for 100 users on a site with 12 users, and ask for 100,000 users.
List the files first.
```

**Step 5 — Analyse**
```
Read Part G. Build the API catalogue, payload blueprints with every resolution
strategy, and extend the existing scanner with the rules in G3. Route every
target read through the compat adapter.
A mandatory field with no strategy is marked "Needs 1 value", never guessed.
Then the Analysis screen. List files first.
```

**Step 6 — Test**
```
Read Part H. Add to the existing load engine: the Test Plan fields in K2,
PerfProof Extractor and PerfProof Assertion child tables, HAR import producing a
draft plan with inferred extractors, the one-run-per-connection Redis lock, and
PerfProof Request Log.
Then the Test Plans and Run screens. List files first.
```

**Step 7 — Results and report**
```
Read Part I. Add p90/min/max and assertion failures to Run Stage, compute the
safe limit, breaking point and first resource to saturate, and build the
readiness report with the three verdicts and PDF export.
Then the Results and Report screens. List files first.
```

**Step 8 — Audit**
```
Read Part J. Build the read-only configuration review writing PerfProof Finding
rows with category = Configuration and a recommendation on each, plus the Audit
screen. It only reads — no crafted traffic. List files first.
```

---

# PART R — LATER, NOT NOW

| Later | Needs |
|---|---|
| Hook cost, SQL fingerprints, lock collisions | A small agent installed inside the target, one file per version |
| AI fix suggestions | Findings with file and line, plus a verification harness |
| **Migration safety diff (v14→v15→v16)** | The static analysis engine, pointed at version deltas |
| Customization manifest | The metadata reader, output as a client document |

Of these, the **migration safety diff** is worth doing next: it reuses the analysis engine, needs no load testing, and solves a problem every partner faces on every upgrade.

