"""Website products for the site's scripts. Guests may call these: they return only products with
Show on Website ticked, and only their enabled varieties."""

import frappe
from frappe import _
from frappe.utils import cint, cstr

from ravi_products.shop.catalog import HIGHLIGHTS, MAX_SEARCH, PAGE_LENGTH, Catalog


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_products(
	search=None, flag=None, sort="featured", page=1, page_length=PAGE_LENGTH, segment=None
) -> dict:
	"""One page of the product listing: each product with its varieties (package sizes). `flag` is one
	Highlights tick or several, comma-separated (a product with any of them is listed). `segment` is a
	category's slug, the one in the Products page's /shop?segment=<slug>."""
	flags = [key.strip() for key in cstr(flag).split(",") if key.strip()]
	unknown = next((key for key in flags if key not in HIGHLIGHTS), None)
	if unknown:
		frappe.throw(_("Unknown product list {0}.").format(unknown[:40]), frappe.ValidationError)
	catalog = Catalog()
	chosen = catalog.segment(segment)
	if segment and not chosen:
		frappe.throw(_("Unknown category {0}.").format(cstr(segment)[:40]), frappe.ValidationError)
	search = cstr(search).strip()[:MAX_SEARCH] or None
	return catalog.list_products(
		search, flags, sort, page, page_length, segment=chosen.name if chosen else None
	)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_product(route: str, related=1) -> dict:
	"""A product by its URL slug, the one in /product/<slug>, with its varieties."""
	product = Catalog().product(route, related=bool(cint(related)))
	if not product:
		frappe.throw(_("Product not found."), frappe.DoesNotExistError)
	return product
