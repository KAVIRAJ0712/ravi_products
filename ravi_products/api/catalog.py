import frappe
from frappe import _
from frappe.utils import cstr

from ravi_products.shop.catalog import PAGE_LENGTH, Catalog


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_products(search=None, flag=None, sort="featured", page=1, page_length=PAGE_LENGTH) -> dict:
	search = cstr(search).strip()[:80] or None
	return Catalog().list_products(search, flag or None, sort, page, page_length)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_product(route: str) -> dict:
	product = Catalog().product(cstr(route).strip("/"))
	if not product:
		frappe.throw(_("Product not found."), frappe.DoesNotExistError)
	return product


@frappe.whitelist(allow_guest=True, methods=["GET"])
def quick_view(item_code: str) -> dict:
	route = frappe.db.get_value("Item", item_code, "ravi_route")
	product = Catalog().product(route, related=False) if route else None
	if not product:
		frappe.throw(_("Product not found."), frappe.DoesNotExistError)
	return product
