frappe.ui.form.on('Ominiflow Settings', {
    refresh: function(frm) {
        // Add custom action button in form toolbar
        frm.add_custom_button(__('Test Connection'), function() {
            frm.trigger('test_connection_btn');
        }, __('Actions'));

        frm.add_custom_button(__('Sync Templates'), function() {
            frm.trigger('sync_templates_btn');
        }, __('Actions'));
    },

    test_connection_btn: function(frm) {
        frappe.call({
            method: 'ominiflow_connector.ominiflow_connector.doctype.ominiflow_settings.ominiflow_settings.test_connection',
            freeze: true,
            freeze_message: __('Testing connection to OminiFlow...'),
            callback: function(r) {
                if (r.message && r.message.success) {
                    frappe.msgprint({
                        title: __('Connection Successful'),
                        indicator: 'green',
                        message: r.message.message
                    });
                    frm.set_value('connection_status', 'Connected');
                } else {
                    frappe.msgprint({
                        title: __('Connection Failed'),
                        indicator: 'red',
                        message: (r.message && r.message.message) || __('Failed to connect to OminiFlow.')
                    });
                    frm.set_value('connection_status', 'Failed');
                }
                frm.save();
            }
        });
    },

    sync_templates_btn: function(frm) {
        frappe.call({
            method: 'ominiflow_connector.ominiflow_connector.doctype.ominiflow_settings.ominiflow_settings.sync_templates',
            freeze: true,
            freeze_message: __('Fetching approved templates from OminiFlow...'),
            callback: function(r) {
                if (r.message && r.message.success) {
                    const templates = r.message.templates || [];
                    if (templates.length === 0) {
                        frappe.msgprint(__('No approved WhatsApp templates found in your OminiFlow account.'));
                    } else {
                        let msg = `<b>${__('Found {0} approved templates', [templates.length])}:</b><br><br>`;
                        msg += '<ul style="max-height: 250px; overflow-y: auto;">';
                        templates.forEach(t => {
                            msg += `<li><b>${t.name}</b> (${t.language || 'en'}) - <i>${t.category || 'MARKETING'}</i></li>`;
                        });
                        msg += '</ul>';
                        frappe.msgprint({
                            title: __('OminiFlow Templates'),
                            indicator: 'blue',
                            message: msg
                        });
                    }
                } else {
                    frappe.msgprint({
                        title: __('Error'),
                        indicator: 'red',
                        message: __('Failed to fetch templates. Please test connection first.')
                    });
                }
            }
        });
    }
});
