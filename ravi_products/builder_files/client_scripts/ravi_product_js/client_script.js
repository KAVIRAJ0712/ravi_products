/* Ravi product page and the Products page's Show filter. */
(function () {
	"use strict";
	const Ravi = window.Ravi;
	if (!Ravi) return;

	const show = document.getElementById("rv-shop-show");
	if (show) {
		show.value = show.dataset.current || "";
		show.addEventListener("change", () => {
			const params = new URLSearchParams(location.search);
			if (show.value) params.set("show", show.value);
			else params.delete("show");
			params.delete("page");
			params.delete("sort");
			location.search = params.toString();
		});
	}

	const main = document.getElementById("rv-product-image");
	const amazon = document.getElementById("rv-amazon");
	const chips = Array.from(document.querySelectorAll(".rv-size"));
	const mark = (chip) =>
		chips.forEach((other) => {
			const active = other === chip;
			other.classList.toggle("is-active", active);
			other.setAttribute("aria-checked", String(active));
		});
	chips.forEach((chip) => {
		chip.setAttribute("role", "radio");
		chip.addEventListener("click", () => {
			mark(chip);
			if (chip.dataset.image && main) main.src = chip.dataset.image;
			// each pack size can have its own Amazon page
			if (amazon) amazon.replaceChildren(Ravi.amazonButton(chip.dataset.amazonUrl));
		});
	});
	const initial = chips.find((chip) => chip.dataset.active === "1") || chips[0];
	if (initial) mark(initial);

	const thumbs = Array.from(document.querySelectorAll(".rv-gallery-thumb"));
	thumbs.forEach((thumb, index) => {
		thumb.classList.toggle("is-active", index === 0);
		thumb.addEventListener("click", () => {
			if (main) main.src = thumb.dataset.image;
			thumbs.forEach((other) => other.classList.toggle("is-active", other === thumb));
		});
	});
})();
