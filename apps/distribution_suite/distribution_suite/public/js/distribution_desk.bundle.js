import Picker from '../../../../frappe/frappe/public/js/frappe/color_picker/color_picker';
import { accentTokens } from './theme_colour.mjs';

/* Native Desk controls: presentation only; Frappe retains routes and permissions. */
(() => {
	const colours = { savtech: 'Savtech', orange: 'Orange', pink: "Rose", violet: "Violet", blue: "Ocean", teal: "Teal", amber: "Amber", slate: "Slate" };
	const company_colour = frappe.boot?.distribution_default_colour;
	const colour_key = "distribution-colour:" + (frappe.session?.user || "guest") + (company_colour ? ':' + company_colour : '');
	let selected_colour = 'pink';
	let colour_loaded = false;
	let $colour_content;
	function apply_colour(value) {
		const tokens = accentTokens(value, document.documentElement.dataset.theme === 'dark');
		selected_colour = tokens || Object.hasOwn(colours, value) ? value : 'pink';
		document.body.dataset.distributionColour = tokens ? 'custom' : selected_colour;
		for (const [name, key] of Object.entries({accent:'accent', 'accent-ink':'ink', 'accent-soft':'soft', 'on-accent':'foreground'})) {
			if (tokens) document.body.style.setProperty('--distribution-' + name, tokens[key]);
			else document.body.style.removeProperty('--distribution-' + name);
		}
	}
	new MutationObserver(() => { if (colour_loaded) apply_colour(selected_colour); }).observe(document.documentElement, {attributes:true, attributeFilter:['data-theme']});
	function colour_content() {
		// Native Picker owns document drag listeners and has no destroy method.
		if ($colour_content) return $colour_content;
		const $content = $('<div class="distribution-colour-content"></div>');
		$('<h5></h5>').text(__('Theme colour')).appendTo($content);
		const $choices = $('<div class="distribution-colour-choices" role="group"></div>').attr("aria-label", __("Theme colour"));
		function choose(value) {
			apply_colour(value);
			try { localStorage.setItem(colour_key, selected_colour); } catch (_) { /* Session still works without storage. */ }
			$choices.find('button').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.colour === selected_colour)));
		}
		for (const [value, label] of Object.entries(colours)) {
			$('<button type="button" class="btn btn-default distribution-colour-choice"></button>')
				.attr({"data-colour": value, "aria-pressed": String(document.body.dataset.distributionColour === value)})
				.append($('<span class="distribution-colour-dot" aria-hidden="true"></span>').attr("data-colour", value))
				.append($('<span></span>').text(__(label))).on("click", () => {
					choose(value);
					$hex.val(getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim());
					picker.set_color($hex.val()); picker.refresh();
				}).appendTo($choices);
		}
		$content.append($choices);
		$('<label for="distribution-custom-colour"></label>').text(__('Custom colour')).appendTo($content);
		const $hex = $('<input id="distribution-custom-colour" class="form-control" type="text" spellcheck="false" maxlength="7" placeholder="#2563eb">')
			.val(getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim()).appendTo($content);
		const $picker = $('<div class="distribution-native-picker"></div>').appendTo($content);
		const picker = new Picker({parent:$picker[0], color:$hex.val(), swatches:[]});
		picker.on_change = value => { $hex.val(value); $hex.removeAttr('aria-invalid'); choose(value); };
		$hex.on('input', () => {
			const value = $hex.val();
			const valid = !!accentTokens(value, false);
			$hex.attr('aria-invalid', String(!valid));
			if (valid) { choose(value); picker.set_color(value); picker.refresh(); }
		});
		$content.data('picker', picker);
		$colour_content = $content;
		return $content;
	}
	// Frappe Charts swaps its SVG during entry animation. Resizing the native
	// sidebar in that interval makes ResizeObserver remove a detached SVG.
	// Keep the native chart factory/data/interactions, using its static-render options.
	if (frappe.Chart && !frappe.Chart.distribution_static) {
		frappe.Chart = class extends frappe.Chart {
			static distribution_static = true;
			constructor(parent, options) {
				super(parent, { ...options, ...(options.type === 'percentage' ? {height:200, barOptions:{...options.barOptions, height:8}} : {}), animate: false, disableEntryAnimation: true });
			}
		};
	}
	function setup() {
		if (!frappe.app?.sidebar) return;
		$(document.body).addClass("distribution-desk");
		if (!colour_loaded) {
			let saved = company_colour || "pink";
			try { saved = localStorage.getItem(colour_key) || saved; } catch (_) { /* Default colour. */ }
			apply_colour(saved);
			colour_loaded = true;
		}
		// The native sidebar is not constructed until the company's setup wizard finishes.
		if (!frappe.boot.setup_complete || !frappe.app.sidebar.wrapper || document.getElementById("distribution-dock")) return;
		const $tools = $('<div id="distribution-dock" class="distribution-desk-tools"></div>')
			.appendTo(document.body);
		const $handle = $('<button type="button" class="distribution-tools-handle" aria-controls="distribution-tools-panel" aria-expanded="false"></button>')
			.text(__("Workspace controls")).attr("title", __("Workspace controls")).appendTo($tools);
		const $panel = $('<div id="distribution-tools-panel" class="distribution-tools-panel" role="group"></div>')
			.attr("aria-label", __("Workspace controls")).appendTo($tools);
		let pinned = false;
		let colour_menu;
		let close_timer;
		function set_open(open) {
			clearTimeout(close_timer);
			$tools.toggleClass("is-open", open);
			$handle.attr("aria-expanded", String(open));
			$panel.prop("inert", !open);
		}
		set_open(false);
		$tools.on("mouseenter", () => set_open(true));
		$tools.on("mouseleave", () => {
			// Allow a diagonal pointer journey from the narrow handle into the wider panel.
			close_timer = setTimeout(() => {
				if (!pinned && !colour_menu?.is_open && !$tools[0].contains(document.activeElement) && !$tools.is(":hover")) set_open(false);
			}, 220);
		});
		$tools.on("focusin", () => set_open(true));
		$tools.on("focusout", (event) => {
			if (event.relatedTarget && $tools[0].contains(event.relatedTarget)) return;
			// Blur can momentarily focus body before the next toolbar button gets focus.
			setTimeout(() => {
				if (!pinned && !colour_menu?.is_open && !$tools[0].contains(document.activeElement) && !$tools.is(":hover")) set_open(false);
			}, 0);
		});
		$handle.on("click", () => { pinned = !pinned; set_open(pinned); });
		$tools.on("keydown", (event) => {
			if (event.key === "Escape") {
				pinned = false;
				$handle.trigger("focus");
				set_open(false);
				event.stopPropagation();
			}
		});
		$(document).on("pointerdown.distributionDesk", (event) => {
			if (!$tools[0].contains(event.target) && !colour_menu?.panel?.contains(event.target)) { pinned = false; set_open(false); }
		});
		function button(label, icon, action, class_name = "") {
			const $button = $('<button type="button" class="distribution-tool"></button>')
				.addClass(class_name).attr({ title: __(label), "aria-label": __(label) });
			$button.append(frappe.utils.icon(icon, "sm"));
			$('<span></span>').text(__(label)).appendTo($button);
			return $button.on("click", action).appendTo($panel);
		}
		button("Sidebar", "panel-left", () => {
			const rail_toggle = document.querySelector(".distribution-rail-toggle");
			if (rail_toggle) rail_toggle.click();
			else frappe.app.sidebar.toggle_width();
		}, "sidebar-toggle-btn");
		if (frappe.boot.desk_settings?.search_bar) {
			button("Search", "search", () => frappe.app.awesome_bar?.open());
		}
		button("Theme", "sun", () => {
			frappe.theme_switcher = new frappe.ui.ThemeSwitcher();
			frappe.theme_switcher.show();
		});
		colour_menu = new frappe.ui.Popover({
			trigger: button('Colours', 'palette', () => {}), content: colour_content,
			side:'bottom', align:'center', offset:8, css_class:'distribution-colour-popover',
			on_open(menu) {
				set_open(true);
				menu.panel.setAttribute('aria-label', __('Theme colour'));
				const value = getComputedStyle(document.body).getPropertyValue('--distribution-accent').trim();
				$colour_content.find('input').val(value).removeAttr('aria-invalid');
				$colour_content.data('picker').set_color(value);
				$colour_content.data('picker').refresh();
			},
		});

		// A DocType capability is only a UI hint. Every list/form still checks server access.
		if (!frappe.model.can_read("Company")) return;
		const $company = button("Companies", "building-2", () => company_dialog(false), "distribution-company");
		const $mark = $('<span class="distribution-company-mark" aria-hidden="true"></span>').text("C");
		$company.find("svg").replaceWith($mark);
		if (frappe.model.can_write("Company")) {
			button("System Administration", "settings", () => company_dialog(true), "distribution-admin");
		}

		function local_logo(value) {
			if (typeof value !== "string" || !value.startsWith("/")) return null;
			try {
				const url = new URL(value, window.location.origin);
				if (url.origin !== window.location.origin || url.search || url.hash) return null;
				if (/^\/(?:private\/)?files\/[^/]/.test(url.pathname)) return url.href;
			} catch (_) { /* Invalid paths use initials. */ }
			return null;
		}
		function show_company(company) {
			const name = company?.name || __("Companies");
			$company.find("span:not(.distribution-company-mark)").text(name);
			$company.attr({ title: name, "aria-label": name });
			const initials = name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
			$mark.empty().text(initials || "C");
			const logo = local_logo(company?.company_logo);
			if (logo) {
				const $image = $('<img alt="">').attr("src", logo);
				$image.on("error", () => $mark.empty().text(initials || "C"));
				$mark.empty().append($image);
			}
		}
		let company_refresh = 0;
		async function company_list(args) {
			// Use the same native endpoint as db.get_list, retaining its rejected request.
			const response = await frappe.call({
				method: "frappe.desk.reportview.get_list",
				type: "GET",
				args: { doctype: "Company", ...args },
			});
			if (response.exc || !Array.isArray(response.message)) throw new Error("Company lookup failed");
			return response.message;
		}
		async function refresh_company() {
			const refresh = ++company_refresh;
			show_company(null);
			try {
				const default_company = frappe.defaults.get_user_default("Company") || frappe.defaults.get_user_default("company");
				const args = { fields: ["name", "company_logo"], page_length: 2 };
				if (default_company) { args.filters = { name: default_company }; args.page_length = 1; }
				const companies = await company_list(args);
				if (refresh === company_refresh) show_company(companies?.length === 1 ? companies[0] : null);
			} catch (_) {
				if (refresh === company_refresh) show_company(null);
			}
		}
		async function company_dialog(administration) {
			const dialog = new frappe.ui.Dialog({
				title: __(administration ? "System Administration" : "Companies"),
				fields: [{ fieldtype: "Link", fieldname: "company", label: __("Company"), options: "Company" }],
				primary_action_label: __("Open Company"),
				primary_action(values) {
					if (!values.company) return;
					dialog.hide();
					frappe.set_route("Form", "Company", values.company);
				},
			});
			$('<p class="text-muted"></p>').text(__(frappe.model.can_write("Company")
				? "Open a company to manage its profile and logo."
				: "Open a company to view its profile.")).prependTo(dialog.$body);
			if (administration) $('<h5></h5>').text(__("Company Settings")).prependTo(dialog.$body);
			// Keep shortcuts above the Link field so its native suggestion menu cannot cover them.
			const $links = $('<div class="distribution-company-links"></div>').insertBefore(dialog.fields_dict.company.$wrapper);
			dialog.show();
			try {
				const companies = await company_list({ fields: ["name"], page_length: 20, order_by: "name asc" });
				for (const company of companies || []) {
					$('<a></a>').attr("href", frappe.utils.get_form_link("Company", company.name))
						.text(company.name).on("click", () => dialog.hide()).appendTo($links);
				}
			} catch (_) {
				$('<p class="text-muted"></p>').text(__("Company links could not be loaded. Use the Company field to search."))
					.appendTo($links);
			}
		}
		refresh_company();
		// Re-entering Desk after editing Company refreshes the native saved logo.
		$(document).on("page-change.distributionDeskCompany", refresh_company);
	}
	// app_ready fires inside Application's constructor, before frappe.app is assigned.
	$(document).on("app_ready.distributionDesk page-change.distributionDesk", () => queueMicrotask(setup));
	$(function () { queueMicrotask(setup); });
})();
