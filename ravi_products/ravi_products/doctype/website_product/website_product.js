// Copyright (c) 2026, Vintrosys and contributors
// For license information, please see license.txt

// Each package size's images: any number, added several at a time with Add Images and shown on the
// website in this order. A row keeps them as a JSON list of file URLs in its hidden Images field;
// this script draws the editor in the row's Images section.

const RV_IMAGE_TYPES = ["image/jpeg", "image/png", "image/gif", "image/webp", "image/avif"];

frappe.ui.form.on("Website Product", {
	setup(frm) {
		frm.set_query("segment", () => ({ filters: { enabled: 1 } }));
	},
	refresh(frm) {
		// a save reloads the rows, so a row that stays open gets its editor drawn again
		const open = frappe.ui.form.get_open_grid_form();
		if (open && open.doc && open.doc.parenttype === frm.doctype) rv_render_images(frm, open);
	},
});

frappe.ui.form.on("Website Product Variety", {
	form_render(frm, cdt, cdn) {
		rv_render_images(frm, frm.fields_dict.varieties.grid.grid_rows_by_docname[cdn]);
	},
});

function rv_images(doc) {
	try {
		const images = JSON.parse(doc.images || "[]");
		return Array.isArray(images) ? images.filter((url) => typeof url === "string" && url) : [];
	} catch (error) {
		return [];
	}
}

function rv_move(list, from, to) {
	const moved = list.slice();
	moved.splice(to, 0, moved.splice(from, 1)[0]);
	return moved;
}

function rv_render_images(frm, grid_row) {
	const field = grid_row && grid_row.grid_form && grid_row.grid_form.fields_dict.images_html;
	if (!field) return;
	rv_add_style();
	const doc = grid_row.doc;
	const images = rv_images(doc);
	const editable = frm.has_perm("write");
	const save = (list) => {
		frappe.model.set_value(doc.doctype, doc.name, {
			images: list.length ? JSON.stringify(list) : null,
			image_count: list.length,
		});
		rv_render_images(frm, grid_row);
	};

	const $root = $(field.wrapper).empty().addClass("rv-variety-images");
	const $list = $('<div class="rv-variety-images-list"></div>').appendTo($root);
	images.forEach((url, index) => {
		const $item = $(
			'<figure class="rv-variety-image"><a target="_blank" rel="noopener noreferrer"><img loading="lazy"></a><figcaption></figcaption></figure>'
		).appendTo($list);
		$item.find("a").attr({ href: url, title: url });
		$item.find("img").attr({ src: url, alt: __("Image {0}", [index + 1]) });
		const $caption = $item.find("figcaption");
		$('<span class="rv-variety-image-number"></span>')
			.text(index + 1)
			.appendTo($caption);
		if (!editable) return;
		const button = (label, title, disabled, action) =>
			$('<button type="button" class="btn btn-xs btn-default"></button>')
				.text(label)
				.attr({ title, "aria-label": title })
				.prop("disabled", disabled)
				.on("click", action)
				.appendTo($caption);
		button("←", __("Move left"), index === 0, () => save(rv_move(images, index, index - 1)));
		button("→", __("Move right"), index === images.length - 1, () =>
			save(rv_move(images, index, index + 1))
		);
		button("✕", __("Remove"), false, () =>
			save(images.filter((_url, other) => other !== index))
		);
	});

	if (!images.length) {
		$('<p class="text-muted small"></p>')
			.text(__("No images yet: the website shows the Main Product Image for this size."))
			.appendTo($root);
	}
	if (!editable) return;
	if (images.length > 1 && window.Sortable) {
		new Sortable($list[0], {
			animation: 150,
			draggable: ".rv-variety-image",
			filter: "button",
			preventOnFilter: false,
			onEnd: (event) => {
				if (event.oldIndex !== event.newIndex)
					save(rv_move(images, event.oldIndex, event.newIndex));
			},
		});
	}
	$('<button type="button" class="btn btn-default btn-sm"></button>')
		.text(__("Add Images"))
		.on("click", () => rv_add_images(frm, grid_row, save))
		.appendTo($root);
}

function rv_add_images(frm, grid_row, save) {
	const uploader = new frappe.ui.FileUploader({
		allow_multiple: true,
		doctype: frm.doctype,
		docname: frm.docname,
		make_attachments_public: 1,
		restrictions: { allowed_file_types: RV_IMAGE_TYPES },
		dialog_title: __("Add Images: {0}", [grid_row.doc.package_size || __("Package Size")]),
		// called once for each uploaded file
		on_success: (file) => {
			if (cint(file.is_private)) {
				frappe.show_alert(
					{
						message: __(
							"{0} was uploaded as a private file, which website visitors cannot see. Upload it again with Private unticked.",
							[file.file_name]
						),
						indicator: "orange",
					},
					10
				);
				return;
			}
			save([...rv_images(grid_row.doc), file.file_url]);
		},
	});
	// Frappe's dialogs close an open table row when they close; the size's row stays open here
	if (uploader.dialog) uploader.dialog.keep_grid_form_open = true;
}

function rv_add_style() {
	if (document.getElementById("rv-variety-images-style")) return;
	const style = document.createElement("style");
	style.id = "rv-variety-images-style";
	style.textContent = `
		.rv-variety-images-list { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 12px; }
		.rv-variety-image { width: 120px; margin: 0; cursor: grab; }
		.rv-variety-image a { display: flex; align-items: center; justify-content: center; height: 120px; overflow: hidden;
			border: 1px solid var(--border-color); border-radius: var(--border-radius-md); background: var(--control-bg); }
		.rv-variety-image img { max-width: 100%; max-height: 100%; object-fit: contain; }
		.rv-variety-image figcaption { display: flex; align-items: center; gap: 4px; margin-top: 6px; }
		.rv-variety-image-number { margin-right: auto; color: var(--text-muted); font-size: var(--text-sm); }
		.rv-variety-image.sortable-ghost { opacity: 0.4; }
	`;
	document.head.appendChild(style);
}
