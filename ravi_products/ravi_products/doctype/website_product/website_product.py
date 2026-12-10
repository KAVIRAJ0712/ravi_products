# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, cstr

from ravi_products.shop.catalog import clean_amazon_url, image_list
from ravi_products.shop.utils import slugify, unique_slug

PRIVATE_FILES = "/private/"
# images are files uploaded to this site, or full web addresses
IMAGE_PREFIXES = ("/files/", "https://", "http://")


class WebsiteProduct(Document):
	"""A product on the website, independent of ERPNext Items: its package sizes are the rows of
	`varieties`, each with its own images and Amazon link."""

	def validate(self):
		self.set_route()
		self.check_public_image(self.main_image, _("Main Product Image"))
		self.validate_varieties()

	def validate_varieties(self):
		enabled_sizes = set()
		for row in self.varieties:
			row.package_size = cstr(row.package_size).strip()
			label = _("Varieties row {0} ({1})").format(row.idx, row.package_size)
			if cint(row.enabled):
				# two enabled rows with one label would be two identical size buttons
				size = " ".join(cstr(row.package_size).lower().split())
				if size in enabled_sizes:
					frappe.throw(
						_("{0}: another enabled size is also called {1}.").format(label, row.package_size),
						title=_("Duplicate package size"),
					)
				enabled_sizes.add(size)
			self.clean_images(row, label)
			cleaned = clean_amazon_url(row.amazon_url, label)
			# only rewrite a changed link: turning an unset field into "" logs a change on every save
			if (row.amazon_url or "") != cleaned:
				row.amazon_url = cleaned

	def after_insert(self):
		"""Images added before the first save were attached to the form's temporary name; Frappe
		relinks only Attach fields, so the Images list's files are relinked here."""
		if temporary_name := self.get("__temporary_name"):
			frappe.db.set_value(
				"File",
				{"attached_to_doctype": self.doctype, "attached_to_name": temporary_name},
				"attached_to_name",
				self.name,
			)

	def clean_images(self, row, label):
		images = image_list(row.images)
		for url in images:
			self.check_public_image(url, label)
			if not url.startswith(IMAGE_PREFIXES):
				frappe.throw(_("{0}: {1} is not an image file or web address.").format(label, url))
		# the compact JSON the form's editor writes, so an unchanged list is not logged as a change
		value = json.dumps(images, separators=(",", ":"), ensure_ascii=False) if images else None
		if row.images != value:
			row.images = value
		row.image_count = len(images)

	def set_route(self):
		"""/product/<route>: typed by the admin, or made from the product name when left empty."""
		self.route = slugify(self.route)
		if not self.route:
			self.route = unique_slug(self.doctype, "route", self.product_name, self.name)
			return
		if frappe.db.exists(self.doctype, {"route": self.route, "name": ("!=", self.name)}):
			frappe.throw(_("The URL slug {0} is already used by another website product.").format(self.route))

	@staticmethod
	def check_public_image(url, label):
		"""Website visitors are guests, who cannot open private files."""
		if (url or "").startswith(PRIVATE_FILES):
			frappe.throw(
				_(
					"{0}: the image is a private file, which website visitors cannot see. Upload it again as a public file."
				).format(label),
				title=_("Private image"),
			)
