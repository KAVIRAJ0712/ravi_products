"""Page data for the Ravi Builder pages (Builder's `builder_page_data` hook).

Bindings read these keys as `ravi_products.<key>`. Bound text renders as raw HTML, so every
value that comes from a document is escaped here, except Text Editor content (sanitised on save).
"""

import frappe
from frappe import _
from frappe.utils import cstr, escape_html, formatdate

from ravi_products.shop.catalog import PLACEHOLDER_IMAGE, Catalog
from ravi_products.shop.categories import CategoryTree, walk
from ravi_products.shop.settings import get_settings

FEATURED_SLIDES = 8
HOME_ROW_LENGTH = 24
# The Products page's Show choices, each the products with one tick on the Item's Website tab:
# URL value -> (heading, order). They follow the Website Display Order, except New Products, which
# lists the newest first.
SHOW_LISTS = {
	"featured": ("Featured Products", "featured"),
	"best-sellers": ("Best Sellers", "featured"),
	"new": ("New Products", "newest"),
}
# Our Products rows on the home page. Featured products have their own slider higher up the page, where
# a New Product tick shows as the New badge, so new products get no row of their own.
HOME_ROWS = ("best-sellers",)
POST_TYPES = {"recipes": "Recipe", "news": "News", "blog": "Blog"}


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


def card(product: dict) -> dict:
	return {
		"item_code": product["item_code"],
		"item_name": escape_html(product["item_name"]),
		"url": product["url"],
		"image": product["image"],
		"pack_size": escape_html(product["pack_size"] or ""),
		"short_description": escape_html(product["short_description"]),
		"is_new": bool(product["is_new"]),
	}


def home() -> dict:
	catalog = Catalog()
	featured = catalog.list_products(flag="featured", page_length=FEATURED_SLIDES)["products"]
	sections = product_sections(catalog)
	return {
		"featured": featured_slides(featured),
		"has_featured": bool(featured),
		"product_sections": sections,
		"has_product_sections": bool(sections),
		**testimonials(),
		**brands(),
		**trending_posts(),
		**instagram(),
	}


def product_sections(catalog: Catalog) -> list[dict]:
	"""A row per tick in HOME_ROWS, left out while no product has that tick. Its View all link opens
	the same list on the Products page."""
	sections = []
	for show in HOME_ROWS:
		title, sort = SHOW_LISTS[show]
		products = catalog.list_products(flag=show, sort=sort, page_length=HOME_ROW_LENGTH)["products"]
		if products:
			sections.append(
				{
					"title": escape_html(_(title)),
					"url": f"/shop?show={show}",
					"products": [card(product) for product in products],
				}
			)
	return sections


def top_groups(tree: CategoryTree) -> list:
	"""The groups the category strip lists: those under the only top-level group (Finished Goods), or
	the top-level groups when there are several."""
	return tree.nodes[0].children if len(tree.nodes) == 1 else tree.nodes


def category_strip(tree: CategoryTree) -> list[dict]:
	"""The Products page's running row of top groups, each linking to the first of its sections. The
	tree holds only listed groups, so every one of them has a section below it."""
	strip = []
	for group in top_groups(tree):
		first = next(node for node in walk([group]) if node.name in tree.holding)
		strip.append({"title": escape_html(group.title), "url": f"#{first.anchor}"})
	return strip


def featured_slides(products: list[dict]) -> list[dict]:
	"""Featured slides show the first gallery image beside the main one."""
	codes = [product["item_code"] for product in products]
	second_images = {}
	if codes:
		for row in frappe.get_all(
			"Ravi Product Image",
			filters={
				"parent": ("in", codes),
				"parenttype": "Item",
				"parentfield": "ravi_gallery",
				"image": ("is", "set"),
			},
			fields=["parent", "image"],
			order_by="idx",
		):
			second_images.setdefault(row.parent, row.image)
	return [featured_slide(product, second_images.get(product["item_code"], "")) for product in products]


def featured_slide(product: dict, second_image: str) -> dict:
	ingredients = product["ingredients"]
	return {
		**card(product),
		"second_image": second_image,
		"has_second": bool(second_image),
		"main_left": "9.56%" if second_image else "20.48%",
		"ingredients": multiline(ingredients),
		"has_ingredients": bool(ingredients.strip()),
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
				"logo": row.logo or "",
				"website": row.website or "",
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
		"image": row.featured_image or PLACEHOLDER_IMAGE,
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
				"image": row.image or "",
				"url": row.post_url or profile or "#instagram",
				"label": escape_html(row.caption or "Instagram post"),
			}
			for row in rows
		],
		"has_instagram": bool(rows),
		"instagram_profile": profile,
	}


def shop() -> dict:
	"""Website products under their Item Group headings, all of them or with Show only the ones with
	that tick. Old links with a category or a sort show everything."""
	args = frappe.form_dict
	query = cstr(args.get("q")).strip()[:80]
	show = cstr(args.get("show")).strip()
	if show not in SHOW_LISTS:
		show = ""
	heading, sort = SHOW_LISTS.get(show, ("All Products", "featured"))
	products = Catalog().by_group(query or None, show or None, sort)
	tree = CategoryTree(products)
	# a section per group holding products, in tree order, so a group's subgroups sit together
	sections = [
		{
			"title": escape_html(node.title),
			"anchor": node.anchor,
			"products": [card(product) for product in products[node.name]],
		}
		for node in walk(tree.nodes)
		if node.name in products
	]
	total = sum(len(section["products"]) for section in sections)
	strip = category_strip(tree)
	return {
		"sections": sections,
		"category_strip": strip,
		"has_category_strip": bool(strip),
		"has_products": total > 0,
		"no_products": total == 0,
		"total_label": f"{total} product{'' if total == 1 else 's'}"
		+ (f" for “{escape_html(query)}”" if query else ""),
		"heading": "Search results" if query and not show else heading,
		# bound into the search box's value attribute, straight from the URL
		"query": escape_html(query),
		# one of SHOW_LISTS or "", so safe to bind into the Show box and the search form
		"show": show,
	}


def product() -> dict:
	catalog = Catalog()
	route = cstr(frappe.form_dict.get("product")).strip("/")
	if not route:
		first = catalog.find()
		route = first[0].ravi_route if first else ""
	data = catalog.product(route) if route else None
	if not data:
		return {
			"found": False,
			"not_found": True,
			"title": "Product not found",
			"sizes": [],
			"gallery": [],
			"related": [],
			"has_related": False,
		}
	sizes = data["sizes"]
	return {
		**card(data),
		"found": True,
		"not_found": False,
		"title": escape_html(data["item_name"]),
		"has_short_description": bool(data["short_description"]),
		"description": data["description"],
		"has_description": bool(cstr(data["description"]).strip()),
		"ingredients": multiline(data["ingredients"]),
		"has_ingredients": bool(cstr(data["ingredients"]).strip()),
		"show_sizes": len(sizes) > 1 or bool(sizes and data["pack_size"]),
		"sizes": [size_option(size, index == 0) for index, size in enumerate(sizes)],
		# the catalogue only passes on Amazon India links, so an empty url means "no link yet"
		"amazon_url": escape_html(data["amazon_url"]),
		"has_amazon_url": bool(data["amazon_url"]),
		"no_amazon_url": not data["amazon_url"],
		"gallery": [{"image": image["image"], "alt": escape_html(image["alt"])} for image in data["gallery"]],
		"has_gallery": len(data["gallery"]) > 1,
		"related": [card(item) for item in data["related"]],
		"has_related": bool(data["related"]),
	}


def size_option(size: dict, active: bool) -> dict:
	return {
		"item_code": size["item_code"],
		"label": escape_html(size["label"]),
		"active": "1" if active else "0",
		"image": size["image"],
		"amazon_url": escape_html(size["amazon_url"]),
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
		"has_related": bool(related),
	}


MAPS_EMBED_PREFIX = "https://www.google.com/maps/embed"


def contact() -> dict:
	settings = get_settings()
	email, phone = settings.contact_email or "", settings.contact_phone or ""
	address = multiline(settings.contact_address)
	map_url = settings.google_maps_embed_url or ""
	if not map_url.startswith(MAPS_EMBED_PREFIX):
		map_url = ""
	return {
		"email": escape_html(email),
		"mailto": f"mailto:{email}" if email else "",
		"phone": escape_html(phone),
		"tel": "tel:" + "".join(ch for ch in phone if ch.isdigit() or ch == "+") if phone else "",
		"address": address,
		"has_email": bool(email),
		"has_phone": bool(phone),
		"has_address": bool(address),
		"has_details": bool(email or phone or address),
		"no_details": not (email or phone or address),
		"map_url": map_url,
		"has_map": bool(map_url),
	}


PROVIDERS = {
	"home": home,
	"shop": shop,
	"shop/:product": product,
	"blog": blog,
	"blog/:post": post,
	"contact": contact,
}
