"""Page data for the Ravi Builder pages (Builder's `builder_page_data` hook).

Bindings read these keys as `ravi_products.<key>`. Bound text renders as raw HTML, so every
value that comes from a document is escaped here, except Text Editor content (sanitised on save).
"""

import re
from dataclasses import dataclass, replace
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import comma_and, cstr, escape_html, formatdate, strip_html_tags

from ravi_products.shop import captcha
from ravi_products.shop.catalog import HIGHLIGHTS, MAX_SEARCH, PLACEHOLDER_IMAGE, Catalog, parse_highlights
from ravi_products.shop.settings import get_settings

FEATURED_SLIDES = 8
HOME_ROW_LENGTH = 24
# Our Products rows on the home page. Featured products have their own slider higher up the page, where
# a New Product tick shows as the New badge, so new products get no row of their own.
HOME_ROWS = ("best-sellers",)
POST_TYPES = {"recipes": "Recipe", "news": "News", "blog": "Blog"}
# the About Us banner holds the About page's one h1, so the editor's Heading 1 shows as a section heading
HEADING_1_TAG = re.compile(r"<(/?)h1(?=[\s>])", re.IGNORECASE)


def get_page_data(page) -> dict:
	ensure_csrf_token()
	provider = PROVIDERS.get((page.route or "").strip("/"))
	return provider() if provider else {}


def ensure_csrf_token() -> None:
	"""Website sessions started through /api/method/login carry no CSRF token, so Frappe skips
	CSRF validation for them. Creating one here makes Frappe enforce the header (which the
	website's scripts always send) for every POST from this browser session."""
	if frappe.session.user != "Guest" and getattr(frappe.local, "session_obj", None):
		frappe.sessions.get_csrf_token()


def card(product: dict, display_only: bool = False) -> dict:
	"""A product card. A display-only card shows the product without linking to it (while the site
	sends shoppers to an online store); the card component and Ravi Core CSS/JS read display_only."""
	return {
		"route": product["route"],
		"product_name": escape_html(product["product_name"]),
		"url": product["url"],
		"image": escape_html(product["image"]),
		"short_description": escape_html(product["short_description"]),
		"is_new": bool(product["is_new"]),
		"display_only": "1" if display_only else "",
	}


def online_store() -> str:
	"""The online store set in Ravi Shop Settings, or "" while shoppers use this site's Products page."""
	return get_settings().online_store_url or ""


def home() -> dict:
	catalog = Catalog()
	store = online_store()
	# one scan serves the Featured slider and the rows
	highlighted = catalog.ordered(flag=("featured", *HOME_ROWS))
	featured = catalog.describe_many(
		[product for product in highlighted if product.featured][:FEATURED_SLIDES]
	)
	sections = product_sections(catalog, highlighted, store)
	return {
		"featured": [featured_slide(product, display_only=bool(store)) for product in featured],
		"has_featured": bool(featured),
		"product_sections": sections,
		"has_product_sections": bool(sections),
		**testimonials(),
		**brands(),
		**trending_posts(),
		**instagram(),
	}


def product_sections(catalog: Catalog, highlighted: list, store: str = "") -> list[dict]:
	"""A row per tick in HOME_ROWS, left out while no product has that tick. Its View all link opens
	the same list on the Products page, or, while an online store is set, the store in a new tab, with
	the row's products shown for display only."""
	sections = []
	for show in HOME_ROWS:
		field, title = HIGHLIGHTS[show]
		products = [product for product in highlighted if product[field]][:HOME_ROW_LENGTH]
		if products:
			sections.append(
				{
					"title": escape_html(_(title)),
					"url": escape_html(store) if store else f"/shop?show={show}",
					"target": "_blank" if store else "_self",
					"products": [
						card(catalog.brief(product), display_only=bool(store)) for product in products
					],
				}
			)
	return sections


@dataclass(frozen=True)
class ShopView:
	"""The Products page's choices, as its URL gives them: a category's slug, the ticked filters (keys of
	HIGHLIGHTS, in its order) and the search."""

	segment: str = ""
	filters: tuple[str, ...] = ()
	query: str = ""

	def params(self) -> dict:
		"""The URL's parameters, empty for a choice not made."""
		return {"segment": self.segment, "show": ",".join(self.filters), "q": self.query}

	def url(self, **changes) -> str:
		"""A Products page link with some choices changed, escaped for binding into an href."""
		params = urlencode(
			{key: value for key, value in replace(self, **changes).params().items() if value}, safe=","
		)
		return escape_html(f"/shop?{params}" if params else "/shop")


def segment_links(segments: list, view: ShopView) -> list[dict]:
	"""The sidebar's Categories, keeping the search and the filters. `current` is bound into
	aria-current."""
	choices = [("", "All Categories"), *((segment.slug, escape_html(segment.title)) for segment in segments)]
	return [
		{
			"title": title,
			"url": view.url(segment=slug),
			"current": "true" if slug == view.segment else "false",
		}
		for slug, title in choices
	]


def chosen_filters() -> tuple[str, ...]:
	"""The ticked filters. The panel's tick boxes send `show` once per tick, while links and the search
	box send them comma-separated; frappe.form_dict keeps only the first of a repeated key."""
	request = getattr(frappe.local, "request", None)
	return parse_highlights(request.args.getlist("show") if request else [frappe.form_dict.get("show")])


def filter_controls(ticked: tuple) -> list[dict]:
	"""The sidebar Filter's tick boxes, each with its label text. Builder writes a bound attribute even
	when it is empty, so a tick box that may be checked is bound whole, as HTML."""
	return [
		{
			"control": f'<input type="checkbox" name="show" value="{value}"{" checked" if value in ticked else ""}>'
			f"<span>{escape_html(_(label))}</span>"
		}
		for value, (_field, label) in HIGHLIGHTS.items()
	]


def product_groups(groups: list[tuple]) -> list[dict]:
	"""The Products page's listing, a heading and the cards for each category. Products in no listed
	category come last, headed Other Products when a category is listed above them."""
	return [
		{
			"title": escape_html(segment.title if segment else _("Other Products")),
			"has_title": bool(segment) or len(groups) > 1,
			"products": [card(product) for product in products],
		}
		for segment, products in groups
	]


def featured_slide(product: dict, display_only: bool = False) -> dict:
	"""A Featured slide shows another image of the product beside the main one, when there is one."""
	second_image = next(
		(
			image
			for variety in product["varieties"]
			for image in variety["images"]
			if image != product["image"]
		),
		"",
	)
	return {
		**card(product, display_only),
		"second_image": escape_html(second_image),
		"main_left": "9.56%" if second_image else "20.48%",
	}


def multiline(text: str | None) -> str:
	return escape_html(text or "").replace("\n", "<br>")


def testimonials() -> dict:
	rows = frappe.get_all(
		"Ravi Testimonial",
		filters={"published": 1},
		fields=["customer_name", "testimonial"],
		order_by="display_order asc, creation asc",
		limit=12,
	)
	return {
		"testimonials": [
			{"text": escape_html(row.testimonial), "author": "- " + escape_html(row.customer_name)}
			for row in rows
		],
		"has_testimonials": bool(rows),
	}


def brands() -> dict:
	rows = frappe.get_all(
		"Ravi Trusted Brand",
		filters={"published": 1},
		fields=["brand_name", "logo", "website"],
		order_by="display_order asc, creation asc",
		limit=40,
	)
	return {
		"brands": [
			{
				"name": escape_html(row.brand_name),
				"logo": escape_html(row.logo or ""),
				"website": escape_html(row.website or ""),
				"logo_only": bool(row.logo) and not row.website,
			}
			for row in rows
		],
		"has_brands": bool(rows),
	}


def post_card(row) -> dict:
	return {
		"title": escape_html(row.title),
		"url": f"/blog/{row.route}",
		"image": escape_html(row.featured_image or PLACEHOLDER_IMAGE),
		"cta": escape_html(row.cta_label or "Read More"),
		"type": escape_html(row.post_type),
		"date": formatdate(row.published_on, "d MMM yyyy") if row.published_on else "",
		"summary": escape_html(row.short_description or ""),
	}


POST_FIELDS = [
	"title",
	"route",
	"featured_image",
	"cta_label",
	"post_type",
	"published_on",
	"short_description",
]


def trending_posts() -> dict:
	rows = frappe.get_all(
		"Ravi Post",
		filters={"published": 1, "show_in_trending": 1},
		fields=POST_FIELDS,
		order_by="display_order asc, published_on desc",
		limit=12,
	)
	return {"posts": [post_card(row) for row in rows], "has_posts": bool(rows)}


def instagram() -> dict:
	profile = get_settings().instagram_url or ""
	rows = frappe.get_all(
		"Ravi Instagram Post",
		filters={"published": 1},
		fields=["image", "post_url", "caption"],
		order_by="display_order asc, creation desc",
		limit=16,
	)
	return {
		"instagram": [
			{
				"image": escape_html(row.image or ""),
				"url": escape_html(row.post_url or profile or "#instagram"),
				"label": escape_html(row.caption or "Instagram post"),
			}
			for row in rows
		],
		"has_instagram": bool(rows),
		"instagram_profile": escape_html(profile),
	}


def shop() -> dict:
	"""Every website product shown on the website, grouped by category, narrowed by the sidebar's search
	and Categories (a segment) and by the sidebar Filter's ticks (Highlights), one card each."""
	args = frappe.form_dict
	catalog = Catalog()
	segment = catalog.segment(args.get("segment"))
	view = ShopView(
		segment=segment.slug if segment else "",
		filters=chosen_filters(),
		query=cstr(args.get("q")).strip()[:MAX_SEARCH],
	)
	groups = catalog.grouped(view.query or None, view.filters, segment.name if segment else None)
	count = sum(len(products) for _segment, products in groups)
	return {
		"groups": product_groups(groups),
		"product_count": _("1 product") if count == 1 else _("{0} products").format(count),
		"has_products": bool(groups),
		"no_products": not groups,
		"heading": shop_heading(segment, view.filters, view.query),
		"segment_links": segment_links(catalog.segments(), view),
		"has_segments": bool(catalog.segments()),
		"filter_options": filter_controls(view.filters),
		"has_filters": bool(view.filters),
		"clear_url": view.url(filters=()),
		# carried along in the search box's and the sidebar Filter's hidden fields: the search escaped for its
		# value attribute, the rest one of a fixed set of values or ""
		"query": escape_html(view.query),
		"segment": view.segment,
		"show": ",".join(view.filters),
	}


def shop_heading(segment, filters: tuple, query: str) -> str:
	"""The Products page's heading, for screen readers, and the start of its title."""
	parts = [comma_and([_(HIGHLIGHTS[key][1]) for key in filters], add_quotes=False)] if filters else []
	if segment:
		parts.append(escape_html(segment.title))
	if parts:
		return ": ".join(parts)
	return "Search results" if query else "All Products"


def product() -> dict:
	"""/product/<route>. The editor opens the page without a route: it shows the first product."""
	catalog = Catalog()
	route = frappe.form_dict.get("product")
	if not route:
		first = catalog.ordered()
		route = first[0].route if first else ""
	data = catalog.product(route)
	if not data:
		return {
			"found": False,
			"not_found": True,
			"title": "Product not found",
			"sizes": [],
			"related": [],
		}
	varieties = data["varieties"]
	# the page opens on the first enabled variety
	first = varieties[0] if varieties else {"image": data["image"], "amazon_url": ""}
	galleries = [
		gallery(data["product_name"], variety, index == 0) for index, variety in enumerate(varieties)
	]
	return {
		**card(data),
		"found": True,
		"not_found": False,
		"title": escape_html(data["product_name"]),
		"image": escape_html(first["image"]),
		"sizes": [size_option(variety) for variety in varieties],
		"galleries": galleries,
		"has_gallery": any(item["images"] for item in galleries),
		# the catalogue only passes on Amazon India links, so an empty url means "no link yet"
		"amazon_url": escape_html(first["amazon_url"]),
		"no_amazon_url": not first["amazon_url"],
		"description": data["description"],
		"has_description": bool(strip_html_tags(cstr(data["description"])).strip()),
		"related": [card(item) for item in data["related"]],
	}


def size_option(variety: dict) -> dict:
	"""A package-size button: its data attributes carry what the page shows once it is picked."""
	return {
		"variety": escape_html(variety["key"]),
		"label": escape_html(variety["package_size"]),
		"image": escape_html(variety["image"]),
		"amazon_url": escape_html(variety["amazon_url"]),
	}


def gallery(product_name: str, variety: dict, active: bool) -> dict:
	"""A size's thumbnails, shown while that size is picked. A size with one image has none."""
	images = variety["images"] if len(variety["images"]) > 1 else []
	label = f"{product_name} {variety['package_size']}"
	return {
		"variety": escape_html(variety["key"]),
		"active": "1" if active else "0",
		"images": [
			{"image": escape_html(image), "alt": escape_html(f"{label}, image {number}")}
			for number, image in enumerate(images, 1)
		],
	}


def blog() -> dict:
	kind = cstr(frappe.form_dict.get("type")).strip().lower()
	filters = {"published": 1}
	if kind in POST_TYPES:
		filters["post_type"] = POST_TYPES[kind]
	rows = frappe.get_all(
		"Ravi Post",
		filters=filters,
		fields=POST_FIELDS,
		order_by="published_on desc, creation desc",
		limit=60,
	)
	pills = [
		("All", "", "/blog"),
		("Recipes", "recipes", "/blog?type=recipes"),
		("News", "news", "/blog?type=news"),
		("Blog", "blog", "/blog?type=blog"),
	]
	return {
		"posts": [post_card(row) for row in rows],
		"has_posts": bool(rows),
		"no_posts": not rows,
		"pills": [
			{
				"label": label,
				"url": url,
				"active": "1" if (slug == kind or (not slug and kind not in POST_TYPES)) else "0",
			}
			for label, slug, url in pills
		],
	}


def post() -> dict:
	route = cstr(frappe.form_dict.get("post")).strip("/")
	filters = {"published": 1}
	if route:
		filters["route"] = route
	rows = frappe.get_all(
		"Ravi Post",
		filters=filters,
		fields=[
			*POST_FIELDS,
			"name",
			"content",
			"author",
			"category",
			"prep_time",
			"cook_time",
			"servings",
			"ingredients",
			"meta_title",
		],
		order_by="published_on desc",
		limit=1,
	)
	if not rows:
		return {
			"found": False,
			"not_found": True,
			"title": "Story not found",
			"ingredients": [],
			"related": [],
		}
	row = rows[0]
	related = frappe.get_all(
		"Ravi Post",
		filters={"published": 1, "name": ("!=", row.name)},
		fields=POST_FIELDS,
		order_by="published_on desc",
		limit=3,
	)
	ingredients = [line.strip() for line in cstr(row.ingredients).splitlines() if line.strip()]
	meta = " · ".join(
		part
		for part in (
			row.post_type,
			row.category,
			formatdate(row.published_on, "d MMM yyyy") if row.published_on else "",
			row.author,
		)
		if part
	)
	return {
		**post_card(row),
		"found": True,
		"not_found": False,
		"title": escape_html(row.meta_title or row.title),
		"meta": escape_html(meta),
		"content": row.content or "",
		"is_recipe": row.post_type == "Recipe",
		"prep_time": escape_html(row.prep_time or "—"),
		"cook_time": escape_html(row.cook_time or "—"),
		"servings": escape_html(row.servings or "—"),
		"ingredients": [{"text": escape_html(line)} for line in ingredients],
		"has_ingredients": bool(ingredients),
		"related": [post_card(item) for item in related],
	}


def about() -> dict:
	content = about_content(get_settings().about_content)
	return {"about_content": content, "has_about": bool(content)}


def about_content(html: str | None) -> str:
	"""Ravi Shop Settings' About Us Content, or "" while its editor holds only blank lines."""
	html = cstr(html)
	if not (strip_html_tags(html).replace("&nbsp;", " ").strip() or "<img" in html):
		return ""
	return HEADING_1_TAG.sub(r"<\1h2", html)


def contact() -> dict:
	settings = get_settings()
	emails = [
		email_link(_("General Enquiries"), settings.contact_email),
		email_link(_("Customer Care"), settings.customer_care_email),
	]
	emails = [email for email in emails if email]
	offices = [office_card(office) for office in settings.offices]
	site_key = captcha.site_key()
	return {
		"emails": emails,
		"offices": offices,
		"no_details": not (emails or offices),
		"captcha_site_key": escape_html(site_key),
		"no_captcha": not site_key,
	}


def email_link(label: str, email: str | None) -> dict | None:
	email = cstr(email).strip()
	if not email:
		return None
	return {
		"label": escape_html(label),
		# lets a narrow phone wrap the address after the @ instead of mid-word
		"email": escape_html(email).replace("@", "@<wbr>"),
		"mailto": escape_html(f"mailto:{email}"),
	}


def office_card(office) -> dict:
	name = cstr(office.office_name)
	phones = [
		{"number": escape_html(phone), "tel": escape_html(tel_link(phone))} for phone in office.phones()
	]
	card = {
		"name": escape_html(name),
		"address": multiline(office.address),
		"phones": phones,
		"has_map": bool(office.map_query()),
	}
	if card["has_map"]:
		card.update(
			map_url=escape_html(office.map_embed_url()),
			map_title=escape_html(_("Map of {0}").format(name)),
			maps_url=escape_html(office.maps_url()),
			maps_label=escape_html(_("Open {0} in Google Maps (opens in a new tab)").format(name)),
		)
	return card


def tel_link(phone: str) -> str:
	return "tel:" + "".join(char for char in phone if char.isdigit() or char == "+")


PROVIDERS = {
	"home": home,
	"about": about,
	"shop": shop,
	"product/:product": product,
	"blog": blog,
	"blog/:post": post,
	"contact": contact,
}
