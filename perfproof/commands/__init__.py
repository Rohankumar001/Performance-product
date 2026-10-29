import click
from frappe.commands import get_site, pass_context


@click.command("perfproof")
@click.argument(
    "action",
    type=click.Choice(
        [
            "preflight",
            "seed",
            "anonymise",
            "scan",
            "lock-monitor",
            "metrics",
            "drain",
            "cleanup",
            "deploytrace",
            "pipeline",
            "load-splitter",
        ]
    ),
)
@click.option("--run", help="PerfProof Run name")
@click.option("--profile", default="medium", help="Seed profile: small | medium | large")
@click.option("--target", default="http://pp.localhost:8004", help="Target Staging URL")
@click.option("--user", default="Administrator", help="Staging Administrator username")
@click.option("--pwd", default="admin", help="Staging Administrator password")
@click.option("--scenario", default="Simulate 100 concurrent users creating Sales Orders", help="Scenario description")
@click.option("--users", default=100, type=int, help="Concurrent virtual users")
@click.option("--duration", default=5, type=int, help="Duration in seconds")
@click.option("--interactive", is_flag=True, default=False, help="Run in interactive prompt mode")
@pass_context
def perfproof(context, action, run=None, profile="medium", target="http://pp.localhost:8004", user="Administrator", pwd="admin", scenario="Simulate 100 concurrent users creating Sales Orders", users=100, duration=5, interactive=False):
    """PerfProof CLI command dispatcher."""
    import frappe
    site = get_site(context)
    frappe.init(site=site)
    frappe.connect()
    try:
        from perfproof.commands.dispatch import dispatch
        dispatch(
            action,
            run=run,
            profile=profile,
            target=target,
            username=user,
            password=pwd,
            scenario=scenario,
            users=users,
            duration=duration,
            interactive=interactive,
        )
        frappe.db.commit()
    finally:
        frappe.destroy()


commands = [perfproof]
