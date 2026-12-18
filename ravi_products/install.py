import frappe

APP_NAME = "Ravi Products"
LOGO = "/assets/ravi_products/images/logo.svg"
FAVICON = "/assets/ravi_products/images/favicon.png"
CONTACT_EMAILS = {
	"contact_email": "info@raviproducts.in",
	"customer_care_email": "customercare@raviproducts.in",
}
OFFICES = [
	{
		"office_name": "Corporate Office / Factory",
		"address": "60 Mysore Road, Nayandahalli,\nBangalore, Karnataka \u2013 560039",
		"phone_numbers": "080-28600030 / 080-28600037",
		# the business as Google Maps lists it, so the pin and card show Ravi Products itself
		"map_location": "Ravi Products, 60 Mysore Road, Nayandahalli, Bangalore, Karnataka 560039",
	},
	{
		"office_name": "Registered Office / Wholesale Outlet",
		"address": "74/1, 3rd Main Road, New Tharagupet,\nBangalore, Karnataka \u2013 560002",
	},
]
# the Products page's starting categories, in this order
SEGMENTS = [
	"Blended Masalas",
	"Hair Care Products & Others",
	"Pickles & Pastes",
	"Straight Powders",
	"Whole Spices",
	"Consumables",
	"Traded Items",
]


def after_install():
	set_login_branding()
	set_website_favicon()
	set_contact_details()
	add_product_segments()


def after_migrate():
	set_login_branding()
	set_website_favicon()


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


def set_website_favicon():
	"""The website's pages are Builder pages, which take their tab icon from Builder Settings, not from
	Website Settings like the desk and login page, and show the Frappe logo while it is empty. A favicon
	that was never set becomes the site's own (Website Settings), or the Ravi logo; one already chosen
	in Builder Settings is kept."""
	builder = frappe.get_single("Builder Settings")
	if builder.favicon:
		return
	site_favicon = frappe.db.get_single_value("Website Settings", "favicon")
	# Website Settings ignores this placeholder value too
	builder.favicon = site_favicon if site_favicon and site_favicon != "attach_files:" else FAVICON
	builder.save(ignore_permissions=True)


def set_contact_details():
	"""The Contact page's email addresses and offices, filling only what was never set: a site's own
	details are kept."""
	settings = frappe.get_single("Ravi Shop Settings")
	for fieldname, email in CONTACT_EMAILS.items():
		settings.set(fieldname, settings.get(fieldname) or email)
	if not settings.offices:
		for office in OFFICES:
			settings.append("offices", office)
	settings.save(ignore_permissions=True)


def add_product_segments():
	"""The Website Product Segments the Products page starts with, only on a site that has none yet: a
	site's own list is kept."""
	if frappe.db.count("Website Product Segment"):
		return
	for order, segment in enumerate(SEGMENTS, start=1):
		frappe.get_doc(
			{"doctype": "Website Product Segment", "segment_name": segment, "display_order": order}
		).insert(ignore_permissions=True)
