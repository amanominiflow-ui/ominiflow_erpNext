"""
Ominiflow Notification Log DocType
==================================
Audit log recording every WhatsApp notification dispatched to OminiFlow,
including request payloads, response message IDs, timestamps, and error states.
"""

from typing import Dict, Any

try:
    import frappe
    from frappe.model.document import Document
except ImportError:
    frappe = None
    Document = object


class OminiflowNotificationLog(Document):
    pass


@frappe.whitelist()
def resend_notification(log_name: str) -> Dict[str, Any]:
    """Whitelisted method to retry/resend a notification from the log view."""
    if not frappe:
        return {"success": False, "message": "Frappe not available"}

    log = frappe.get_doc("Ominiflow Notification Log", log_name)
    from ominiflow_connector.api.events import dispatch_notification_job
    
    # Locate active mapping
    mappings = frappe.get_all(
        "Ominiflow Template Mapping",
        filters={
            "reference_doctype": log.document_type,
            "template_name": log.template_name,
            "enabled": 1,
        },
        limit=1,
    )
    if not mappings:
        return {"success": False, "message": "No active template mapping found for this document type."}

    result = dispatch_notification_job(
        doctype=log.document_type,
        docname=log.document_name,
        trigger_event=log.trigger_event or "manual_retry",
        mapping_name=mappings[0].name,
    )
    return result
