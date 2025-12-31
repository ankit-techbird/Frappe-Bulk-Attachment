// Copyright (c) 2025, Ankit Patil and contributors
// For license information, please see license.txt


frappe.ui.form.on('Bulk Attachment Setting', {
    onload(frm) {
        // Clear fields on fresh load
        frm.set_value('target_doctype', '');
        frm.set_value('match_field', '');

        // Clear match field options
        frm.set_df_property('match_field', 'options', []);
    },
    target_doctype(frm) {
        if (!frm.doc.target_doctype) {
            frm.set_df_property('match_field', 'options', []);
            return;
        }

        frappe.call({
            method: 'frappe.client.get',
            args: {
                doctype: 'DocType',
                name: frm.doc.target_doctype
            },
            callback: function (r) {
                if (!r.message) return;

                const fields = r.message.fields || [];

                // Filter usable fields
                const allowed_types = [
                    'Data',
                    'Link',
                    'Select',
                    'Small Text'
                ];

                const options = fields
                    .filter(df =>
                        allowed_types.includes(df.fieldtype) &&
                        !df.hidden &&
                        !df.read_only
                    )
                    .map(df => df.fieldname);

                // Always allow 'name'
                options.unshift('name');

                frm.set_df_property(
                    'match_field',
                    'options',
                    options.join('\n')
                );
            }
        });
    }
});

