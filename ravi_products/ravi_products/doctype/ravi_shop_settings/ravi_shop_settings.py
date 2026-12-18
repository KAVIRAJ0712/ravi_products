# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

import re
from urllib.parse import urlsplit

import frappe
from frappe import _
from frappe.model.document import Document

# the link goes into href attributes on every page, so nothing that could end one early
UNSAFE_URL_CHARACTERS = re.compile(r"[\s\"'<>`\\]")


class RaviShopSettings(Document):
	def validate(self):
		self.online_store_url = clean_store_url(self.online_store_url)
		self.about_content = site_relative_files(self.about_content)


def site_relative_files(html) -> str:
	"""The text editor saves a picture it loaded from this site under the full address of the domain
	it was edited on (https://<desk domain>/files/…). Keep /files/… so the picture loads on whichever
	domain shows the page."""
	hosts = {urlsplit(frappe.utils.get_url()).netloc}
	request = getattr(frappe.local, "request", None)
	if request:
		hosts.add(request.host)
	own_files = re.compile(r'(\ssrc=")https?://(?:{})(?=/files/)'.format("|".join(map(re.escape, hosts))))
	return own_files.sub(r"\1", html or "")


def clean_store_url(value) -> str:
	"""The online store's address to save: "" when empty, else a full https:// link."""
	value = (value or "").strip()
	if not value:
		return ""
	parts = urlsplit(value)
	if parts.scheme != "https" or not parts.hostname or UNSAFE_URL_CHARACTERS.search(value):
		frappe.throw(
			_(
				"Online Store URL must be a full https:// link, for example https://mydukaan.io/raviproducts1."
			),
			title=_("Invalid store link"),
		)
	return value
