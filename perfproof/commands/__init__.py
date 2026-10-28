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
        ]
    ),
)
@click.option("--run", help="PerfProof Run name")
@click.option("--profile", default="medium", help="Seed profile: small | medium | large")
@pass_context
def perfproof(context, action, run=None, profile="medium"):
    """PerfProof CLI command dispatcher."""
    import frappe
    site = get_site(context)
    frappe.init(site=site)
    frappe.connect()
    try:
        from perfproof.commands.dispatch import dispatch
        dispatch(action, run=run, profile=profile)
        frappe.db.commit()
    finally:
        frappe.destroy()


commands = [perfproof]

