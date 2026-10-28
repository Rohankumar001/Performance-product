import os
import subprocess
import frappe
from frappe.utils import now_datetime


def create_stage_backup() -> str | None:
    """Trigger a site backup via bench command line and return backup path."""
    site = frappe.local.site
    try:
        from frappe.utils.backups import new_backup
        backup = new_backup(ignore_files=True)
        return backup.backup_path_db
    except Exception as e:
        frappe.log_error(title="Failed to create pre-run backup", message=str(e))
        return None

