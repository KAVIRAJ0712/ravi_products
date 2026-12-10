# Copyright (c) 2026, Vintrosys and contributors
# For license information, please see license.txt

import re
from urllib.parse import urlencode

from frappe.model.document import Document
from frappe.utils import cstr

PHONE_SEPARATORS = re.compile(r"\s*[/,;]\s*")
# Google's keyless embed: the same interactive map as Share > Embed a map, with its own
# "Open in Maps" card, and no API key to configure or expose
MAP_EMBED_URL = "https://maps.google.com/maps"
MAP_ZOOM = 16
# Google's documented Maps URL: opens the Google Maps app on phones, Google Maps elsewhere
MAPS_SEARCH_URL = "https://www.google.com/maps/search/"


class RaviContactOffice(Document):
	def map_query(self) -> str:
		"""Empty for an office without a Map Location: the website shows no map for it."""
		return " ".join(cstr(self.map_location).split())

	def map_embed_url(self) -> str:
		return f"{MAP_EMBED_URL}?{urlencode({'q': self.map_query(), 'z': MAP_ZOOM, 'output': 'embed'})}"

	def maps_url(self) -> str:
		return f"{MAPS_SEARCH_URL}?{urlencode({'api': 1, 'query': self.map_query()})}"

	def phones(self) -> list[str]:
		return [phone for phone in PHONE_SEPARATORS.split(cstr(self.phone_numbers).strip()) if phone]
