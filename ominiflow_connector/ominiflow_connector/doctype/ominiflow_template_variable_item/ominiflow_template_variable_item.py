"""
Ominiflow Template Variable Item DocType (Child Table)
======================================================
Stores variable mappings between template placeholders ({{1}}, {{2}})
and ERPNext document fields, static strings, or Jinja expressions.
"""

try:
    from frappe.model.document import Document
except ImportError:
    Document = object


class OminiflowTemplateVariableItem(Document):
    pass
