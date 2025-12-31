from __future__ import unicode_literals
import frappe
from frappe import _
from frappe.utils import nowdate, now_datetime, flt, cint, get_datetime, getdate
from typing import Dict, List, Any, Optional
import json
import os
import re

def normalize(text):
    return re.sub(r'\s+', ' ', text.lower().strip())

def bulk_attach_file(doc, method):
    
    ALLOWED_IMAGE_EXTENSIONS = (".jpg",".jpeg",".png",".webp",".gif")
    # Ignore folders
    if doc.is_folder:
        return

    # Normalize filename (without extension)
    filename = os.path.splitext(doc.file_name or "")[0]
    filename = normalize(filename)

    if not filename:
        return

	# ✅ Check if file is an image
    file_ext = os.path.splitext(doc.file_name or "")[1].lower()
    is_image = file_ext in ALLOWED_IMAGE_EXTENSIONS

    # ✅ Fetch SINGLE settings document
    try:
        config = frappe.get_single("Bulk Attachment Setting")
    except Exception:
        return

    target_doctype = config.target_doctype
    match_field = config.match_field
    attach_to_image = config.attached_to_image

    if not target_doctype or not match_field:
        return

    try:
        fields = ["name"]
        if attach_to_image:
            fields.append("image")

        records = frappe.db.get_all(
            target_doctype,
            filters={match_field: ["like", f"%{filename}%"]},
            fields=fields,
        )
    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            "Bulk Attachment: Invalid Doctype or Match Field",
        )
        return

    if not records:
        return

    meta = frappe.get_meta(target_doctype)
    has_image_field = bool(meta.get_field("image"))

    for record in records:
        try:
            # ✅ Always attach file
            frappe.db.set_value(
                "File",
                doc.name,
                {
                    "attached_to_doctype": target_doctype,
                    "attached_to_name": record.name,
                },
            )

            # ✅ Set image ONLY if checkbox is checked
            if (
                attach_to_image
				and is_image
                and has_image_field
                and not record.get("image")
            ):
                frappe.db.set_value(
                    target_doctype,
                    record.name,
                    "image",
                    doc.file_url,
                )

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                f"Bulk Attachment Failed → {target_doctype} : {record.name}",
            )

    frappe.db.commit()