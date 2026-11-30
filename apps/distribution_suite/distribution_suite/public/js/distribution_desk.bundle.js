import Picker from '../../../../frappe/frappe/public/js/frappe/color_picker/color_picker';
import { accentTokens, brandFilter, chartPalette } from './theme_colour.mjs';

/* Native Desk controls: presentation only; Frappe retains routes and permissions. */
(() => {
	const colours = { savtech: 'Savtech', orange: 'Orange', pink: "Rose", violet: "Violet", blue: "Ocean", teal: "Teal", amber: "Amber", slate: "Slate" };
	const company_colour = frappe.boot?.distribution_default_colour;
	const colour_key = "distribution-colour:" + (frappe.session?.user || "guest") + (company_colour ? ':' + company_colour : '');
	const chart_colour_key = "distribution-chart-colours:" + (frappe.session?.user || "guest") + (company_colour ? ':' + company_colour : '');
	let chart_colour_mode = 'theme';
	try { chart_colour_mode = localStorage.getItem(chart_colour_key) === 'random' ? 'random' : 'theme'; } catch (_) { /* Default chart colours. */ }
	document.body.dataset.distributionChartMode = chart_colour_mode;
	function refresh_chart_colours() { window.dispatchEvent(new Event('distribution-chart-appearance')); }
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
		const styles = getComputedStyle(document.body);
		document.documentElement.style.setProperty('--scroll-grip-colour', styles.getPropertyValue('--distribution-accent-ink').trim());
		document.body.style.setProperty('--distribution-brand-filter', selected_colour === 'savtech' ? 'none' : brandFilter(styles.getPropertyValue('--distribution-accent').trim(), selected_colour === 'slate'));
		refresh_chart_colours();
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
		$('<h5></h5>').text(__('Chart colours')).appendTo($content);
		const $chartChoices = $('<div class="distribution-chart-colour-choices" role="group"></div>').attr('aria-label', __('Chart colours')).appendTo($content);
		for (const [value, label] of [['random','Random colours'],['theme','Match theme']]) {
			$('<button type="button" class="btn btn-default distribution-chart-colour-choice"></button>')
				.text(__(label)).attr({'data-chart-mode':value,'aria-pressed':String(chart_colour_mode === value)})
				.on('click', () => {
					chart_colour_mode = value;
					document.body.dataset.distributionChartMode = value;
					try { localStorage.setItem(chart_colour_key, value); } catch (_) { /* Session choice still works. */ }
					$chartChoices.find('button').each((_, el) => el.setAttribute('aria-pressed', String(el.dataset.chartMode === value)));
					refresh_chart_colours();
				}).appendTo($chartChoices);
		}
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
	frappe.utils.get_chart_palette = chartPalette;
	// Frappe Charts swaps its SVG during entry animation. Resizing the native
	// sidebar in that interval makes ResizeObserver remove a detached SVG.
	// Keep the native chart factory/data/interactions, using its static-render options.
	if (frappe.Chart && !frappe.Chart.distribution_static) {
		frappe.Chart = class extends frappe.Chart {
			static distribution_static = true;
			constructor(parent, options) {
				const palette = chartPalette();
                const default_colours = !options.colors?.length || JSON.stringify(options.colors) === JSON.stringify(palette);
                const semantic = { [__('Sales')]:palette[5], [__('Income')]:palette[0], [__('Purchases')]:palette[2], [__('Expense')]:palette[2], [__('Net Profit/Loss')]:palette[5] };
                const colours = ['pie','donut','percentage'].includes(options.type) ? palette :
                    (options.data?.datasets || []).map((series, i) => semantic[series.name] || palette[i % palette.length]);
                super(parent, { ...options, ...(default_colours && options.type !== 'heatmap' ? {colors:colours} : {}), ...(options.type === 'percentage' ? {height:200, barOptions:{...options.barOptions, height:8}} : {}), animate: false, disableEntryAnimation: true });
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
		let current_company = null;
		function open_company_settings() {
			if (current_company) frappe.set_route("Form", "Company", current_company);
			else frappe.msgprint(__("Current company is not configured for this site."));
		}
		const $company = button("Company settings", "building-2", open_company_settings, "distribution-company");
		const $mark = $('<span class="distribution-company-mark" aria-hidden="true"></span>').text("C");
		$company.find("svg").replaceWith($mark);
		if (frappe.model.can_write("Company")) {
			button("System Administration", "settings", open_company_settings, "distribution-admin");
		}

		function local_logo(value) {
			if (typeof value !== "string" || !value.startsWith("/")) return null;
			try {
				const url = new URL(value, window.location.origin);
				if (url.origin !== window.location.origin || url.search || url.hash) return null;
				if (url.pathname === '/assets/distribution_suite/images/savtech.svg') return url.href;
				if (/^\/(?:private\/)?files\/[^/]/.test(url.pathname)) return url.href;
			} catch (_) { /* Invalid paths leave the logo space empty. */ }
			return null;
		}
		function show_company(company) {
			current_company = company?.name || null;
			const name = company?.name || __("Company settings");
			$company.find("span:not(.distribution-company-mark)").text(name);
			$company.attr({ title: name, "aria-label": name });
			$mark.empty();
			const logo = local_logo(company?.company_logo);
			const $rail_mark = $('.dock-logo .header-logo');
			$rail_mark.empty();
			if (logo) {
				const image_attributes = {src:logo, 'data-company-logo':String(!logo.endsWith('/assets/distribution_suite/images/savtech.svg'))};
				const $image = $('<img alt="">').attr(image_attributes);
				$image.on("error", () => $mark.empty());
				$mark.empty().append($image);
				$('<img alt="">').attr(image_attributes)
					.on('error', function() { $(this).remove(); }).appendTo($rail_mark);
			}
		}
		let company_refresh = 0;
		async function refresh_company() {
			const refresh = ++company_refresh;
			try {
				const response = await frappe.call({method: "distribution_suite.company_scope.get_current_company_info"});
				if (response.exc) throw new Error("Company lookup failed");
				if (refresh === company_refresh) show_company(response.message || null);
			} catch (_) {
				if (refresh === company_refresh) show_company(null);
			}
		}
		refresh_company();
		// Re-entering Desk after editing Company refreshes the native saved logo.
		$(document).on("page-change.distributionDeskCompany", refresh_company);
		frappe.realtime.on('distribution_data_changed', data => {
			if (data?.doctype === 'Company') refresh_company();
		});
		frappe.realtime.on('connect', refresh_company);
	}
	// app_ready fires inside Application's constructor, before frappe.app is assigned.
	$(document).on("app_ready.distributionDesk page-change.distributionDesk", () => queueMicrotask(setup));
	$(function () { queueMicrotask(setup); });
})();
