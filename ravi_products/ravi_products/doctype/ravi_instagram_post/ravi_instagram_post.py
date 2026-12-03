# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class RaviInstagramPost(Document):
	def validate(self):
		if self.post_url and not self.post_url.startswith("https://"):
			frappe.throw(_("The Instagram post URL must start with https://"))
