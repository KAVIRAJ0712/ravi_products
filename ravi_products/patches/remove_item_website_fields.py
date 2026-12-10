"""Earlier versions of the app kept the website catalogue on ERPNext Items, in fields it added (Item →
Website tab, and Website Display Order on Item Group). Website Products replaced them, so those fields
and the Item gallery's table go. Frappe keeps a deleted field's database column and its values."""

import frappe

OLD_FIELDS = {
	"Item": [
		"ravi_website_tab",
		"ravi_show_on_website",
		"ravi_route",
		"ravi_display_order",
		"ravi_column_flags",
		"ravi_featured",
		"ravi_best_seller",
		"ravi_new_arrival",
		"ravi_amazon_section",
		"ravi_amazon_url",
		"ravi_content_section",
		"ravi_pack_size",
		"ravi_short_description",
		"ravi_column_content",
		"ravi_ingredients",
		"ravi_gallery_section",
		"ravi_gallery",
	],
	"Item Group": ["ravi_website_section", "ravi_display_order"],
}
OLD_GALLERY_TABLE = "Ravi Product Image"


def execute():
	for doctype, fieldnames in OLD_FIELDS.items():
		for name in frappe.get_all(
			"Custom Field", filters={"dt": doctype, "fieldname": ("in", fieldnames)}, pluck="name"
		):
			frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)
	frappe.delete_doc("DocType", OLD_GALLERY_TABLE, ignore_missing=True, ignore_permissions=True, force=True)
