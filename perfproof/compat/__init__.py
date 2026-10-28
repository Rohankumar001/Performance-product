import frappe


def get_frappe_major_version() -> int:
    """Return Frappe major version as an integer (14, 15, 16, etc.)."""
    version_str = getattr(frappe, "__version__", "16.0.0")
    try:
        return int(version_str.split(".")[0])
    except (ValueError, IndexError):
        return 16

