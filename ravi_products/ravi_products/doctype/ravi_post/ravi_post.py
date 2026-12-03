# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, today

from ravi_products.shop.utils import slugify, unique_slug

DEFAULT_CTA = {"Recipe": "Cook Now", "News": "Read More", "Blog": "Read More"}


class RaviPost(Document):
	def validate(self):
		self.set_route()
		if cint(self.published) and not self.published_on:
			self.published_on = today()
		if not self.cta_label:
			self.cta_label = DEFAULT_CTA.get(self.post_type, "Read More")

	def set_route(self):
		if not self.route:
			self.route = unique_slug("Ravi Post", "route", self.title, self.name)
			return
		self.route = slugify(self.route)
		if frappe.db.exists("Ravi Post", {"route": self.route, "name": ("!=", self.name)}):
			frappe.throw(_("The URL slug {0} is already used by another post.").format(self.route))
