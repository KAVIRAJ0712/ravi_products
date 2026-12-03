"""One site, two domains: `/` is the ERPNext login on the ERP domain and the website everywhere else.

Every domain of a Frappe site shares its Website Settings and Builder Settings, so Builder's home
page (`home`) is the home page of all of them. This changes only the root URL (`/`, `/index`) of a
domain listed in site config `ravi_products_erp_domains`: there Frappe's own login page renders,
and it sends a signed-in staff user on to the desk. Every other path, and every other domain
(unknown or forged Host headers included), is left exactly as Frappe and Builder serve it.

Site config, set in Frappe Cloud under Site → Config:

    "ravi_products_erp_domains": ["v16.raviproducts.in"]

A comma-separated string works too.
"""

import frappe

ERP_DOMAINS_CONFIG = "ravi_products_erp_domains"
HOME_PATHS = ("", "index", "index.html")


def route_home_by_domain():
	"""`before_request` hook: runs once the session is loaded, before Frappe picks the page."""
	request = frappe.local.request
	if request.method not in ("GET", "HEAD") or request.path.strip("/") not in HOME_PATHS:
		return
	if request_host() not in erp_domains():
		return
	# a customer account keeps the website home page, it has no business on the staff login
	if frappe.session.user != "Guest" and is_website_user(frappe.session.user):
		return

	# get_home_page() reads this per-request flag before anything else. The home page it caches is
	# kept per user, not per domain, so a domain-specific home page must never reach that cache.
	frappe.local.flags.home_page = "login"


def request_host() -> str:
	return (frappe.local.request.host or "").strip().lower().split(":", 1)[0]


def erp_domains() -> set[str]:
	domains = frappe.conf.get(ERP_DOMAINS_CONFIG) or []
	if isinstance(domains, str):
		domains = domains.split(",")
	# a value of the wrong type in site config leaves `/` alone instead of failing the request
	if not isinstance(domains, list | tuple | set):
		return set()
	return {normalise_domain(domain) for domain in domains if isinstance(domain, str) and domain.strip()}


def normalise_domain(domain) -> str:
	"""`https://V16.raviproducts.in/` → `v16.raviproducts.in`"""
	domain = str(domain).strip().lower().removeprefix("https://").removeprefix("http://")
	return domain.split("/", 1)[0].split(":", 1)[0]


def is_website_user(user: str) -> bool:
	return frappe.get_cached_value("User", user, "user_type") == "Website User"
