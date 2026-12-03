/* Ravi Products website: shared behaviour for every Ravi page. */
(function () {
	"use strict";
	const Ravi = (window.Ravi = window.Ravi || {});
	const API = "/api/method/ravi_products.api.";
	document.documentElement.classList.add("rv-js");

	Ravi.errorMessage = (data, fallback) => {
		try {
			if (data && data._server_messages) {
				const messages = JSON.parse(data._server_messages).map((raw) => {
					const parsed = JSON.parse(raw);
					return parsed.message || parsed;
				});
				// DOMParser documents never load images or run handlers, unlike a detached element
				const text = new DOMParser().parseFromString(messages.join(" "), "text/html").body.textContent.trim();
				if (text) return text;
			}
		} catch (error) {
			/* fall through to the generic message */
		}
		return fallback || "Something went wrong. Please try again.";
	};

	Ravi.call = async (method, args = {}, options = {}) => {
		const httpMethod = options.method || "POST";
		const path = method.startsWith("/") ? method : method.startsWith("frappe.") ? "/api/method/" + method : API + method;
		const url = new URL(path, location.origin);
		const init = {
			method: httpMethod,
			credentials: "same-origin",
			headers: { Accept: "application/json", "X-Frappe-CSRF-Token": (window.frappe && window.frappe.csrf_token) || "" },
		};
		if (httpMethod === "GET") {
			Object.entries(args).forEach(([key, value]) => value !== undefined && value !== null && url.searchParams.set(key, value));
		} else {
			init.headers["Content-Type"] = "application/json";
			init.body = JSON.stringify(args);
		}
		let response;
		try {
			response = await fetch(url, init);
		} catch (error) {
			throw Object.assign(new Error("You seem to be offline. Please check your connection."), { status: 0 });
		}
		let data = {};
		try {
			data = await response.json();
		} catch (error) {
			data = {};
		}
		if (!response.ok) {
			const error = new Error(Ravi.errorMessage(data));
			error.status = response.status;
			error.data = data;
			throw error;
		}
		return data.message;
	};

	Ravi.toast = (message, type = "info", action) => {
		let host = document.querySelector(".rv-toasts");
		if (!host) {
			host = document.createElement("div");
			host.className = "rv-toasts";
			host.setAttribute("role", "status");
			host.setAttribute("aria-live", "polite");
			document.body.appendChild(host);
		}
		const toast = document.createElement("div");
		toast.className = "rv-toast is-" + type;
		const text = document.createElement("span");
		text.textContent = message;
		toast.appendChild(text);
		if (action) {
			const link = document.createElement("a");
			link.href = action.href;
			link.textContent = action.label;
			toast.appendChild(link);
		}
		host.appendChild(toast);
		setTimeout(() => toast.remove(), type === "error" ? 6000 : 4000);
	};

	Ravi.busy = (button, busy) => {
		if (!button) return;
		button.classList.toggle("is-loading", busy);
		button.disabled = busy;
		button.setAttribute("aria-busy", String(busy));
	};

	/* forms */
	Ravi.values = (form) => {
		const values = {};
		new FormData(form).forEach((value, key) => {
			values[key] = typeof value === "string" ? value.trim() : value;
		});
		return values;
	};
	Ravi.showMessage = (box, text, type = "error") => {
		if (!box) return;
		box.hidden = !text;
		box.className = "rv-message is-" + type;
		box.textContent = text || "";
	};
	Ravi.markInvalid = (form, names) => {
		form.querySelectorAll("[aria-invalid]").forEach((input) => input.removeAttribute("aria-invalid"));
		names.forEach((name) => {
			const input = form.querySelector(`[name="${name}"]`);
			if (input) input.setAttribute("aria-invalid", "true");
		});
		const first = names.length && form.querySelector(`[name="${names[0]}"]`);
		if (first) first.focus();
	};
	Ravi.patterns = {
		email: /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/,
		phone: /^\+?[0-9][0-9\s\-()]{6,19}$/,
	};
	const el = (tag, className, text) => {
		const node = document.createElement(tag);
		if (className) node.className = className;
		if (text !== undefined && text !== null) node.textContent = text;
		return node;
	};
	Ravi.el = el;

	/* Buy on Amazon: an active link for an Amazon India page, otherwise a disabled placeholder.
	   The server only passes on Amazon links; checking again here keeps any other address from
	   ever becoming clickable. */
	const AMAZON_HOSTS = ["amazon.in", "www.amazon.in", "amzn.in"];
	const AMAZON_ICON =
		'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg>';
	Ravi.amazonUrl = (value) => {
		try {
			const url = new URL(value);
			return url.protocol === "https:" && AMAZON_HOSTS.includes(url.hostname) && !url.username && !url.port ? url.href : "";
		} catch (error) {
			return "";
		}
	};
	Ravi.amazonButton = (value) => {
		const url = Ravi.amazonUrl(value);
		const fragment = document.createDocumentFragment();
		const button = el(url ? "a" : "button", "rv-btn rv-amazon-btn");
		button.innerHTML = AMAZON_ICON;
		button.appendChild(el("span", "", "Buy on Amazon"));
		if (url) {
			button.href = url;
			button.target = "_blank";
			button.rel = "noopener noreferrer";
			button.setAttribute("aria-label", "Buy on Amazon (opens in a new tab)");
		} else {
			button.type = "button";
			button.disabled = true;
			button.setAttribute("aria-disabled", "true");
		}
		fragment.appendChild(button);
		if (!url) fragment.appendChild(el("p", "rv-hint rv-amazon-note", "Coming soon on Amazon"));
		return fragment;
	};

	Ravi.quickView = async (itemCode) => {
		const modal = el("div", "rv-modal");
		modal.setAttribute("role", "dialog");
		modal.setAttribute("aria-modal", "true");
		const panel = el("div", "rv-modal-panel");
		panel.appendChild(el("div", "rv-spinner"));
		modal.appendChild(panel);
		document.body.appendChild(modal);
		document.body.style.overflow = "hidden";
		const previous = document.activeElement;
		const close = () => {
			modal.remove();
			document.body.style.overflow = "";
			document.removeEventListener("keydown", onKey);
			previous && previous.focus && previous.focus();
		};
		const onKey = (event) => event.key === "Escape" && close();
		document.addEventListener("keydown", onKey);
		modal.addEventListener("click", (event) => event.target === modal && close());
		try {
			const product = await Ravi.call("catalog.quick_view", { item_code: itemCode }, { method: "GET" });
			panel.textContent = "";
			const closeButton = el("button", "rv-modal-close", "×");
			closeButton.setAttribute("aria-label", "Close");
			closeButton.addEventListener("click", close);
			const media = el("div", "rv-modal-media");
			const image = el("img");
			image.src = product.image;
			image.alt = product.item_name;
			media.appendChild(image);
			const info = el("div", "rv-modal-info");
			const title = el("h2", "", product.item_name);
			title.id = "rv-quick-title";
			modal.setAttribute("aria-labelledby", title.id);
			info.appendChild(title);
			const amazon = el("div", "rv-amazon");
			const sizes = el("div", "");
			sizes.style.cssText = "display:flex;gap:10px;flex-wrap:wrap;margin:12px 0";
			const select = (size) => {
				amazon.replaceChildren(Ravi.amazonButton(size.amazon_url));
				if (size.image) image.src = size.image;
				sizes.querySelectorAll(".rv-size").forEach((chip) => chip.classList.toggle("is-active", chip.dataset.item === size.item_code));
			};
			if (product.sizes.length > 1 || (product.sizes[0] && product.sizes[0].label && product.sizes[0].label !== product.item_name)) {
				product.sizes.forEach((size) => {
					const chip = el("button", "rv-size", size.label);
					chip.type = "button";
					chip.dataset.item = size.item_code;
					chip.addEventListener("click", () => select(size));
					sizes.appendChild(chip);
				});
			}
			const details = el("a", "rv-link", "View full details");
			details.href = product.url;
			info.append(sizes);
			if (product.short_description) info.appendChild(el("p", "", product.short_description));
			if (product.ingredients) {
				const ingredients = el("p", "rv-hint");
				ingredients.append(el("strong", "", "Ingredients / specifications: "), document.createTextNode(product.ingredients));
				info.appendChild(ingredients);
			}
			info.append(amazon, details);
			panel.append(closeButton, media, info);
			if (product.sizes[0]) select(product.sizes[0]);
			else amazon.replaceChildren(Ravi.amazonButton(product.amazon_url));
			closeButton.focus();
		} catch (error) {
			close();
			Ravi.toast(error.message, "error");
		}
	};

	/* carousels: a [data-rv-carousel] root holding a .rv-track and prev/next buttons */
	Ravi.initCarousel = (root) => {
		const track = root.querySelector(".rv-track");
		if (!track || root.dataset.rvReady) return;
		root.dataset.rvReady = "1";
		const prev = root.querySelector("[data-rv-prev]");
		const next = root.querySelector("[data-rv-next]");
		const step = () => {
			const item = Array.from(track.children).find((child) => child.offsetParent !== null);
			if (!item) return track.clientWidth;
			const gap = parseFloat(getComputedStyle(track).columnGap) || 0;
			const perView = Math.max(1, Math.round((track.clientWidth + gap) / (item.offsetWidth + gap)));
			return (item.offsetWidth + gap) * perView;
		};
		const update = () => {
			const max = track.scrollWidth - track.clientWidth - 2;
			if (prev) prev.disabled = track.scrollLeft <= 2;
			if (next) next.disabled = track.scrollLeft >= max;
			root.dispatchEvent(new CustomEvent("rv:scroll"));
		};
		prev && prev.addEventListener("click", () => track.scrollBy({ left: -step(), behavior: "smooth" }));
		next && next.addEventListener("click", () => track.scrollBy({ left: step(), behavior: "smooth" }));
		track.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
		track.addEventListener("keydown", (event) => {
			if (event.key === "ArrowRight") next && next.click();
			if (event.key === "ArrowLeft") prev && prev.click();
		});
		window.addEventListener("resize", update);
		root.rvUpdate = update;
		update();
	};

	/* testimonials: highlight the card nearest the middle of the track */
	Ravi.initSpotlight = (root) => {
		const track = root.querySelector(".rv-track");
		if (!track) return;
		const paint = () => {
			const middle = track.getBoundingClientRect().left + track.clientWidth / 2;
			let best = null;
			let distance = Infinity;
			Array.from(track.children).forEach((child) => {
				const rect = child.getBoundingClientRect();
				const gap = Math.abs(rect.left + rect.width / 2 - middle);
				if (gap < distance) {
					distance = gap;
					best = child;
				}
			});
			Array.from(track.querySelectorAll(".rv-testimonial")).forEach((card) => card.classList.toggle("is-center", best && best.contains(card)));
		};
		root.addEventListener("rv:scroll", paint);
		window.addEventListener("resize", paint);
		const cards = track.children;
		if (cards.length >= 3 && window.innerWidth >= 1024) {
			track.scrollLeft = 0;
		}
		paint();
	};

	const initScrollTop = () => {
		const button = document.querySelector(".rv-scrolltop");
		if (!button) return;
		button.addEventListener("click", (event) => {
			event.preventDefault();
			window.scrollTo({ top: 0, behavior: "smooth" });
		});
		const paint = () => {
			const rect = button.getBoundingClientRect();
			button.style.visibility = "hidden";
			const below = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
			button.style.visibility = "";
			button.classList.toggle("on-orange", Boolean(below && below.closest(".rv-on-orange")));
			// phones: the floating button would cover the opening copy, so it appears once the visitor scrolls
			button.classList.toggle("is-hidden", window.innerWidth < 577 && window.scrollY < 400);
		};
		window.addEventListener("scroll", () => requestAnimationFrame(paint), { passive: true });
		window.addEventListener("resize", paint);
		paint();
	};

	const initReveal = () => {
		const items = document.querySelectorAll(".rv-reveal");
		if (!("IntersectionObserver" in window)) {
			items.forEach((item) => item.classList.add("is-visible"));
			return;
		}
		const observer = new IntersectionObserver(
			(entries) =>
				entries.forEach((entry) => {
					if (!entry.isIntersecting) return;
					entry.target.classList.add("is-visible");
					observer.unobserve(entry.target);
				}),
			{ rootMargin: "0px 0px -8% 0px", threshold: 0.08 }
		);
		items.forEach((item) => observer.observe(item));
	};

	document.addEventListener("click", (event) => {
		const quick = event.target.closest("[data-ravi-quick-view]");
		if (quick) {
			event.preventDefault();
			Ravi.quickView(quick.dataset.item);
		}
	});

	const start = () => {
		document.querySelectorAll("[data-rv-carousel]").forEach(Ravi.initCarousel);
		document.querySelectorAll("[data-rv-spotlight]").forEach(Ravi.initSpotlight);
		initScrollTop();
		initReveal();
	};
	document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", start) : start();
})();
