"""Website products: the Website Product DocType and its varieties (package sizes), each variety with
its own image and Amazon link, and the segments (categories) the Products page lists them under.
Nothing here reads ERPNext Items, Item Groups or stock.

Only products with Show on Website ticked, and only their enabled varieties, ever leave this module."""

import html
import json
import re
from collections import defaultdict
from urllib.parse import urlsplit

import frappe
from frappe import _
from frappe.utils import cint, cstr, strip_html_tags

from ravi_products.shop.utils import first_free, slugify

PLACEHOLDER_IMAGE = "/assets/ravi_products/images/product-placeholder.svg"
PRODUCT = "Website Product"
VARIETY = "Website Product Variety"
SEGMENT = "Website Product Segment"
PUBLIC = {"show_on_website": 1}
# Listing fields. The description is read for a card's summary when the short description is empty.
PRODUCT_FIELDS = [
	"name",
	"product_name",
	"route",
	"main_image",
	"short_description",
	"product_description",
	"featured",
	"best_seller",
	"new_arrival",
	"display_order",
	"creation",
	"segment",
]
VARIETY_FIELDS = ["name", "parent", "package_size", "images", "amazon_url", "display_order", "idx"]
# The Highlights ticks, by the value the website's links and the API use: (field, heading).
HIGHLIGHTS = {
	"featured": ("featured", "Featured Products"),
	"best-sellers": ("best_seller", "Best Sellers"),
	"new": ("new_arrival", "New Products"),
}
UNSET_ORDER = 10**6
SORT_KEYS = {
	"featured": lambda product: (display_order(product), cstr(product.product_name).lower()),
	"name": lambda product: cstr(product.product_name).lower(),
	"newest": lambda product: product.creation,
}
DESCENDING_SORTS = ("newest",)
PAGE_LENGTH = 24
MAX_PRODUCTS = 1000
MAX_SEARCH = 80
ROUTE_PATTERN = re.compile(r"^[a-z0-9-]{1,120}$")
SUMMARY_LENGTH = 140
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


def display_order(row) -> int:
	"""Where a row's Display Order puts it: numbered rows first, lowest first, then unnumbered ones."""
	return cint(row.display_order) or UNSET_ORDER


def parse_highlights(values) -> tuple[str, ...]:
	"""The Highlights keys among `values`, each of which may hold several comma-separated, in
	HIGHLIGHTS order. Anything else is dropped."""
	picked = {key.strip() for value in values for key in cstr(value).split(",")}
	return tuple(key for key in HIGHLIGHTS if key in picked)


def joined(conditions: list, operator: str) -> list:
	"""Filter conditions in Frappe's nested form: [a, operator, b, ...]."""
	return [item for condition in conditions for item in (operator, condition)][1:]


def plain_text(value) -> str:
	"""A field's text without tags or entities. Frappe saves a text field that holds a tag as
	sanitised HTML (so "&" becomes "&amp;"); pages escape this text once more when they show it."""
	return " ".join(html.unescape(strip_html_tags(cstr(value))).split())


def summary(text_editor_html) -> str:
	"""The start of a Text Editor's content as plain text, cut at a word."""
	text = plain_text(text_editor_html)
	if len(text) <= SUMMARY_LENGTH:
		return text
	return text[:SUMMARY_LENGTH].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


class Catalog:
	"""Website products shown on the website, with their enabled varieties.

	An instance lives for one request. Cards need no varieties (`brief`); where varieties are shown
	they are loaded for many products at once (see `prefetch`) and reused, so a listing costs at most
	two queries whatever the number of products.
	"""

	def __init__(self):
		self._varieties: dict[str, list] = {}
		self._segments: list | None = None

	# listing

	def find(self, search: str | None = None, flag=None, segment: str | None = None) -> list:
		"""`flag` is a key of HIGHLIGHTS, or several of them: a product with any of those ticks is
		listed."""
		ticks = [
			[HIGHLIGHTS[key][0], "=", 1]
			for key in parse_highlights([flag] if isinstance(flag, str) else flag or ())
		]
		conditions = [["show_on_website", "=", 1]]
		if ticks:
			conditions.append(ticks[0] if len(ticks) == 1 else joined(ticks, "or"))
		if segment:
			conditions.append(["segment", "=", segment])
		words = (search or "").lower().split()
		or_filters = None
		if words:
			# the database narrows on the longest word, then every word must match
			pattern = f"%{max(words, key=len)}%"
			or_filters = {
				"product_name": ("like", pattern),
				"short_description": ("like", pattern),
				"product_description": ("like", pattern),
			}
		products = frappe.get_all(
			PRODUCT,
			filters=joined(conditions, "and"),
			or_filters=or_filters,
			fields=PRODUCT_FIELDS,
			limit=MAX_PRODUCTS,
		)
		if not words:
			return products
		return [product for product in products if all(word in search_text(product) for word in words)]

	def ordered(self, search=None, flag=None, sort="featured", segment=None) -> list:
		products = self.find(search, flag, segment)
		if sort not in SORT_KEYS:
			sort = "featured"
		products.sort(key=SORT_KEYS[sort], reverse=sort in DESCENDING_SORTS)
		return products

	def list_products(
		self, search=None, flag=None, sort="featured", page=1, page_length=PAGE_LENGTH, segment=None
	) -> dict:
		products = self.ordered(search, flag, sort, segment)
		page_length = min(max(cint(page_length) or PAGE_LENGTH, 1), 100)
		pages = max((len(products) + page_length - 1) // page_length, 1)
		page = min(max(cint(page) or 1, 1), pages)
		start, end = (page - 1) * page_length, page * page_length
		return {
			"products": self.describe_many(products[start:end]),
			"total": len(products),
			"page": page,
			"pages": pages,
		}

	def grouped(self, search=None, flag=None, segment=None) -> list[tuple]:
		"""The listing by category, each (segment, products): the segments in the Categories list's
		order, then the products in none of them under None. Each group follows the Display Order."""
		listed = {row.name: row for row in self.segments()}
		groups = {name: [] for name in listed}
		rest = []
		for product in self.ordered(search, flag, "featured", segment):
			groups.get(product.segment, rest).append(self.brief(product))
		result = [(listed[name], cards) for name, cards in groups.items() if cards]
		if rest:
			result.append((None, rest))
		return result

	def brief(self, product) -> dict:
		"""What a product card shows."""
		return {
			"name": product.name,
			"product_name": plain_text(product.product_name),
			"route": product.route,
			"url": f"/product/{product.route}",
			"image": product.main_image or PLACEHOLDER_IMAGE,
			"short_description": plain_text(product.short_description)
			or summary(product.product_description),
			"is_new": cint(product.new_arrival),
		}

	def describe_many(self, products) -> list[dict]:
		self.prefetch(products)
		return [self.describe(product) for product in products]

	def describe(self, product) -> dict:
		"""A product's card with its enabled varieties and Highlights."""
		varieties = self.varieties(product)
		return {
			**self.brief(product),
			"pack_size": " · ".join(variety["package_size"] for variety in varieties),
			"varieties": varieties,
			"is_featured": cint(product.featured),
			"is_best_seller": cint(product.best_seller),
			"display_order": cint(product.display_order),
			"creation": str(product.creation),
		}

	# segments

	def segments(self) -> list[frappe._dict]:
		"""The Products page's categories: the enabled segments that hold a product shown on the website,
		in Display Order, each with the slug its link uses (made from its name). Two queries, however many
		segments and products there are.

		Slugs are given over every enabled segment, so a segment keeps its link while others gain or lose
		products."""
		if self._segments is None:
			used = set(
				frappe.get_all(
					PRODUCT, filters={**PUBLIC, "segment": ("is", "set")}, pluck="segment", distinct=True
				)
			)
			rows = frappe.get_all(
				SEGMENT, filters={"enabled": 1}, fields=["name", "segment_name", "display_order"]
			)
			rows.sort(key=lambda row: (display_order(row), cstr(row.segment_name).lower()))
			slugs = set()
			self._segments = []
			for row in rows:
				slug = first_free(slugify(row.segment_name) or "segment", slugs.__contains__)
				slugs.add(slug)
				if row.name in used:
					self._segments.append(
						frappe._dict(name=row.name, title=plain_text(row.segment_name), slug=slug)
					)
		return self._segments

	def segment(self, slug) -> frappe._dict | None:
		"""A category of the Products page by its slug; None for any other value."""
		slug = cstr(slug).strip().lower()
		return next((segment for segment in self.segments() if segment.slug == slug), None) if slug else None

	# varieties

	def prefetch(self, products) -> None:
		"""Load the enabled varieties of many products in one query."""
		missing = [product.name for product in products if product.name not in self._varieties]
		if not missing:
			return
		rows = defaultdict(list)
		for row in frappe.get_all(
			VARIETY,
			filters={
				"parent": ("in", missing),
				"parenttype": PRODUCT,
				"parentfield": "varieties",
				"enabled": 1,
			},
			fields=VARIETY_FIELDS,
		):
			rows[row.parent].append(row)
		for name in missing:
			self._varieties[name] = sorted(rows[name], key=lambda row: (display_order(row), row.idx))

	def varieties(self, product) -> list[dict]:
		"""A product's enabled varieties, first the one the page opens with. `key` ties a size button
		to its images on the page; a variety without images shows the main product image."""
		self.prefetch([product])
		main = product.main_image or PLACEHOLDER_IMAGE
		varieties = []
		for row in self._varieties[product.name]:
			images = image_list(row.images) or [main]
			varieties.append(
				{
					"key": row.name,
					"package_size": plain_text(row.package_size),
					"image": images[0],
					"images": images,
					"amazon_url": amazon_url(row.amazon_url),
				}
			)
		return varieties

	# product page

	def product(self, route: str, related: bool = True) -> dict | None:
		"""A product by its URL slug, the one in /product/<slug>, or None."""
		route = cstr(route).strip().strip("/").lower()
		if not ROUTE_PATTERN.match(route):
			return None
		products = frappe.get_all(PRODUCT, filters={**PUBLIC, "route": route}, fields=PRODUCT_FIELDS, limit=1)
		if not products:
			return None
		product = products[0]
		data = self.describe(product)
		data["short_description"] = plain_text(product.short_description)
		data["description"] = product.product_description or ""
		if related:
			data["related"] = self.related(product)
		return data

	def related(self, product, limit: int = 4) -> list[dict]:
		others = [other for other in self.ordered() if other.name != product.name]
		return [self.brief(other) for other in others[:limit]]


def image_list(value) -> list[str]:
	"""A variety's images, in order: the file URLs in its Images field (a JSON list)."""
	if isinstance(value, str):
		try:
			value = json.loads(value or "[]")
		except ValueError:
			return []
	if not isinstance(value, list):
		return []
	return [url.strip() for url in value if isinstance(url, str) and url.strip()]


def search_text(product) -> str:
	"""The text a search matches, as a page shows it: no tags, entities decoded."""
	return " ".join(
		plain_text(value)
		for value in (product.product_name, product.short_description, product.product_description)
	).lower()


def clean_amazon_url(value, label: str) -> str:
	"""The link to save: "" when empty, else the Amazon India link, shortened. Anything else is refused
	here, and checked again whenever a page is built, so it can never become clickable."""
	value = cstr(value).strip()
	if not value:
		return ""
	url = amazon_url(value)
	if not url:
		frappe.throw(
			_(
				"{0}: Amazon URL must be a link to an Amazon India product page (amazon.in or amzn.in), for example https://www.amazon.in/dp/B0XXXXXXXX."
			).format(label),
			title=_("Invalid Amazon link"),
		)
	return short_amazon_url(url)


def short_amazon_url(url: str) -> str:
	"""https://www.amazon.in/dp/<ASIN> for a product link, dropping the search and tracking parts a
	copied link carries; other Amazon links (amzn.in share links, store pages) stay as they are."""
	parts = urlsplit(url)
	match = AMAZON_PRODUCT_PATH.search(parts.path)
	if parts.hostname == "amzn.in" or not match:
		return url
	return f"https://www.amazon.in/dp/{match.group(1).upper()}"
