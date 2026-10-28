import hashlib
import hmac
import json
import os
import random
from locust import HttpUser, LoadTestShape, between

# Read environment parameters passed by runner CLI
scenario_path = os.environ.get("PP_SCENARIO", "")
datapack_path = os.environ.get("PP_DATAPACK", "")
users_path = os.environ.get("PP_USERS", "")
run_id = os.environ.get("PP_RUN", "RUN-DEBUG")
token = os.environ.get("PP_TOKEN", "stage-secret-token")

SCN = json.load(open(scenario_path)) if scenario_path and os.path.exists(scenario_path) else {
    "title": "Default Test",
    "think_time_sec": [1, 3],
    "load_profile": {"type": "stepped", "steps_users": [10, 20], "stage_duration_sec": 30, "spawn_rate_per_sec": 2},
    "roles": [{"role_key": "sales", "label": "Sales User", "users_at_peak": 10, "flow": []}]
}

PACK = json.load(open(datapack_path)) if datapack_path and os.path.exists(datapack_path) else {}
CREDS = json.load(open(users_path)) if users_path and os.path.exists(users_path) else {}

SIG = hmac.new(token.encode(), run_id.encode(), hashlib.sha256).hexdigest()


def zipf_pick(pool, s=1.1):
    if not pool:
        return None
    weights = [1 / (i + 1) ** s for i in range(len(pool))]
    return random.choices(pool, weights=weights, k=1)[0]


class FrappeUser(HttpUser):
    abstract = True
    wait_time = between(SCN["think_time_sec"][0], SCN["think_time_sec"][1])
    role = None

    def on_start(self):
        role_key = self.role.get("role_key", "default") if self.role else "default"
        creds_pool = CREDS.get(role_key, [])
        cred = creds_pool.pop() if creds_pool else {"usr": "Administrator", "pwd": "admin"}

        self.client.headers.update({
            "X-PerfProof-Run": run_id,
            "X-PerfProof-Sig": SIG,
        })
        self.client.post("/api/method/login", json=cred, name="auth:login")
        self.flow_state = {}

    def savedocs(self, doc, action, step_key):
        self.client.headers["X-PerfProof-Step"] = step_key
        with self.client.post(
            "/api/method/frappe.desk.form.save.savedocs",
            data={"doc": json.dumps(doc), "action": action},
            name=f"{self.role['role_key']}:{step_key}:{action}",
            catch_response=True,
        ) as r:
            if r.status_code != 200:
                r.failure(r.text[:200])
                return None
            try:
                return r.json().get("docs", [{}])[0]
            except Exception:
                return None

    def list_view(self, doctype, step_key):
        self.client.headers["X-PerfProof-Step"] = step_key
        self.client.get(
            f"/api/method/frappe.desk.reportview.get?doctype={doctype}&limit=20",
            name=f"{self.role['role_key']}:{step_key}:list_view",
        )

    def print_pdf(self, doctype, docname, print_format, step_key):
        self.client.headers["X-PerfProof-Step"] = step_key
        self.client.get(
            f"/api/method/frappe.utils.print_format.download_pdf?doctype={doctype}&name={docname}&format={print_format}",
            name=f"{self.role['role_key']}:{step_key}:print_pdf",
        )


def make_user_class(role):
    def run_flow(self):
        for step in role.get("flow", []):
            action = step.get("action")
            step_key = step.get("step")
            doctype = step.get("doctype")

            if action == "list_view":
                self.list_view(doctype, step_key)
            elif action == "print_pdf":
                docname = self.flow_state.get("last_doc") or "DOC-001"
                self.print_pdf(doctype, docname, step.get("print_format", "Standard"), step_key)
            elif action == "save":
                doc = {
                    "doctype": doctype,
                    "company": PACK.get("company", "Test Company"),
                    "customer": zipf_pick(PACK.get("customers", [])) or "Customer 1",
                }
                res = self.savedocs(doc, "Save", step_key)
                if res:
                    self.flow_state["last_doc"] = res.get("name")
                    if step.get("submit"):
                        self.savedocs(res, "Submit", f"{step_key}:submit")

    return type(f"User_{role['role_key']}", (FrappeUser,), {
        "role": role,
        "weight": role.get("users_at_peak", 10),
        "tasks": [run_flow],
    })


for _r in SCN.get("roles", []):
    globals()[f"User_{_r['role_key']}"] = make_user_class(_r)


class SteppedShape(LoadTestShape):
    steps = SCN.get("load_profile", {}).get("steps_users", [10, 50, 100])
    hold = SCN.get("load_profile", {}).get("stage_duration_sec", 60)
    rate = SCN.get("load_profile", {}).get("spawn_rate_per_sec", 5.0)

    def tick(self):
        t = self.get_run_time()
        idx = int(t // self.hold)
        if idx >= len(self.steps):
            return None
        return self.steps[idx], self.rate

