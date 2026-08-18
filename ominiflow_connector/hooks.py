app_name = "ominiflow_connector"
app_title = "OminiFlow ERPNext Connector"
app_publisher = "CodecrispTech / OminiFlow"
app_description = "Official OminiFlow WhatsApp notifications, templates, and messaging connector for ERPNext"
app_email = "support@ominiflow.com"
app_license = "MIT"
app_icon = "message-square"
app_color = "#008069"

# Requires ERPNext for Sales Invoice, Order, Delivery, Payment Entry, Lead, Quotation
required_apps = ["erpnext"]

# Document Events
doc_events = {
    "Sales Invoice": {
        "on_submit": "ominiflow_connector.api.events.on_sales_invoice_submit"
    },
    "Sales Order": {
        "on_submit": "ominiflow_connector.api.events.on_sales_order_submit"
    },
    "Delivery Note": {
        "on_submit": "ominiflow_connector.api.events.on_delivery_note_submit"
    },
    "Payment Entry": {
        "on_submit": "ominiflow_connector.api.events.on_payment_entry_submit"
    },
    "Quotation": {
        "on_submit": "ominiflow_connector.api.events.on_quotation_submit"
    },
    "Lead": {
        "after_insert": "ominiflow_connector.api.events.on_lead_create"
    }
}
