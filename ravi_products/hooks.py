app_name = "ravi_products"
app_title = "Ravi Products"
app_publisher = "Vintrosys"
app_description = "Ravi Products website: product catalogue with Buy on Amazon links, content pages and admin for the Frappe Builder site"
app_email = "vintrosys@gmail.com"
app_license = "mit"

# the website is built on ERPNext Items and Frappe Builder pages
required_apps = ["erpnext", "builder"]

# website fields on Item and Item Group, and the login page's name and logo
after_install = "ravi_products.install.after_install"
after_migrate = "ravi_products.install.after_migrate"

# website URL slug and the Buy on Amazon link check
doc_events = {"Item": {"validate": "ravi_products.shop.catalog.validate_item"}}

# The shop pages were removed when the site became a catalogue; links to them in old emails and
# bookmarks land on the nearest page that still exists.
website_redirects = [
	{"source": r"/(cart|checkout|wishlist)/?", "target": "/shop"},
	{"source": r"/account(/.*)?", "target": "/"},
]

# website data for the Ravi Builder pages, read in bindings as `ravi_products.<key>`
builder_page_data = ["ravi_products.website.builder_data.get_page_data"]

# on the domains in site config `ravi_products_erp_domains`, `/` is the ERPNext login and website
# pages redirect to `ravi_products_website_domain` (see website/domain_routing.py)
before_request = ["ravi_products.website.domain_routing.route_by_domain"]
