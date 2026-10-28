import ast
import os
import frappe


class PythonASTScanner(ast.NodeVisitor):
    def __init__(self, file_path: str, app_name: str):
        self.file_path = file_path
        self.app_name = app_name
        self.findings = []
        self.loop_stack = []
        self.current_function = None

    def visit_FunctionDef(self, node):
        old_fn = self.current_function
        self.current_function = node.name
        self.generic_visit(node)
        self.current_function = old_fn

    def visit_AsyncFunctionDef(self, node):
        old_fn = self.current_function
        self.current_function = node.name
        self.generic_visit(node)
        self.current_function = old_fn

    def visit_For(self, node):
        self.loop_stack.append(node)
        self.generic_visit(node)
        self.loop_stack.pop()

    def visit_While(self, node):
        self.loop_stack.append(node)
        self.generic_visit(node)
        self.loop_stack.pop()

    def visit_Call(self, node):
        func_name = self._get_call_name(node.func)

        # Rule PP-PY-001: ORM / DB calls inside loops
        if self.loop_stack and func_name in {
            "frappe.get_doc",
            "frappe.get_value",
            "frappe.db.get_value",
            "frappe.get_all",
            "frappe.get_list",
            "frappe.db.sql",
        }:
            self.findings.append(
                {
                    "rule_id": "PP-PY-001",
                    "severity": "High",
                    "source_type": "App Python",
                    "app": self.app_name,
                    "file_path": self.file_path,
                    "line_no": node.lineno,
                    "message": f"Database call `{func_name}` inside a loop causes N+1 query bottlenecks under load.",
                    "suggested_test_action": "Batch fetch records with frappe.get_all before the loop.",
                }
            )

        # Rule PP-PY-002: frappe.db.commit() inside loops or doc events
        if func_name == "frappe.db.commit":
            if self.loop_stack or self.current_function in {
                "validate",
                "before_save",
                "on_submit",
                "on_cancel",
                "before_submit",
            }:
                self.findings.append(
                    {
                        "rule_id": "PP-PY-002",
                        "severity": "Critical",
                        "source_type": "App Python",
                        "app": self.app_name,
                        "file_path": self.file_path,
                        "line_no": node.lineno,
                        "message": "frappe.db.commit() called inside a loop or doc event breaks transaction atomicity and causes lock contention.",
                        "suggested_test_action": "Remove intermediate commits and allow Frappe to manage transaction boundaries.",
                    }
                )

        # Rule PP-PY-005: doc.save() / insert() inside a loop
        if self.loop_stack and (func_name.endswith(".save") or func_name.endswith(".insert")):
            self.findings.append(
                {
                    "rule_id": "PP-PY-005",
                    "severity": "High",
                    "source_type": "App Python",
                    "app": self.app_name,
                    "file_path": self.file_path,
                    "line_no": node.lineno,
                    "message": "Calling document save()/insert() inside a loop causes cascading hooks and long transactions.",
                    "suggested_test_action": "Batch process or bulk insert items.",
                }
            )

        # Rule PP-PY-006: frappe.db.sql with unparameterized string formatting
        if func_name == "frappe.db.sql" and node.args:
            first_arg = node.args[0]
            if isinstance(first_arg, ast.JoinedStr):  # f-string
                self.findings.append(
                    {
                        "rule_id": "PP-PY-006",
                        "severity": "Critical",
                        "source_type": "App Python",
                        "app": self.app_name,
                        "file_path": self.file_path,
                        "line_no": node.lineno,
                        "message": "frappe.db.sql query built using f-string interpolation. Risk of SQL injection and plan cache pollution.",
                        "suggested_test_action": "Use parameterized queries with %s placeholders.",
                    }
                )
            elif isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, (ast.Mod, ast.Add)):  # % or +
                self.findings.append(
                    {
                        "rule_id": "PP-PY-006",
                        "severity": "Critical",
                        "source_type": "App Python",
                        "app": self.app_name,
                        "file_path": self.file_path,
                        "line_no": node.lineno,
                        "message": "frappe.db.sql query constructed using string formatting or concatenation.",
                        "suggested_test_action": "Parameterize query using tuple or dictionary values.",
                    }
                )

        # Rule PP-PY-007: requests/external calls inside doc lifecycle methods
        if self.current_function in {"validate", "before_save", "on_submit", "before_submit"} and (
            func_name.startswith("requests.") or func_name.startswith("httpx.") or "urllib" in func_name
        ):
            self.findings.append(
                {
                    "rule_id": "PP-PY-007",
                    "severity": "High",
                    "source_type": "App Python",
                    "app": self.app_name,
                    "file_path": self.file_path,
                    "line_no": node.lineno,
                    "message": f"Synchronous external HTTP call `{func_name}` inside `{self.current_function}` holds database row locks while waiting on third-party network.",
                    "suggested_test_action": "Offload to background queue using frappe.enqueue(..., enqueue_after_commit=True).",
                }
            )

        # Rule PP-PY-009: frappe.enqueue without enqueue_after_commit=True
        if func_name == "frappe.enqueue":
            has_after_commit = any(
                kw.arg == "enqueue_after_commit"
                and (
                    (isinstance(kw.value, ast.Constant) and kw.value.value is True)
                    or (isinstance(kw.value, ast.Name) and kw.value.id == "True")
                )
                for kw in node.keywords
            )
            if not has_after_commit and self.current_function in {"validate", "on_submit", "on_update"}:
                self.findings.append(
                    {
                        "rule_id": "PP-PY-009",
                        "severity": "Medium",
                        "source_type": "App Python",
                        "app": self.app_name,
                        "file_path": self.file_path,
                        "line_no": node.lineno,
                        "message": "frappe.enqueue called from doc event without enqueue_after_commit=True may process before database commit completes.",
                        "suggested_test_action": "Pass enqueue_after_commit=True to frappe.enqueue.",
                    }
                )

        self.generic_visit(node)

    def _get_call_name(self, node) -> str:
        """Resolve call node name e.g. frappe.db.sql."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            val = self._get_call_name(node.value)
            return f"{val}.{node.attr}" if val else node.attr
        return ""


def scan_python_code(code: str, file_path: str, app_name: str) -> list[dict]:
    """Parse python code and return scan findings."""
    try:
        tree = ast.parse(code, filename=file_path)
        scanner = PythonASTScanner(file_path=file_path, app_name=app_name)
        scanner.visit(tree)
        return scanner.findings
    except SyntaxError:
        return []


def run_python_scan(apps: list[str] | None = None) -> list[dict]:
    """Scan custom app python source trees."""
    if not apps:
        installed = frappe.get_installed_apps()
        # Default: exclude standard apps, scan custom/marketplace apps
        core_apps = {"frappe", "erpnext", "hrms", "india_compliance"}
        apps = [a for a in installed if a not in core_apps]

    findings = []
    for app in apps:
        app_path = frappe.get_app_path(app)
        for root, _, files in os.walk(app_path):
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, app_path)
                    try:
                        with open(full_path, encoding="utf-8") as f:
                            code = f.read()
                        findings.extend(scan_python_code(code, f"{app}/{rel_path}", app))
                    except Exception:
                        continue
    return findings

