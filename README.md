# OminiFlow ERPNext Connector (`ominiflow_connector`)

<p align="center">
  <img src="ominiflow_connector/public/images/ominiflow_logo.png" alt="OminiFlow Logo" width="220" />
</p>

Official Frappe / ERPNext integration app for **OminiFlow** — enabling automated WhatsApp notifications, template messages, interactive alerts, and PDF document attachments for ERPNext documents.

---

## 🏗 Architecture

```
ERPNext (Sales Invoice, Order, Delivery, Payment, Lead, Quotation)
  │
  ▼ Frappe Doc Events & Asynchronous Background Job (`frappe.enqueue`)
OminiFlow Connector (`ominiflow_connector`)
  ├── OminiFlow Settings (Base URL, API Token, Tenant Company ID, Toggles)
  ├── OminiFlow Template Mapping (DocType ↔ Template ↔ Variables {{1}}, {{2}} & PDF)
  └── OminiFlow Notification Log (Audit Trail, Message IDs, Delivery Status)
  │
  ▼ HTTPS REST API (Token / Bearer Auth)
Existing OminiFlow Backend (`/api/wpbox/sendtemplatemessage`, `/api/wpbox/getTemplates`)
  │
  ▼ Meta WhatsApp Cloud API / On-Premises
Customer WhatsApp
```

---

## 📦 Compatibility & Supported Versions

| Framework / App | Supported Versions | Notes |
|---|---|---|
| **Frappe Framework** | `v14.x`, `v15.x`, `v16.x` (develop) | Compatible with Frappe Cloud & standard Bench |
| **ERPNext** | `v14.x`, `v15.x`, `v16.x` (develop) | Required dependency (`required_apps = ["erpnext"]`) |
| **Python** | `>= 3.10` | Standard Frappe runtime |

---

## 🚀 Features (MVP & Core Modules)

1. **MVP: Sales Invoice Automated Notification**:
   - Automatically triggers approved WhatsApp template upon **Sales Invoice** submission.
   - Dynamic template body parameter interpolation (e.g. `{{1}}` → Customer Name, `{{2}}` → Invoice Number, `{{3}}` → Grand Total, `{{4}}` → Due Date).
   - Optional automatic PDF invoice generation & attachment (`frappe.get_print`).
2. **Post-MVP Standard DocTypes Supported**:
   - **Sales Order** (`on_submit`)
   - **Delivery Note** (`on_submit`)
   - **Payment Entry** (`on_submit`)
   - **Quotation** (`on_submit`)
   - **Lead** (`after_insert`)
3. **Asynchronous & Non-Blocking**:
   - All HTTP dispatches execute in background workers (`frappe.enqueue`), ensuring ERPNext document saves are instant and never blocked by network latency.
4. **Duplicate-Send Protection**:
   - Prevents sending duplicate WhatsApp messages if a document is re-saved or re-submitted.
5. **Auditing & Notification Log**:
   - Stores complete status (`Queued`, `Success`, `Failed`), WhatsApp `wamid`, OminiFlow message ID, sanitized payloads, and 1-click **Resend** button.
6. **Enterprise Security**:
   - API tokens are stored using Frappe's secure `Password` field encryption (`get_password`).
   - Sensitive tokens are stripped/redacted from all audit logs and exception traces.

---

## 📥 Installation

```bash
# 1. Get app into your Frappe bench
bench get-app https://github.com/CodecrispTech/ominiflow_erpNext.git

# 2. Install app on your target site
bench --site your-site.local install-app ominiflow_connector

# 3. Run migrations
bench --site your-site.local migrate
```

---

## ⚙️ Configuration

1. In ERPNext Desk, search for **Ominiflow Settings**.
2. Set:
   - **Enable OminiFlow Integration**: `[x]`
   - **OminiFlow Base URL**: `https://whatsapp.ominiflow.com` (or your OminiFlow server URL)
   - **API Token**: Your OminiFlow Sanctum Token or Developer API Key (`OMINI_...`)
   - **Tenant Company ID**: (Optional, only needed if your user owns multiple companies in OminiFlow)
3. Click **Test Connection** to verify credentials.
4. Go to **Ominiflow Template Mapping** to configure document-to-template variables.

---

## 🔍 Verified OminiFlow API Endpoints

The connector integrates strictly with verified OminiFlow backend endpoints:

| Endpoint | Method | Status | Purpose |
|---|---|---|---|
| `/api/wpbox/getTemplates` | `GET` | **VERIFIED** | Fetch approved WhatsApp templates and verify connection |
| `/api/wpbox/sendtemplatemessage` | `POST` | **VERIFIED** | Dispatch WhatsApp templates with body params and optional PDF upload |
| `/api/wpbox/sendmessage` | `POST` | **VERIFIED** | Send direct WhatsApp text/session messages |
| `/webhook/wpbox/receive/{token}` | `POST` | **VERIFIED** | Incoming WhatsApp webhook handler on OminiFlow |

---

## 🛡️ License

MIT License. Copyright (c) 2026 CodecrispTech / OminiFlow.
