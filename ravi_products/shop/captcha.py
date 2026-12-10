"""Google reCAPTCHA v2 ("I'm not a robot") for the website's forms.

Both keys live in the site config, never in the code or the database. The site key is public and goes
to the page; the secret key is only ever sent to Google, from the server. Until both are set the
check fails closed: the page shows no form and the server refuses every submission."""

import frappe
import requests
from frappe import _
from frappe.utils import cstr

SITE_KEY_CONFIG = "ravi_products_recaptcha_site_key"
SECRET_KEY_CONFIG = "ravi_products_recaptcha_secret_key"
VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"
TIMEOUT_SECONDS = 10
# reCAPTCHA tokens are a few hundred to about 2,000 characters
MAX_TOKEN_LENGTH = 4000


def config(name: str) -> str:
	return cstr(frappe.conf.get(name)).strip()


def site_key() -> str:
	"""The key the page renders the widget with, or "" while reCAPTCHA is not set up."""
	return config(SITE_KEY_CONFIG) if config(SECRET_KEY_CONFIG) else ""


def verify(token) -> None:
	"""Throws unless Google confirms `token` is from a solved challenge that has not been used yet."""
	if not site_key():
		frappe.throw(_("The contact form is not available right now. Please email or call us instead."))
	token = cstr(token).strip()
	if not token or len(token) > MAX_TOKEN_LENGTH:
		frappe.throw(_('Please tick "I\'m not a robot" before sending.'))
	if not google_confirms(token):
		frappe.throw(_('The robot check failed or has expired. Please tick "I\'m not a robot" again.'))


def google_confirms(token: str) -> bool:
	data = {"secret": config(SECRET_KEY_CONFIG), "response": token, "remoteip": frappe.local.request_ip}
	# Not frappe.integrations.utils.make_post_request: in developer mode its error log records the
	# frame's local variables, which here include the secret key.
	try:
		response = requests.post(VERIFY_URL, data=data, timeout=TIMEOUT_SECONDS)
		response.raise_for_status()
		result = response.json()
	except (requests.RequestException, ValueError) as error:
		frappe.log_error("reCAPTCHA verification failed", f"{error.__class__.__name__} from {VERIFY_URL}")
		frappe.throw(_("We could not complete the robot check just now. Please try again in a moment."))
	if not isinstance(result, dict):
		return False
	if "invalid-input-secret" in (result.get("error-codes") or []):
		# otherwise every visitor just sees "failed", and staff never learn why
		frappe.log_error("reCAPTCHA secret key rejected", f"Google does not accept {SECRET_KEY_CONFIG}.")
	return result.get("success") is True
