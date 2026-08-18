frappe.ui.form.on('Ominiflow Notification Log', {
    refresh: function(frm) {
        if (frm.doc.status === 'Failed') {
            frm.add_custom_button(__('Resend Notification'), function() {
                frappe.call({
                    method: 'ominiflow_connector.ominiflow_connector.doctype.ominiflow_notification_log.ominiflow_notification_log.resend_notification',
                    args: {
                        log_name: frm.doc.name
                    },
                    freeze: true,
                    freeze_message: __('Retrying notification...'),
                    callback: function(r) {
                        if (r.message && r.message.success) {
                            frappe.msgprint({
                                title: __('Success'),
                                indicator: 'green',
                                message: __('Notification resent successfully!')
                            });
                            frm.reload_doc();
                        } else {
                            frappe.msgprint({
                                title: __('Retry Failed'),
                                indicator: 'red',
                                message: (r.message && r.message.error) || __('Failed to resend.')
                            });
                        }
                    }
                });
            }).addClass('btn-primary');
        }
    }
});
