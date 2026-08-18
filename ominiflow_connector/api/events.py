"""
OminiFlow ERPNext Event Handlers & Background Workers
=====================================================
Handles document hooks (Sales Invoice, Sales Order, etc.), renders template
variables, prevents duplicate sends, generates PDF attachments, and dispatches
WhatsApp notifications asynchronously via Frappe background jobs.
"""

import json
import re
from typing import Optional, Dict, Any, List, Tuple

try:
    import frappe
    from frappe.utils import cstr, flt, formatdate, format_currency
except ImportError:
    frappe = None

from ominiflow_connector.api.client import OminiflowClient


def on_sales_invoice_submit(doc, method: Optional[str] = "on_submit") -> None:
    """
    Hook listener for Sales Invoice submit event (MVP).
    """
    process_doc_trigger(doc, "on_submit")


def on_sales_order_submit(doc, method: Optional[str] = "on_submit") -> None:
    """Hook listener for Sales Order submit event."""
    process_doc_trigger(doc, "on_submit")


def on_delivery_note_submit(doc, method: Optional[str] = "on_submit") -> None:
    """Hook listener for Delivery Note submit event."""
    process_doc_trigger(doc, "on_submit")


def on_payment_entry_submit(doc, method: Optional[str] = "on_submit") -> None:
    """Hook listener for Payment Entry submit event."""
    process_doc_trigger(doc, "on_submit")


def on_quotation_submit(doc, method: Optional[str] = "on_submit") -> None:
    """Hook listener for Quotation submit event."""
    process_doc_trigger(doc, "on_submit")


def on_lead_create(doc, method: Optional[str] = "after_insert") -> None:
    """Hook listener for Lead creation event."""
    process_doc_trigger(doc, "after_insert")


def process_doc_trigger(doc, trigger_event: str = "on_submit") -> None:
    """
    Core entry point for evaluating if a document event triggers an OminiFlow notification.
    Enqueues the job asynchronously so ERPNext transactions are never blocked.
    """
    if not frappe:
        return

    # Check global settings
    settings = frappe.get_single("Ominiflow Settings")
    if not settings.get("enabled"):
        return

    # Check if doc specific toggle is enabled in settings
    if doc.doctype == "Sales Invoice" and not settings.get("sales_invoice_enabled"):
        return
    elif doc.doctype == "Sales Order" and not settings.get("sales_order_enabled"):
        return
    elif doc.doctype == "Delivery Note" and not settings.get("delivery_note_enabled"):
        return
    elif doc.doctype == "Payment Entry" and not settings.get("payment_entry_enabled"):
        return
    elif doc.doctype == "Quotation" and not settings.get("quotation_enabled"):
        return
    elif doc.doctype == "Lead" and not settings.get("lead_enabled"):
        return

    # Find active template mappings for this DocType and event
    mappings = frappe.get_all(
        "Ominiflow Template Mapping",
        filters={
            "enabled": 1,
            "reference_doctype": doc.doctype,
            "trigger_event": trigger_event,
        },
        fields=["name", "template_name", "template_language"],
    )

    if not mappings:
        return

    for mapping in mappings:
        # Check duplicate send protection
        if settings.get("prevent_duplicates", 1):
            already_sent = frappe.db.exists(
                "Ominiflow Notification Log",
                {
                    "document_type": doc.doctype,
                    "document_name": doc.name,
                    "trigger_event": trigger_event,
                    "template_name": mapping.template_name,
                    "status": "Success",
                },
            )
            if already_sent:
                # Skip duplicate notification
                continue

        # Enqueue background job
        is_test = getattr(frappe.flags, "in_test", False)
        frappe.enqueue(
            "ominiflow_connector.api.events.dispatch_notification_job",
            queue="default",
            doctype=doc.doctype,
            docname=doc.name,
            trigger_event=trigger_event,
            mapping_name=mapping.name,
            now=is_test,
        )


def dispatch_notification_job(
    doctype: str,
    docname: str,
    trigger_event: str,
    mapping_name: str,
) -> Dict[str, Any]:
    """
    Background worker that builds template payload, renders PDF if configured,
    and sends the notification via OminiFlow REST API.
    """
    if not frappe:
        return {"success": False, "error": "Frappe framework not loaded"}

    settings = frappe.get_single("Ominiflow Settings")
    if not settings.get("enabled"):
        return {"success": False, "error": "OminiFlow integration is disabled"}

    try:
        doc = frappe.get_doc(doctype, docname)
        mapping = frappe.get_doc("Ominiflow Template Mapping", mapping_name)
    except Exception as e:
        frappe.log_error(f"Failed to load doc or mapping for OminiFlow: {str(e)}", "OminiFlow Connector")
        return {"success": False, "error": str(e)}

    # Resolve recipient phone number
    recipient_phone = resolve_recipient_phone(doc, mapping, settings)
    if not recipient_phone:
        error_msg = f"Could not find valid recipient phone number for {doctype} {docname}"
        create_notification_log(
            doctype=doctype,
            docname=docname,
            trigger_event=trigger_event,
            mapping=mapping,
            phone="",
            status="Failed",
            error=error_msg,
        )
        return {"success": False, "error": error_msg}

    # Build template variables & components
    body_parameters, var_error = build_template_parameters(doc, mapping)
    if var_error:
        create_notification_log(
            doctype=doctype,
            docname=docname,
            trigger_event=trigger_event,
            mapping=mapping,
            phone=recipient_phone,
            status="Failed",
            error=var_error,
        )
        return {"success": False, "error": var_error}

    components = []
    if body_parameters:
        components.append({
            "type": "body",
            "parameters": body_parameters,
        })

    # Render PDF attachment if configured
    pdf_bytes = None
    pdf_filename = None
    should_attach_pdf = (
        mapping.get("attach_document_print")
        or (doctype == "Sales Invoice" and settings.get("attach_invoice_pdf"))
    )

    if should_attach_pdf:
        try:
            print_format = mapping.get("print_format") or settings.get("invoice_print_format")
            pdf_bytes = frappe.get_print(
                doctype=doctype,
                name=docname,
                print_format=print_format,
                as_pdf=True,
                letterhead=mapping.get("letter_head"),
            )
            pdf_filename = f"{docname.replace('/', '_')}.pdf"
        except Exception as e:
            frappe.log_error(f"Failed to generate PDF print for {docname}: {str(e)}", "OminiFlow Connector")

    # Initialize client and dispatch
    client = OminiflowClient()
    result = client.send_template_message(
        phone=recipient_phone,
        template_name=mapping.template_name,
        template_language=mapping.template_language or "en",
        components=components,
        header_media_bytes=pdf_bytes,
        header_filename=pdf_filename,
    )

    # Record notification log
    status = "Success" if result.get("success") else "Failed"
    create_notification_log(
        doctype=doctype,
        docname=docname,
        trigger_event=trigger_event,
        mapping=mapping,
        phone=recipient_phone,
        status=status,
        message_id=result.get("message_id"),
        wamid=result.get("message_wamid"),
        error=result.get("error"),
        payload=result.get("payload"),
        response=result.get("response"),
    )

    return result


def resolve_recipient_phone(doc, mapping, settings) -> str:
    """
    Intelligently extracts recipient phone from document, contact, customer, or lead.
    """
    phone = None
    
    # 1. Custom field defined in mapping
    custom_field = mapping.get("recipient_phone_field")
    if custom_field and doc.get(custom_field):
        phone = doc.get(custom_field)

    # 2. Settings field name
    if not phone and settings.get("phone_field") and doc.get(settings.get("phone_field")):
        phone = doc.get(settings.get("phone_field"))

    # 3. Standard ERPNext fields on doc
    if not phone:
        for field in ["contact_mobile", "mobile_no", "phone", "contact_phone", "whatsapp_no", "cell_number"]:
            if doc.get(field):
                phone = doc.get(field)
                break

    # 4. Lookup from Contact link if doc has contact_person
    if not phone and frappe and doc.get("contact_person"):
        phone = frappe.db.get_value("Contact", doc.contact_person, "mobile_no") or frappe.db.get_value("Contact", doc.contact_person, "phone")

    # 5. Lookup from Customer if doc has customer
    if not phone and frappe and doc.get("customer"):
        customer_mobile = frappe.db.get_value("Customer", doc.customer, "mobile_no")
        if customer_mobile:
            phone = customer_mobile
        else:
            # Check customer primary contact
            primary_contact = frappe.db.get_value("Customer", doc.customer, "customer_primary_contact")
            if primary_contact:
                phone = frappe.db.get_value("Contact", primary_contact, "mobile_no") or frappe.db.get_value("Contact", primary_contact, "phone")

    # 6. Lookup from Lead if doc has lead
    if not phone and frappe and doc.get("lead"):
        phone = frappe.db.get_value("Lead", doc.lead, "mobile_no") or frappe.db.get_value("Lead", doc.lead, "phone")

    default_country_code = settings.get("default_country_code") or "+91"
    return OminiflowClient.normalize_phone(str(phone or ""), default_country_code=default_country_code)


def build_template_parameters(doc, mapping) -> Tuple[List[Dict[str, str]], Optional[str]]:
    """
    Renders variables defined in the mapping into WhatsApp template body parameters.
    """
    if not mapping.get("variables"):
        return [], None

    parameters = []
    # Sort variables by placeholder number (e.g. {{1}}, {{2}}, {{3}})
    def get_var_index(item):
        m = re.search(r"\d+", str(item.get("placeholder", "0")))
        return int(m.group(0)) if m else 0

    sorted_vars = sorted(mapping.get("variables", []), key=get_var_index)

    for item in sorted_vars:
        source_type = item.get("source_type", "Document Field")
        val = ""

        if source_type == "Document Field":
            field_name = item.get("field_name")
            if field_name:
                raw_val = doc.get(field_name)
                # Pretty format common ERPNext types
                if isinstance(raw_val, (int, float)):
                    if "total" in field_name or "amount" in field_name or "rate" in field_name:
                        val = format_currency(raw_val, doc.get("currency") or "INR") if frappe else str(raw_val)
                    else:
                        val = str(raw_val)
                elif hasattr(raw_val, "strftime"):
                    val = formatdate(raw_val) if frappe else str(raw_val)
                else:
                    val = cstr(raw_val) if frappe else str(raw_val or "")
        elif source_type == "Static Value":
            val = str(item.get("static_value") or "")
        elif source_type == "Jinja Expression":
            expr = item.get("jinja_expression") or ""
            if frappe and expr:
                try:
                    val = frappe.render_template(expr, {"doc": doc, "frappe": frappe})
                except Exception as e:
                    return [], f"Jinja evaluation error for placeholder {item.get('placeholder')}: {str(e)}"
            else:
                val = expr

        # WhatsApp parameters cannot be empty string
        val_cleaned = str(val).strip() if val is not None else ""
        if not val_cleaned:
            val_cleaned = "-"

        parameters.append({
            "type": "text",
            "text": val_cleaned,
        })

    return parameters, None


def create_notification_log(
    doctype: str,
    docname: str,
    trigger_event: str,
    mapping,
    phone: str,
    status: str,
    message_id: Optional[Any] = None,
    wamid: Optional[str] = None,
    error: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    response: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Inserts a record in Ominiflow Notification Log for tracking & auditing.
    """
    if not frappe:
        return

    try:
        # Sanitize payload to ensure sensitive secrets are never logged
        safe_payload = None
        if payload:
            clean_p = dict(payload)
            for sensitive_key in ["token", "api_token", "password", "secret", "authorization"]:
                if sensitive_key in clean_p:
                    clean_p[sensitive_key] = "***"
            safe_payload = json.dumps(clean_p, indent=2)

        safe_response = json.dumps(response, indent=2) if response else None

        log = frappe.get_doc({
            "doctype": "Ominiflow Notification Log",
            "document_type": doctype,
            "document_name": docname,
            "recipient_phone": phone,
            "template_name": mapping.get("template_name") if mapping else "",
            "template_language": mapping.get("template_language") if mapping else "en",
            "trigger_event": trigger_event,
            "status": status,
            "response_message_id": str(message_id) if message_id else "",
            "response_wamid": str(wamid) if wamid else "",
            "error_message": str(error or ""),
            "payload_sent": safe_payload or "",
            "response_received": safe_response or "",
        })
        log.insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(f"Failed to create OminiFlow Notification Log: {str(e)}", "OminiFlow Connector")
