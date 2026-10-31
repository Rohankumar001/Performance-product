"""Automatic Code Analysis and API Discovery Catalogue for Frappe and ERPNext."""

from typing import Any, Dict, List
import frappe


class APIDiscoveryEngine:
    """Discovers available DocTypes, REST endpoints, and whitelisted methods."""

    def __init__(self, connection_name: str = "Local Bench (pp.localhost)"):
        self.connection_name = connection_name

    def discover_all(self) -> Dict[str, Any]:
        """Run complete discovery of DocTypes and APIs."""
        doctypes = self.discover_doctypes()
        endpoints = self.discover_rest_endpoints()
        dependencies = self.discover_business_dependencies()

        return {
            "doctypes_count": len(doctypes),
            "endpoints_count": len(endpoints),
            "doctypes": doctypes,
            "endpoints": endpoints,
            "dependencies": dependencies,
        }

    def discover_doctypes(self) -> List[Dict[str, Any]]:
        """List major standard and custom DocTypes across installed apps."""
        results = []
        target_doctypes = [
            "Sales Order", "Purchase Order", "Sales Invoice", "Purchase Invoice",
            "Customer", "Supplier", "Item", "Stock Entry", "Quotation", "Payment Entry",
            "Delivery Note", "User", "Role", "Custom Field", "Server Script"
        ]

        for dt in target_doctypes:
            if frappe.db.exists("DocType", dt):
                meta = frappe.get_meta(dt)
                mandatory = [f.fieldname for f in meta.fields if f.reqd]
                results.append({
                    "name": dt,
                    "module": meta.module,
                    "is_submittable": bool(meta.is_submittable),
                    "is_custom": bool(meta.custom),
                    "mandatory_fields": mandatory[:6],
                    "rest_endpoint": f"/api/resource/{dt}",
                    "supported_methods": ["GET", "POST", "PUT", "DELETE"] if not meta.issingle else ["GET", "PUT"],
                })

        return results

    def discover_rest_endpoints(self) -> List[Dict[str, Any]]:
        """List key whitelisted API methods for ERPNext and Frappe."""
        return [
            {
                "name": "frappe.auth.get_logged_user",
                "method": "GET",
                "endpoint": "/api/method/frappe.auth.get_logged_user",
                "category": "Authentication",
                "description": "Returns current session user",
            },
            {
                "name": "frappe.client.get_list",
                "method": "GET",
                "endpoint": "/api/method/frappe.client.get_list",
                "category": "Data Query",
                "description": "Query documents with filters and pagination",
            },
            {
                "name": "frappe.client.insert",
                "method": "POST",
                "endpoint": "/api/method/frappe.client.insert",
                "category": "CRUD",
                "description": "Insert document with automatic validation",
            },
            {
                "name": "frappe.client.set_value",
                "method": "POST",
                "endpoint": "/api/method/frappe.client.set_value",
                "category": "CRUD",
                "description": "Update specific field values on a document",
            },
            {
                "name": "frappe.client.has_permission",
                "method": "GET",
                "endpoint": "/api/method/frappe.client.has_permission",
                "category": "Security",
                "description": "Check user role permissions on DocType",
            },
        ]

    def discover_business_dependencies(self) -> List[Dict[str, Any]]:
        """Identify execution sequences and document flow dependencies."""
        return [
            {
                "flow_name": "Order-to-Cash (O2C)",
                "sequence": ["Quotation", "Sales Order", "Delivery Note", "Sales Invoice", "Payment Entry"],
                "description": "Standard selling flow where Sales Invoice requires preceding Sales Order or Delivery Note.",
            },
            {
                "flow_name": "Procure-to-Pay (P2P)",
                "sequence": ["Purchase Order", "Purchase Receipt", "Purchase Invoice", "Payment Entry"],
                "description": "Standard buying flow where Purchase Invoice requires valid Supplier and Purchase Order.",
            },
        ]


@frappe.whitelist()
def get_api_catalogue(connection_name: str = "Local Bench (pp.localhost)"):
    """API endpoint to retrieve full DocType and API discovery catalogue."""
    engine = APIDiscoveryEngine(connection_name)
    return engine.discover_all()

