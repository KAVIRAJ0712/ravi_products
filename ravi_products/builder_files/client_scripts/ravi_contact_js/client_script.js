/* Ravi contact form: saved as a Ravi Contact Enquiry on the server. */
(function () {
	"use strict";
	const Ravi = window.Ravi;
	const form = document.getElementById("rv-contact-form");
	if (!Ravi || !form) return;
	const box = document.getElementById("rv-contact-message");
	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		const values = Ravi.values(form);
		const invalid = [];
		if ((values.full_name || "").length < 2) invalid.push("full_name");
		if (!Ravi.patterns.email.test(values.email || "")) invalid.push("email");
		if (values.phone && !Ravi.patterns.phone.test(values.phone)) invalid.push("phone");
		if (!values.subject) invalid.push("subject");
		if ((values.message || "").length < 10) invalid.push("message");
		Ravi.markInvalid(form, invalid);
		if (invalid.length) {
			return Ravi.showMessage(box, invalid.includes("message") && invalid.length === 1 ? "Please tell us a little more in your message." : "Please check the highlighted fields.");
		}
		const button = form.querySelector("[type=submit]");
		Ravi.busy(button, true);
		try {
			await Ravi.call("content.submit_enquiry", { ...values, page: location.pathname });
			form.reset();
			Ravi.showMessage(box, "Thank you! Your message has been sent. We’ll get back to you soon.", "success");
		} catch (error) {
			Ravi.showMessage(box, error.status === 429 ? "You have sent several messages recently. Please try again later." : error.message);
		} finally {
			Ravi.busy(button, false);
		}
	});
})();
