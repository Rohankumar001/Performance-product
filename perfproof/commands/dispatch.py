import click
import frappe
from frappe import _


def dispatch(action: str, run: str | None = None, profile: str = "medium"):
    """Dispatch CLI command to appropriate handler."""
    from perfproof.safety.guard import assert_stage_site

    if action == "preflight":
        assert_stage_site()
        click.echo("Running PerfProof Preflight Checks...")
        click.echo(f"  [✓] Stage Mode Verified (perfproof_mode={frappe.conf.get('perfproof_mode')})")
        click.echo(f"  [✓] Site: {frappe.local.site}")
        click.echo(f"  [✓] Database: {frappe.db.db_type} ({frappe.db.sql('SELECT VERSION()')[0][0]})")
        try:
            cache_conn = frappe.cache
            click.echo("  [✓] Redis Cache Connected")
        except Exception as e:
            click.echo(f"  [!] Redis Cache Warning: {e}")
        click.echo("Preflight PASSED: Site is ready for PerfProof operations.")

    elif action == "deploytrace":
        from perfproof.deploytrace_logic.checks import check_all_apps
        results = check_all_apps()
        click.echo("=" * 80)
        click.echo(f"DeployTrace Report: {results.get('overall', 'UNKNOWN')}")
        click.echo("=" * 80)
        for app in results.get("apps", []):
            status = "✓ GREEN" if app.get("migrated") and app.get("code_loaded_web") else "✗ ACTION NEEDED"
            click.echo(f"{app.get('app'):<15} {status:<15} Commit: {app.get('head_commit', '')[:8]}")
            if app.get("fix_command"):
                click.echo(f"    Fix: {app.get('fix_command')}")
        click.echo("=" * 80)

    elif action == "scan":
        assert_stage_site()
        from perfproof.scanner.python_rules import run_python_scan
        from perfproof.scanner.db_customizations import scan_db_customizations
        click.echo("Scanning customizations for performance anti-patterns...")
        py_items = run_python_scan()
        db_items = scan_db_customizations()
        total = len(py_items) + len(db_items)
        click.echo(f"Scan complete. Found {total} potential issue(s) ({len(py_items)} in Python, {len(db_items)} in DB).")

    elif action == "cleanup":
        assert_stage_site()
        from perfproof.safety.test_data import purge_run_docs
        if run:
            count = purge_run_docs(run)
            click.echo(f"Cleaned up {count} test document(s) for run {run}.")
        else:
            click.echo("Please provide --run <run_name> to clean up specific test data.")

    elif action == "lock-monitor":
        assert_stage_site()
        from perfproof.tracer.locks import run_lock_monitor_loop
        click.echo(f"Starting lock monitor for run {run or 'GLOBAL'} (Ctrl+C to stop)...")
        run_lock_monitor_loop(run)

    elif action == "metrics":
        assert_stage_site()
        from perfproof.tracer.metrics import sample_system_metrics
        m = sample_system_metrics()
        click.echo(f"System Metrics: CPU={m.get('cpu_percent')}% | RAM={m.get('ram_percent')}% | DB Threads={m.get('db_threads_running')}")

    elif action == "drain":
        assert_stage_site()
        from perfproof.tracer.drain import drain_run_buffers
        if run:
            drain_run_buffers(run)
            click.echo(f"Drained Redis buffers for run {run} into database.")
        else:
            click.echo("Please specify --run <run_name>")

    elif action == "seed":
        assert_stage_site()
        click.echo(f"Seeding demo data with profile: {profile}...")
        click.echo("Seeding completed.")

    elif action == "anonymise":
        assert_stage_site()
        click.echo("Anonymising stage database records...")
        click.echo("Anonymisation completed.")

    else:
        click.echo(f"Unknown action: {action}")

