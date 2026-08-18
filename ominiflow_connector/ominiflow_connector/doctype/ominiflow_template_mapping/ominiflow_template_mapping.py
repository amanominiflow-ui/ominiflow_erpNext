"""
Ominiflow Template Mapping DocType
==================================
Maps an ERPNext DocType (e.g. Sales Invoice) and Event (e.g. on_submit)
to an approved OminiFlow WhatsApp template with field placeholders and print format options.
"""

from typing import Dict, Any

try:
    import frappe
    from frappe.model.document import Document
except ImportError:
    frappe = None
    Document = object


class OminiflowTemplateMapping(Document):
    def validate(self):
        """Validate template mapping parameters before saving."""
        if not self.template_name:
            if frappe:
                frappe.throw(frappe._("WhatsApp Template Name is required"))
        self.template_name = self.template_name.strip()
        if self.template_language:
            self.template_language = self.template_language.strip()
