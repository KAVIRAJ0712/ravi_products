import re

import frappe
from frappe import _
from frappe.utils import cstr, validate_email_address

SLUG_PATTERN = re.compile(r"[^a-z0-9]+")
PHONE_PATTERN = re.compile(r"^\+?[0-9][0-9\s\-()]{6,19}$")
# a 10-digit number up to E.164's longest, 15 digits
PHONE_DIGITS = range(10, 16)


def slugify(text: str) -> str:
	return SLUG_PATTERN.sub("-", cstr(text).lower()).strip("-")[:120]


def unique_slug(doctype: str, fieldname: str, text: str, name: str | None = None) -> str:
	return first_free(
		slugify(text) or "item",
		lambda candidate: frappe.db.exists(doctype, {fieldname: candidate, "name": ("!=", name or "")}),
	)


def first_free(base: str, taken) -> str:
	"""`base`, else `base-2`, `base-3`, …: the first that `taken` says is free."""
	candidate, counter = base, 1
	while taken(candidate):
		counter += 1
		candidate = f"{base}-{counter}"
	return candidate


def clean_text(value, label: str, max_length: int = 140, required: bool = True) -> str:
	value = cstr(value).strip()
	if required and not value:
		frappe.throw(_("{0} is required.").format(label))
	if len(value) > max_length:
		frappe.throw(_("{0} must be at most {1} characters.").format(label, max_length))
	return value


def clean_email(value, label: str = "Email") -> str:
	value = cstr(value).strip().lower()
	if not validate_email_address(value):
		frappe.throw(_("Please enter a valid {0}.").format(label.lower()))
	return value


def clean_phone(value, label: str = "Mobile number", required: bool = False) -> str:
	value = cstr(value).strip()
	if not value:
		if required:
			frappe.throw(_("{0} is required.").format(label))
		return ""
	digits = sum(char.isdigit() for char in value)
	if not PHONE_PATTERN.match(value) or digits not in PHONE_DIGITS:
		frappe.throw(_("Please enter a valid {0}.").format(label.lower()))
	return value
