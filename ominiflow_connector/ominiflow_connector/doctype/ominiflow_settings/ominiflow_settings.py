"""
Ominiflow Settings DocType
==========================
Single DocType storing connection credentials, defaults, and feature toggles.
"""

from typing import Dict, Any

try:
    import frappe
    from frappe.model.document import Document
except ImportError:
    frappe = None
    Document = object

from ominiflow_connector.api.client import OminiflowClient


class OminiflowSettings(Document):
    def validate(self):
        """Validate base URL and settings before saving."""
        if self.base_url:
            self.base_url = self.base_url.rstrip("/")


@frappe.whitelist()
def test_connection() -> Dict[str, Any]:
    """Whitelisted RPC to test OminiFlow connection from the Settings form."""
    if not frappe:
        return {"success": False, "message": "Frappe not available"}
    
    settings = frappe.get_single("Ominiflow Settings")
    api_token = settings.get_password("api_token")
    client = OminiflowClient(
        base_url=settings.get("base_url"),
        api_token=api_token,
        company_id=settings.get("company_id"),
    )
    result = client.test_connection()
    
    # Update connection status in single doc
    status_text = "Connected" if result.get("success") else "Failed"
    frappe.db.set_single_value("Ominiflow Settings", "connection_status", status_text)
    
    return result


@frappe.whitelist()
def sync_templates() -> Dict[str, Any]:
    """Whitelisted RPC to fetch approved templates from OminiFlow backend."""
    if not frappe:
        return {"success": False, "templates": []}

    settings = frappe.get_single("Ominiflow Settings")
    api_token = settings.get_password("api_token")
    client = OminiflowClient(
        base_url=settings.get("base_url"),
        api_token=api_token,
        company_id=settings.get("company_id"),
    )
    templates = client.get_templates()
    return {
        "success": True,
        "count": len(templates),
        "templates": templates,
    }
