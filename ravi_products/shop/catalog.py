import re
from collections import defaultdict
from urllib.parse import urlsplit

import frappe
from frappe import _
from frappe.utils import cint, cstr

from ravi_products.shop.utils import slugify, unique_slug

PLACEHOLDER_IMAGE = "/assets/ravi_products/images/product-placeholder.svg"
# Listing fields. The Text Editor description can be long and is only read on the product page.
ITEM_FIELDS = [
	"name",
	"item_name",
	"item_group",
	"image",
	"has_variants",
	"variant_of",
	"creation",
	"ravi_route",
	"ravi_pack_size",
	"ravi_short_description",
	"ravi_ingredients",
	"ravi_featured",
	"ravi_best_seller",
	"ravi_new_arrival",
	"ravi_display_order",
	"ravi_amazon_url",
]
FLAGS = {"featured": "ravi_featured", "best-sellers": "ravi_best_seller", "new": "ravi_new_arrival"}
UNSET_ORDER = 10**6
MAX_VARIANTS = 100
SORT_KEYS = {
	"featured": lambda item: (cint(item.ravi_display_order) or UNSET_ORDER, cstr(item.item_name).lower()),
	"name": lambda item: cstr(item.item_name).lower(),
	"newest": lambda item: item.creation,
}
DESCENDING_SORTS = ("newest",)
PAGE_LENGTH = 24
# Amazon India product pages, and the short links the Amazon app shares
AMAZON_HOSTS = frozenset({"amazon.in", "www.amazon.in", "amzn.in"})
# the product code (ASIN) in /dp/<ASIN>, /gp/product/<ASIN> and the mobile /gp/aw/d/<ASIN>
AMAZON_PRODUCT_PATH = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Za-z0-9]{10})(?:[/?#]|$)")


def amazon_url(value) -> str:
	"""The link as https when it points at Amazon India, else "".

	Browsers drop tabs and newlines inside a URL and read a backslash as a slash, so a link holding
	any of them could open a different site than the one checked here; those are refused outright.
	"""
	url = cstr(value).strip()
	if not url or any(char.isspace() or char == "\\" or ord(char) < 32 for char in url):
		return ""
	try:
		parts = urlsplit(url)
		port = parts.port
	except ValueError:
		return ""
	if (
		parts.scheme not in ("http", "https")
		or parts.hostname not in AMAZON_HOSTS
		or parts.username is not None
		or port is not None
	):
		return ""
	return parts._replace(scheme="https").geturl()


class Catalog:
	"""Website products (Items with Show on Website ticked) with their sizes and Amazon links.

	An instance lives for one request: variants and size labels are loaded for many items at once
	(see `prefetch`) and reused, so a listing costs a fixed number of queries rather than several
	per product.
	"""

	def __init__(self):
		self._variants: dict[str, list] = {}
		self._labels: dict[str, str] = {}
		self._sizes: dict[str, list[dict]] = {}

	# listing

	def find(self, search: str | None = None, flag: str | None = None) -> list:
		filters = {"disabled": 0, "ravi_show_on_website": 1, "variant_of": ("is", "not set")}
		if flag in FLAGS:
			filters[FLAGS[flag]] = 1
		words = (search or "").lower().split()
		or_filters = None
		if words:
			# the database narrows on the longest word, then every word must match
			pattern = f"%{max(words, key=len)}%"
			or_filters = {
				"item_name": ("like", pattern),
				"name": ("like", pattern),
				"ravi_short_description": ("like", pattern),
				"item_group": ("like", pattern),
			}
		items = frappe.get_all("Item", filters=filters, or_filters=or_filters, fields=ITEM_FIELDS, limit=1000)
		if not words:
			return items
		return [item for item in items if all(word in self.search_text(item) for word in words)]

	@staticmethod
	def search_text(item) -> str:
		return " ".join(
			cstr(value) for value in (item.item_name, item.name, item.ravi_short_description, item.item_group)
		).lower()

	def list_products(self, search=None, flag=None, sort="featured", page=1, page_length=PAGE_LENGTH) -> dict:
		items = self.find(search, flag)
		if sort not in SORT_KEYS:
			sort = "featured"
		page_length = min(max(cint(page_length) or PAGE_LENGTH, 1), 100)
		pages = max((len(items) + page_length - 1) // page_length, 1)
		page = min(max(cint(page) or 1, 1), pages)
		start, end = (page - 1) * page_length, page * page_length
		items.sort(key=SORT_KEYS[sort], reverse=sort in DESCENDING_SORTS)
		products = self.describe_many(items[start:end])
		return {"products": products, "total": len(items), "page": page, "pages": pages}

	def sections(self, search=None, flag=None, sort="featured") -> list[dict]:
		"""The listing grouped under each product's Item Group, for the Products page. Groups follow
		their Website Display Order (unnumbered ones after, A to Z); a group without listed products
		gets no section."""
		items = self.find(search, flag)
		if sort not in SORT_KEYS:
			sort = "featured"
		items.sort(key=SORT_KEYS[sort], reverse=sort in DESCENDING_SORTS)
		by_group = defaultdict(list)
		for item in items:
			by_group[item.item_group].append(item)
		if not by_group:
			return []
		groups = frappe.get_all(
			"Item Group",
			filters={"name": ("in", list(by_group))},
			fields=["name", "item_group_name", "ravi_display_order"],
		)
		groups.sort(
			key=lambda group: (
				cint(group.ravi_display_order) or UNSET_ORDER,
				cstr(group.item_group_name).lower(),
			)
		)
		self.prefetch(items)
		return [
			{
				"title": group.item_group_name,
				"products": [self.describe(item) for item in by_group[group.name]],
			}
			for group in groups
		]

	def describe_many(self, items) -> list[dict]:
		self.prefetch(items)
		return [self.describe(item) for item in items]

	def describe(self, item) -> dict:
		options = self.sizes(item)
		first = options[0] if options else {}
		return {
			"item_code": item.name,
			"item_name": item.item_name,
			"route": item.ravi_route,
			"url": f"/shop/{item.ravi_route}",
			"image": item.image or PLACEHOLDER_IMAGE,
			"pack_size": first.get("label") if item.has_variants else (item.ravi_pack_size or ""),
			"short_description": item.ravi_short_description or "",
			"ingredients": item.ravi_ingredients or "",
			"is_featured": cint(item.ravi_featured),
			"is_best_seller": cint(item.ravi_best_seller),
			"is_new": cint(item.ravi_new_arrival),
			"has_sizes": len(options) > 1,
			"amazon_url": first.get("amazon_url") or amazon_url(item.ravi_amazon_url),
			"display_order": cint(item.ravi_display_order),
			"creation": str(item.creation),
		}

	# sizes

	def prefetch(self, items) -> None:
		"""Load variants and their size labels for many items in a few queries."""
		self.load_variants([item.name for item in items if item.has_variants])
		variants = [variant for item in items if item.has_variants for variant in self._variants[item.name]]
		self.load_labels([variant.name for variant in variants if not variant.ravi_pack_size])

	def sizes(self, item) -> list[dict]:
		"""Pack sizes are variants; a product without variants is its own single size. A size
		without its own Amazon link uses the product's."""
		if item.name not in self._sizes:
			if item.has_variants:
				self.prefetch([item])
				fallback = amazon_url(item.ravi_amazon_url)
				self._sizes[item.name] = [
					self.size(variant, fallback) for variant in self._variants[item.name]
				]
			else:
				self._sizes[item.name] = [self.size(item)]
		return self._sizes[item.name]

	def size(self, item, fallback_url: str = "") -> dict:
		return {
			"item_code": item.name,
			"label": item.ravi_pack_size or self.attribute_label(item) or item.item_name,
			"image": item.image or "",
			"amazon_url": amazon_url(item.ravi_amazon_url) or fallback_url,
		}

	def load_variants(self, templates: list[str]) -> None:
		missing = [name for name in templates if name not in self._variants]
		if not missing:
			return
		by_template = defaultdict(list)
		for variant in frappe.get_all(
			"Item", filters={"variant_of": ("in", missing), "disabled": 0}, fields=ITEM_FIELDS
		):
			by_template[variant.variant_of].append(variant)
		for name in missing:
			variants = by_template[name]
			variants.sort(
				key=lambda variant: (cint(variant.ravi_display_order) or UNSET_ORDER, variant.item_name)
			)
			self._variants[name] = variants[:MAX_VARIANTS]

	def attribute_label(self, item) -> str:
		if not item.variant_of:
			return ""
		self.load_labels([item.name])
		return self._labels[item.name]

	def load_labels(self, codes: list[str]) -> None:
		missing = [code for code in codes if code not in self._labels]
		if not missing:
			return
		values = defaultdict(list)
		for row in frappe.get_all(
			"Item Variant Attribute",
			filters={"parent": ("in", missing), "parenttype": "Item"},
			fields=["parent", "attribute_value"],
			order_by="idx",
		):
			if row.attribute_value:
				values[row.parent].append(row.attribute_value)
		for code in missing:
			self._labels[code] = " / ".join(values[code])

	# product page

	def product(self, route: str, related: bool = True) -> dict | None:
		items = frappe.get_all(
			"Item",
			filters={
				"ravi_route": route,
				"disabled": 0,
				"ravi_show_on_website": 1,
				"variant_of": ("is", "not set"),
			},
			fields=[*ITEM_FIELDS, "description"],
			limit=1,
		)
		if not items:
			return None
		item = items[0]
		data = self.describe(item)
		data.update(
			{
				"description": item.description or "",
				"gallery": self.gallery(item),
				"sizes": self.sizes(item),
			}
		)
		if related:
			data["related"] = self.related(item)
		return data

	def gallery(self, item) -> list[dict]:
		rows = frappe.get_all(
			"Ravi Product Image",
			filters={"parent": item.name, "parenttype": "Item", "parentfield": "ravi_gallery"},
			fields=["image", "alt_text"],
			order_by="idx",
		)
		images = [{"image": item.image or PLACEHOLDER_IMAGE, "alt": item.item_name}]
		images += [{"image": row.image, "alt": row.alt_text or item.item_name} for row in rows if row.image]
		return images

	def related(self, item, limit: int = 4) -> list[dict]:
		candidates = [other for other in self.find() if other.name != item.name]
		candidates.sort(
			key=lambda other: (
				other.item_group != item.item_group,
				cint(other.ravi_display_order) or UNSET_ORDER,
			)
		)
		return self.describe_many(candidates[:limit])


def validate_item(doc, method=None):
	if doc.get("ravi_route"):
		slug = slugify(doc.ravi_route)
		if frappe.db.exists("Item", {"ravi_route": slug, "name": ("!=", doc.name)}):
			frappe.throw(_("Website URL Slug {0} is already used by another item.").format(slug))
		doc.ravi_route = slug
	elif doc.get("ravi_show_on_website") and not doc.get("variant_of"):
		doc.ravi_route = unique_slug("Item", "ravi_route", doc.item_name or doc.name, doc.name)
	validate_amazon_url(doc)


def validate_amazon_url(doc) -> None:
	value = cstr(doc.get("ravi_amazon_url")).strip()
	if not value:
		# only clear a link of spaces: turning an unset field into "" logs a change on every Item save
		if doc.get("ravi_amazon_url"):
			doc.ravi_amazon_url = ""
		return
	url = amazon_url(value)
	if not url:
		frappe.throw(
			_(
				"Amazon Product URL must be a link to an Amazon India product page (amazon.in or amzn.in), for example https://www.amazon.in/dp/B0XXXXXXXX."
			),
			title=_("Invalid Amazon link"),
		)
	doc.ravi_amazon_url = short_amazon_url(url)


def short_amazon_url(url: str) -> str:
	"""https://www.amazon.in/dp/<ASIN> for a product link, dropping the search and tracking parts a
	copied link carries; other Amazon links (amzn.in share links, store pages) stay as they are."""
	parts = urlsplit(url)
	match = AMAZON_PRODUCT_PATH.search(parts.path)
	if parts.hostname == "amzn.in" or not match:
		return url
	return f"https://www.amazon.in/dp/{match.group(1).upper()}"
