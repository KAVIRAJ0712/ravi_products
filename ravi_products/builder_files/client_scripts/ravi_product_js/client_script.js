/* Ravi product page and the Products page's sidebar. */
(function () {
	"use strict";
	const Ravi = window.Ravi;
	if (!Ravi) return;

	// the sidebar's tick boxes apply as soon as one changes; its Apply button is for when this script is off
	const sideFilter = document.querySelector(".rv-side-filter");
	if (sideFilter) {
		sideFilter.classList.add("is-instant");
		sideFilter.addEventListener("change", () => sideFilter.submit());
	}

	// below desktop width the sidebar's Categories and Filter fold under a button
	const side = document.querySelector(".rv-shop-side");
	const toggle = side && side.querySelector(".rv-side-toggle");
	const panel = side && side.querySelector(".rv-side-panel");
	if (toggle && panel) {
		const setOpen = (open) => {
			side.classList.toggle("is-open", open);
			toggle.setAttribute("aria-expanded", String(open));
		};
		side.classList.add("has-toggle");
		setOpen(false);
		toggle.addEventListener("click", () => setOpen(!side.classList.contains("is-open")));
	}

	// package sizes: picking one shows its images and its Amazon link, without a reload
	const main = document.getElementById("rv-product-image");
	const amazon = document.getElementById("rv-amazon");
	const chips = Array.from(document.querySelectorAll(".rv-size"));
	const galleries = Array.from(document.querySelectorAll(".rv-gallery"));
	const stage = main && main.parentElement;
	const SLIDE_MS = 220;
	const SWIPE_PX = 40;
	const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
	let swaps = 0;
	// the image being moved to, so a quick second click is not undone by the first one finishing
	let target = main ? main.getAttribute("src") : "";

	// the main image slides out and the next one in from the side it comes from (0: fades)
	const setMain = (src, direction = 0) => {
		if (!main || !src || src === target) return;
		target = src;
		const swap = ++swaps;
		if (calm.matches) {
			main.src = src;
			return;
		}
		main.style.setProperty("--rv-slide", String(direction));
		main.classList.add("is-leaving");
		const next = new Image();
		next.src = src;
		const ready = next.decode ? next.decode().catch(() => {}) : Promise.resolve();
		Promise.all([ready, new Promise((done) => setTimeout(done, SLIDE_MS))]).then(() => {
			if (swap !== swaps) return;
			main.src = src;
			main.classList.replace("is-leaving", "is-entering");
			void main.offsetWidth;
			main.classList.remove("is-entering");
		});
	};
	const activeThumbs = () => {
		const gallery = galleries.find((item) => item.dataset.active === "1");
		return gallery ? Array.from(gallery.querySelectorAll(".rv-gallery-thumb")) : [];
	};
	const showImage = (thumb, direction = 0) => {
		setMain(thumb.dataset.image, direction);
		thumb.parentElement.querySelectorAll(".rv-gallery-thumb").forEach((other) => {
			other.classList.toggle("is-active", other === thumb);
			other.setAttribute("aria-pressed", String(other === thumb));
		});
	};
	const step = (by) => {
		const thumbs = activeThumbs();
		if (thumbs.length < 2) return;
		const current = thumbs.findIndex((thumb) => thumb.classList.contains("is-active"));
		showImage(thumbs[(current + by + thumbs.length) % thumbs.length], by);
	};

	// previous / next on the image, and a sideways swipe, while the size has more than one image
	const arrow = (by, label, path) => {
		const button = Ravi.el("button", "rv-arrow rv-image-arrow " + (by < 0 ? "is-prev" : "is-next"));
		button.type = "button";
		button.hidden = true;
		button.setAttribute("aria-label", label);
		button.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="${path}"/></svg>`;
		button.addEventListener("click", () => step(by));
		return button;
	};
	const arrows = stage && galleries.length ? [arrow(-1, "Previous image", "M14.5 5.5 8 12l6.5 6.5"), arrow(1, "Next image", "M9.5 5.5 16 12l-6.5 6.5")] : [];
	if (arrows.length) {
		stage.classList.add("rv-image-stage");
		stage.append(...arrows);
		let start = null;
		stage.addEventListener("touchstart", (event) => (start = event.touches.length === 1 ? event.touches[0] : null), { passive: true });
		stage.addEventListener(
			"touchend",
			(event) => {
				if (!start) return;
				const dx = event.changedTouches[0].clientX - start.clientX;
				const dy = event.changedTouches[0].clientY - start.clientY;
				start = null;
				if (Math.abs(dx) > SWIPE_PX && Math.abs(dx) > Math.abs(dy) * 1.5) step(dx < 0 ? 1 : -1);
			},
			{ passive: true }
		);
	}
	const showGallery = (variety) => {
		galleries.forEach((gallery) => {
			const shown = gallery.dataset.variety === variety;
			gallery.dataset.active = shown ? "1" : "0";
			const first = shown && gallery.querySelector(".rv-gallery-thumb");
			if (first) showImage(first);
		});
		const single = activeThumbs().length < 2;
		arrows.forEach((button) => (button.hidden = single));
	};
	const mark = (chip) =>
		chips.forEach((other) => {
			const active = other === chip;
			other.classList.toggle("is-active", active);
			other.setAttribute("aria-checked", String(active));
			other.tabIndex = active ? 0 : -1;
		});
	const select = (chip) => {
		mark(chip);
		// the server gives a size without images the main product image
		setMain(chip.dataset.image);
		showGallery(chip.dataset.variety);
		if (amazon) amazon.replaceChildren(Ravi.amazonButton(chip.dataset.amazonUrl));
	};
	chips.forEach((chip, index) => {
		chip.setAttribute("role", "radio");
		chip.addEventListener("click", () => select(chip));
		// a radio group moves with the arrow keys
		chip.addEventListener("keydown", (event) => {
			const by = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
			if (!by) return;
			event.preventDefault();
			const next = chips[(index + by + chips.length) % chips.length];
			select(next);
			next.focus();
		});
	});
	document.querySelectorAll(".rv-gallery-thumb").forEach((thumb) =>
		thumb.addEventListener("click", () => {
			const thumbs = activeThumbs();
			const current = thumbs.findIndex((other) => other.classList.contains("is-active"));
			showImage(thumb, Math.sign(thumbs.indexOf(thumb) - current));
		})
	);
	// the page opens on the first size
	const initial = chips[0];
	if (initial) {
		mark(initial);
		showGallery(initial.dataset.variety);
	}
})();
