app_name = "ravi_products"
app_title = "Ravi Products"
app_publisher = "Vintrosys"
app_description = "Ravi Products website: product catalogue with Buy on Amazon links, content pages and admin for the Frappe Builder site"
app_email = "vintrosys@gmail.com"
app_license = "mit"

# The website is built on Frappe Builder pages. It runs beside ERPNext but reads none of it: its
# products are Website Products, independent of Items, Item Groups and stock.
required_apps = ["erpnext", "builder"]

# install: the login page's name and logo, the contact details and the product segments;
# every migrate: the login page's name and logo
after_install = "ravi_products.install.after_install"
after_migrate = "ravi_products.install.after_migrate"

# The shop pages were removed when the site became a catalogue; links to them in old emails and
# bookmarks land on the nearest page that still exists. Product pages moved from /shop/<slug> to
# /product/<slug>.
website_redirects = [
	{"source": r"/(cart|checkout|wishlist)/?", "target": "/shop"},
	{"source": r"/account(/.*)?", "target": "/"},
	{"source": r"/shop/([a-z0-9-]+)/?", "target": r"/product/\1"},
]

# website data for the Ravi Builder pages, read in bindings as `ravi_products.<key>`
builder_page_data = ["ravi_products.website.builder_data.get_page_data"]

# on the domains in site config `ravi_products_erp_domains`, `/` is the ERPNext login and website
# pages redirect to `ravi_products_website_domain` (see website/domain_routing.py)
before_request = ["ravi_products.website.domain_routing.route_by_domain"]
