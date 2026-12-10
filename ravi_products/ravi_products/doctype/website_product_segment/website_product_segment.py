# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class WebsiteProductSegment(Document):
	"""A category on the website's Products page. Each Website Product names at most one in its
	Segment field; the page lists only the enabled segments that hold a product shown on the website."""
