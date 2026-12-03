import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cstr

from ravi_products.shop.settings import get_settings
from ravi_products.shop.utils import clean_email, clean_phone, clean_text

MIN_MESSAGE_LENGTH = 10
# Frappe's Jinja does not autoescape, and every value here was typed by a website visitor
NOTIFICATION_TEMPLATE = (
	"<p><b>{{ doc.full_name | e }}</b> ({{ doc.email | e }}{% if doc.phone %}, {{ doc.phone | e }}{% endif %})</p>"
	"<p>{{ doc.message | e | replace('\n', '<br>') }}</p>"
)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def submit_enquiry(full_name, email, subject, message, phone=None, website=None, page=None) -> dict:
	# `website` is a honeypot field hidden from people; bots that fill it are dropped silently
	if cstr(website).strip():
		return {"ok": True}
	values = {
		"full_name": clean_text(full_name, _("Name")),
		"email": clean_email(email),
		"phone": clean_phone(phone, _("Phone number")),
		"subject": clean_text(subject, _("Subject"), 140),
		"message": clean_text(message, _("Message"), 5000),
		"source_page": cstr(page)[:140],
	}
	if len(values["message"]) < MIN_MESSAGE_LENGTH:
		frappe.throw(_("Please tell us a little more in your message."))
	if frappe.session.user != "Guest":
		values["user"] = frappe.session.user
	enquiry = frappe.get_doc({"doctype": "Ravi Contact Enquiry", **values})
	enquiry.insert(ignore_permissions=True)
	notify_team(enquiry)
	return {"ok": True}


def notify_team(enquiry) -> None:
	recipient = get_settings().enquiry_notification_email
	if not recipient:
		return
	try:
		frappe.sendmail(
			recipients=[recipient],
			reply_to=enquiry.email,
			subject=_("New website enquiry: {0}").format(enquiry.subject),
			message=frappe.render_template(NOTIFICATION_TEMPLATE, {"doc": enquiry}),
			reference_doctype=enquiry.doctype,
			reference_name=enquiry.name,
		)
	except Exception:
		frappe.log_error(f"Enquiry notification could not be queued for {enquiry.name}")
