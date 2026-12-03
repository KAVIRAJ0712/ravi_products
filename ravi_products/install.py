import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from ravi_products.setup.custom_fields import CUSTOM_FIELDS

APP_NAME = "Ravi Products"
LOGO = "/assets/ravi_products/images/logo.svg"


def after_install():
	create_custom_fields(CUSTOM_FIELDS, update=True)
	set_login_branding()


def after_migrate():
	# keeps the website fields in step with setup/custom_fields.py after an update
	create_custom_fields(CUSTOM_FIELDS, update=True)
	set_login_branding()


def set_login_branding():
	"""ERPNext's login page says "Frappe" until the site has a name. Only a name or logo that was
	never set is filled in, so a site that already chose its own keeps it."""
	website = frappe.get_single("Website Settings")
	if (website.app_name or "Frappe") != "Frappe" and website.app_logo:
		return
	if (website.app_name or "Frappe") == "Frappe":
		website.app_name = APP_NAME
	website.app_logo = website.app_logo or LOGO
	website.save(ignore_permissions=True)
