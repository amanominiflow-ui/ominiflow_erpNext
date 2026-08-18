// Unit tests for Phone normalization, Parameter extraction, and Payload construction
const assert = require('assert');

console.log('=== RUNNING OMINIFLOW CONNECTOR LOGIC TESTS ===\n');

// 1. Phone Normalizer
function normalizePhone(phone, defaultCountryCode = "+91") {
    if (!phone) return "";
    let cleaned = String(phone).trim().replace(/[\s\-\(\)]/g, "");
    if (cleaned.startsWith("0") && cleaned.length === 11) {
        cleaned = cleaned.substring(1);
    }
    if (cleaned.startsWith("+")) {
        return cleaned;
    }
    if (defaultCountryCode && !cleaned.startsWith("+")) {
        const code = defaultCountryCode.startsWith("+") ? defaultCountryCode : `+${defaultCountryCode}`;
        if (cleaned.length === 10) {
            return `${code}${cleaned}`;
        }
    }
    return cleaned;
}

// Test Phone Normalization
assert.strictEqual(normalizePhone("9876543210"), "+919876543210");
assert.strictEqual(normalizePhone("09876543210"), "+919876543210");
assert.strictEqual(normalizePhone("+919876543210"), "+919876543210");
assert.strictEqual(normalizePhone("+1 (555) 234-5678"), "+15552345678");
assert.strictEqual(normalizePhone(""), "");
console.log('✅ PASS: Phone normalization tests passed.');

// 2. Parameter Extraction & Sorting
function buildTemplateParameters(doc, variables) {
    if (!variables || variables.length === 0) return [];
    
    // Sort variables by placeholder {{1}}, {{2}}
    const sorted = [...variables].sort((a, b) => {
        const numA = parseInt((a.placeholder.match(/\d+/) || [0])[0], 10);
        const numB = parseInt((b.placeholder.match(/\d+/) || [0])[0], 10);
        return numA - numB;
    });

    const params = [];
    for (const item of sorted) {
        let val = "";
        if (item.source_type === "Document Field") {
            val = doc[item.field_name] !== undefined ? String(doc[item.field_name]) : "";
        } else if (item.source_type === "Static Value") {
            val = item.static_value || "";
        }
        val = val.trim() || "-";
        params.push({ type: "text", text: val });
    }
    return params;
}

const mockDoc = {
    customer_name: "Acme Enterprises",
    grand_total: "12500.00",
    due_date: "2026-08-30"
};

const mockVariables = [
    { placeholder: "{{3}}", source_type: "Document Field", field_name: "due_date" },
    { placeholder: "{{1}}", source_type: "Document Field", field_name: "customer_name" },
    { placeholder: "{{2}}", source_type: "Document Field", field_name: "grand_total" },
];

const params = buildTemplateParameters(mockDoc, mockVariables);
assert.strictEqual(params.length, 3);
assert.strictEqual(params[0].text, "Acme Enterprises");
assert.strictEqual(params[1].text, "12500.00");
assert.strictEqual(params[2].text, "2026-08-30");
console.log('✅ PASS: Template parameter sorting and extraction tests passed.');

// 3. Payload Structure Check
const payload = {
    phone: normalizePhone("9876543210"),
    template_name: "sales_invoice_alert",
    template_language: "en",
    components: [
        {
            type: "body",
            parameters: params
        }
    ]
};

assert.strictEqual(payload.phone, "+919876543210");
assert.strictEqual(payload.template_name, "sales_invoice_alert");
assert.strictEqual(payload.components[0].parameters.length, 3);
console.log('✅ PASS: WhatsApp template message payload verified.');

// 4. Duplicate Send Prevention Check
const existingLogs = [
    { document_type: "Sales Invoice", document_name: "ACC-SINV-2026-00001", trigger_event: "on_submit", status: "Success" }
];

function isDuplicate(doctype, docname, event) {
    return existingLogs.some(log => log.document_type === doctype && log.document_name === docname && log.trigger_event === event && log.status === "Success");
}

assert.strictEqual(isDuplicate("Sales Invoice", "ACC-SINV-2026-00001", "on_submit"), true);
assert.strictEqual(isDuplicate("Sales Invoice", "ACC-SINV-2026-00002", "on_submit"), false);
console.log('✅ PASS: Duplicate send prevention logic verified.');

console.log('\n=== ALL LOGIC & UNIT TESTS PASSED (4/4) ===');
