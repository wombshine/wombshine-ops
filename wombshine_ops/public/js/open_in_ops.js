// "Open in ops app" on ERPNext forms that the ops app can make. A convenience only, not a guard.
(function () {
  const doctypes = ['Stock Entry', 'Purchase Receipt', 'Subcontracting Receipt', 'Delivery Note', 'Stock Reconciliation', 'Purchase Order', 'Subcontracting Order']
  doctypes.forEach((dt) => {
    frappe.ui.form.on(dt, {
      refresh(frm) {
        if (frm.is_new()) return
        frappe.call({ method: 'wombshine_ops.api.recent.job_for', args: { doctype: frm.doctype, name: frm.doc.name }, freeze: false }).then((r) => {
          if (r && r.message) frm.add_custom_button(__('Open in ops app'), () => { window.location.href = r.message.url })
        })
      },
    })
  })
})()
