# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from ravi_products.shop.utils import slugify, unique_slug


class RaviPostCategory(Document):
	def validate(self):
		self.slug = (
			slugify(self.slug)
			if self.slug
			else unique_slug("Ravi Post Category", "slug", self.category_name, self.name)
		)
