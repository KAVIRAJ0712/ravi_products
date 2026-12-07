"""One site, two domains: the ERP domain is for staff, the website lives on the other one.

Every domain of a Frappe site shares its Website Settings and Builder Settings, so Builder's pages,
home page (`home`) included, would show on all of them. On a domain listed in site config
`ravi_products_erp_domains`:

- the root URL (`/`, `/index`) is Frappe's own login page, which sends a signed-in staff user on to
  the desk;
- a website page (any route Builder serves) is sent with a permanent redirect to the same path on
  the domain in `ravi_products_website_domain`, when that is set.

Everything else (the desk, login, API, files, Builder's editor, print views), and every other domain
(unknown or forged Host headers included), is left exactly as Frappe and Builder serve it.

Site config, set in Frappe Cloud under Site → Config:

    "ravi_products_erp_domains": ["v16.raviproducts.in"],
    "ravi_products_website_domain": "raviproducts.m.frappe.cloud"

A comma-separated string works for the ERP domains too.
"""

from urllib.parse import quote

import frappe
from builder.builder.doctype.builder_page.builder_page import BuilderPageRenderer
from werkzeug.exceptions import abort
from werkzeug.utils import redirect

ERP_DOMAINS_CONFIG = "ravi_products_erp_domains"
WEBSITE_DOMAIN_CONFIG = "ravi_products_website_domain"
HOME_PATHS = ("", "index", "index.html")
# paths Frappe answers itself, before it looks for a website page
NOT_PAGES = ("api/", "assets/", "files/", "private/", "backups", ".well-known/")


def route_by_domain():
	"""`before_request` hook: runs once the session is loaded, before Frappe picks the page."""
	request = frappe.local.request
	if request.method not in ("GET", "HEAD"):
		return
	host = request_host()
	if host not in erp_domains():
		return
	path = request.path.strip("/ ")
	if path in HOME_PATHS:
		show_login_as_home()
	elif (website := website_domain()) and website != host and is_website_page(path):
		send_to(website)


def show_login_as_home():
	# a customer account keeps the website home page, it has no business on the staff login
	if frappe.session.user != "Guest" and is_website_user(frappe.session.user):
		return
	# get_home_page() reads this per-request flag before anything else. The home page it caches is
	# kept per user, not per domain, so a domain-specific home page must never reach that cache.
	frappe.local.flags.home_page = "login"


def is_website_page(path: str) -> bool:
	"""Whether Builder serves `path`: a page at that route, or one whose dynamic route matches it."""
	if path.startswith(NOT_PAGES):
		return False
	try:
		return BuilderPageRenderer(path).can_render()
	except frappe.PermissionError:
		# a page for signed-in visitors only is still one of the website's pages
		return True


def send_to(domain: str):
	"""Redirect to the same path and query on `domain`. Frappe sends the response of a werkzeug HTTP
	exception raised in a `before_request` hook as it is."""
	request = frappe.local.request
	url = f"https://{domain}{quote(request.path)}"
	if request.query_string:
		url += "?" + request.query_string.decode()
	abort(redirect(url, code=301))


def request_host() -> str:
	return (frappe.local.request.host or "").strip().lower().split(":", 1)[0]


def erp_domains() -> set[str]:
	domains = frappe.conf.get(ERP_DOMAINS_CONFIG) or []
	if isinstance(domains, str):
		domains = domains.split(",")
	# a value of the wrong type in site config leaves the domain alone instead of failing the request
	if not isinstance(domains, list | tuple | set):
		return set()
	return {normalise_domain(domain) for domain in domains if isinstance(domain, str) and domain.strip()}


def website_domain() -> str:
	domain = frappe.conf.get(WEBSITE_DOMAIN_CONFIG)
	return normalise_domain(domain) if isinstance(domain, str) else ""


def normalise_domain(domain) -> str:
	"""`https://V16.raviproducts.in/` → `v16.raviproducts.in`"""
	domain = str(domain).strip().lower().removeprefix("https://").removeprefix("http://")
	return domain.split("/", 1)[0].split(":", 1)[0]


def is_website_user(user: str) -> bool:
	return frappe.get_cached_value("User", user, "user_type") == "Website User"
