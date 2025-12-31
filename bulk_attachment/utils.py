from __future__ import unicode_literals
import frappe
import os
import re

ALLOWED_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif")

def normalize_filename(text: str) -> str:
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"[_\-]", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def is_image(file_name: str) -> bool:
    return os.path.splitext(file_name or "")[1].lower() in ALLOWED_IMAGE_EXTENSIONS

def file_already_attached(doc, doctype, name) -> bool:
    return frappe.db.exists(
        "File",
        {
            "file_url": doc.file_url,
            "attached_to_doctype": doctype,
            "attached_to_name": name,
        }
    )

def bulk_attach_file(doc, method=None):
    # Ignore folders
    if doc.is_folder:
        return

    # Skip if already attached
    if doc.attached_to_doctype and doc.attached_to_name:
        return

    # Load settings
    try:
        settings = frappe.get_single("Bulk Attachment Setting")
    except Exception:
        return

    
    if not settings.target_doctype or not settings.match_field:
        return


    filename = normalize_filename(
        os.path.splitext(doc.file_name or "")[0]
    )

    if not filename:
        return

    # Image check
    is_file_image = is_image(doc.file_name)

    # Prepare fields
    fields = ["name"]
    if settings.attach_to_image:
        fields.append("image")

    # Fetch matching records
    try:
        records = frappe.get_all(
            settings.target_doctype,
            filters={
                settings.match_field: ["like", f"%{filename}%"]
            },
            fields=fields,
        )
    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            "Bulk Attachment: Invalid Doctype / Match Field"
        )
        return

    if not records:
        return

    meta = frappe.get_meta(settings.target_doctype)
    has_image_field = meta.has_field("image")

    for record in records:
        try:
            # Prevent duplicate attachment (OPTIONAL)
            if settings.prevent_duplicate:
                if file_already_attached(doc, settings.target_doctype, record.name):
                    continue

            # Attach file
            frappe.db.set_value(
                "File",
                doc.name,
                {
                    "attached_to_doctype": settings.target_doctype,
                    "attached_to_name": record.name,
                },
            )

            # Set image field (optional)
            if (
                settings.attach_to_image
                and is_file_image
                and has_image_field
                and not record.get("image")
            ):
                frappe.db.set_value(
                    settings.target_doctype,
                    record.name,
                    "image",
                    doc.file_url,
                )

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                f"Bulk Attachment Failed → {settings.target_doctype} : {record.name}"
            )