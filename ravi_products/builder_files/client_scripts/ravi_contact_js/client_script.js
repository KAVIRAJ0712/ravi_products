/* Ravi contact form: checked here, then again on the server, which also verifies the reCAPTCHA
   token with Google and saves the enquiry as a Ravi Contact Enquiry. */
(function () {
	"use strict";
	const Ravi = window.Ravi;
	const form = document.getElementById("rv-contact-form");
	if (!Ravi || !form) return;
	const box = document.getElementById("rv-contact-message");
	const button = form.querySelector("[type=submit]");
	const holder = document.getElementById("rv-contact-captcha");
	const siteKey = holder ? holder.dataset.sitekey : "";
	const RECAPTCHA_SRC = "https://www.google.com/recaptcha/api.js?render=explicit&onload=rvContactCaptchaReady";
	// reCAPTCHA's normal box is 304px wide; a narrower form gets the compact one
	const NORMAL_WIDTH = 304;
	const TICK = "Please tick “I’m not a robot” before sending.";
	const HINTS = {
		full_name: "Please enter your full name.",
		email: "Please enter a valid email address.",
		phone: "Please enter a valid phone number, with 10 to 15 digits.",
		message: "Please tell us a little more in your message.",
	};
	let widget = null;

	const validPhone = (value) => {
		const digits = value.replace(/\D/g, "").length;
		return Ravi.patterns.phone.test(value) && digits >= 10 && digits <= 15;
	};
	const invalidFields = (values) => {
		const invalid = [];
		if ((values.full_name || "").length < 2) invalid.push("full_name");
		if (!Ravi.patterns.email.test(values.email || "")) invalid.push("email");
		if (!validPhone(values.phone || "")) invalid.push("phone");
		if ((values.message || "").length < 10) invalid.push("message");
		return invalid;
	};

	const renderCaptcha = () => {
		widget = window.grecaptcha.render(holder, {
			sitekey: siteKey,
			size: holder.parentElement.clientWidth < NORMAL_WIDTH ? "compact" : "normal",
			callback: () => {
				holder.removeAttribute("aria-invalid");
				if (box.textContent === TICK) Ravi.showMessage(box, "");
			},
			"expired-callback": () => Ravi.showMessage(box, "The robot check expired. Please tick “I’m not a robot” again.", "info"),
		});
	};
	const loadCaptcha = () => {
		window.rvContactCaptchaReady = renderCaptcha;
		const script = document.createElement("script");
		script.src = RECAPTCHA_SRC;
		script.async = true;
		script.onerror = () => Ravi.showMessage(box, "The robot check could not load. Please check your connection, or email or call us instead.");
		document.head.appendChild(script);
	};

	if (!siteKey) {
		// the page says the form is unavailable; the server would refuse it anyway
		button.disabled = true;
	} else if ("IntersectionObserver" in window) {
		// Google's script loads only once the form comes near the screen
		const observer = new IntersectionObserver(
			(entries) => {
				if (!entries.some((entry) => entry.isIntersecting)) return;
				observer.disconnect();
				loadCaptcha();
			},
			{ rootMargin: "400px" }
		);
		observer.observe(form);
	} else {
		loadCaptcha();
	}

	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		if (!siteKey || button.disabled) return;
		const values = Ravi.values(form);
		delete values["g-recaptcha-response"];
		const token = widget === null ? "" : window.grecaptcha.getResponse(widget);
		const invalid = invalidFields(values);
		Ravi.markInvalid(form, invalid);
		if (!token) holder.setAttribute("aria-invalid", "true");
		if (invalid.length) {
			return Ravi.showMessage(box, invalid.length === 1 ? HINTS[invalid[0]] : "Please check the highlighted fields.");
		}
		if (!token) {
			holder.scrollIntoView({ block: "center", behavior: "smooth" });
			return Ravi.showMessage(box, TICK);
		}
		Ravi.busy(button, true);
		try {
			const result = await Ravi.call("content.submit_enquiry", { ...values, captcha_token: token, page: location.pathname });
			form.reset();
			Ravi.showMessage(
				box,
				result && result.duplicate
					? "We already have this message and will get back to you soon."
					: "Thank you! Your message has been sent. We’ll get back to you soon.",
				"success"
			);
		} catch (error) {
			Ravi.showMessage(box, error.status === 429 ? "You have sent several messages recently. Please try again later." : error.message);
		} finally {
			// a token can be checked only once, so every reply from the server needs a fresh tick
			window.grecaptcha.reset(widget);
			Ravi.busy(button, false);
		}
	});
})();
