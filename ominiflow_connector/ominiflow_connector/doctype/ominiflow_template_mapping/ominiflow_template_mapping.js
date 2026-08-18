frappe.ui.form.on('Ominiflow Template Mapping', {
    refresh: function(frm) {
        // Add a helper button to preview document fields
        if (frm.doc.reference_doctype) {
            frm.add_custom_button(__('Show DocType Fields'), function() {
                frappe.model.with_doctype(frm.doc.reference_doctype, function() {
                    const meta = frappe.get_meta(frm.doc.reference_doctype);
                    const fields = meta.fields
                        .filter(f => f.fieldname && f.label && !['Section Break', 'Column Break', 'Tab Break'].includes(f.fieldtype))
                        .map(f => `<li><code>${f.fieldname}</code> - ${f.label} (<i>${f.fieldtype}</i>)</li>`)
                        .join('');
                    frappe.msgprint({
                        title: __('Fields in {0}', [frm.doc.reference_doctype]),
                        indicator: 'blue',
                        message: `<ul style="max-height: 300px; overflow-y: auto;">${fields}</ul>`
                    });
                });
            }, __('Helpers'));
        }
    }
});
