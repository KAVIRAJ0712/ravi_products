CUSTOM_FIELDS = {
	"Item": [
		{
			"fieldname": "ravi_website_tab",
			"fieldtype": "Tab Break",
			"label": "Website",
			"insert_after": "prices_html",
		},
		{
			"fieldname": "ravi_show_on_website",
			"fieldtype": "Check",
			"label": "Show on Website",
			"insert_after": "ravi_website_tab",
			"in_standard_filter": 1,
		},
		{
			"fieldname": "ravi_route",
			"fieldtype": "Data",
			"label": "Website URL Slug",
			"insert_after": "ravi_show_on_website",
			"no_copy": 1,
			"search_index": 1,
			"description": "The product page is /shop/&lt;slug&gt;. Generated from the item name when empty.",
		},
		{
			"fieldname": "ravi_display_order",
			"fieldtype": "Int",
			"label": "Website Display Order",
			"insert_after": "ravi_route",
			"description": "Lower numbers appear first. 0 = after ordered items.",
		},
		{"fieldname": "ravi_column_flags", "fieldtype": "Column Break", "insert_after": "ravi_display_order"},
		{
			"fieldname": "ravi_featured",
			"fieldtype": "Check",
			"label": "Featured Product",
			"insert_after": "ravi_column_flags",
		},
		{
			"fieldname": "ravi_best_seller",
			"fieldtype": "Check",
			"label": "Best Seller",
			"insert_after": "ravi_featured",
		},
		{
			"fieldname": "ravi_new_arrival",
			"fieldtype": "Check",
			"label": "New Product",
			"insert_after": "ravi_best_seller",
		},
		{
			"fieldname": "ravi_amazon_section",
			"fieldtype": "Section Break",
			"label": "Buy on Amazon",
			"insert_after": "ravi_new_arrival",
		},
		{
			"fieldname": "ravi_amazon_url",
			"fieldtype": "Data",
			"options": "URL",
			# links copied from Amazon search results carry hundreds of characters of tracking
			"length": 1000,
			"label": "Amazon Product URL",
			"insert_after": "ravi_amazon_section",
			"description": "Paste the product's Amazon India link (amazon.in or amzn.in). On save it is "
			"shortened to https://www.amazon.in/dp/&lt;product code&gt;. Leave empty to show the Buy on "
			"Amazon button as disabled. A size (variant) without its own link uses the product's link.",
		},
		{
			"fieldname": "ravi_content_section",
			"fieldtype": "Section Break",
			"label": "Website Content",
			"insert_after": "ravi_amazon_url",
		},
		{
			"fieldname": "ravi_pack_size",
			"fieldtype": "Data",
			"label": "Net Weight / Size",
			"insert_after": "ravi_content_section",
			"description": "e.g. 100 g. For variants, set it on each variant.",
		},
		{
			"fieldname": "ravi_short_description",
			"fieldtype": "Small Text",
			"label": "Short Description",
			"insert_after": "ravi_pack_size",
		},
		{
			"fieldname": "ravi_column_content",
			"fieldtype": "Column Break",
			"insert_after": "ravi_short_description",
		},
		{
			"fieldname": "ravi_ingredients",
			"fieldtype": "Small Text",
			"label": "Ingredients / Specifications",
			"insert_after": "ravi_column_content",
		},
		{
			"fieldname": "ravi_gallery_section",
			"fieldtype": "Section Break",
			"label": "Image Gallery",
			"insert_after": "ravi_ingredients",
			"description": "Extra product images; the main Item image is shown first.",
		},
		{
			"fieldname": "ravi_gallery",
			"fieldtype": "Table",
			"label": "Gallery",
			"options": "Ravi Product Image",
			"insert_after": "ravi_gallery_section",
		},
	],
	"Item Group": [
		{
			"fieldname": "ravi_website_section",
			"fieldtype": "Section Break",
			"label": "Website",
			"insert_after": "image",
		},
		{
			"fieldname": "ravi_display_order",
			"fieldtype": "Int",
			"label": "Website Display Order",
			"insert_after": "ravi_website_section",
			"description": "Order of this group among its sibling groups on the website's Products page: its "
			"section, and its name in the running row of groups above the list. Lower numbers come first; "
			"0 = after the numbered groups, A to Z.",
		},
	],
}
