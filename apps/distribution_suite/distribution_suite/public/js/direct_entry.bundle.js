/* Enter the curated app before the asynchronous native launcher can start loading. */
(() => {
    if (!frappe.boot?.distribution_navigation) return;
    const pageview = frappe.views.pageview;
    const show = pageview.show;
    pageview.show = function (name, ...args) {
        if (!name || name === "desktop") {
            const target = frappe.app?.sidebar?.module_landing_route(frappe.boot.home_shell);
            if (target) {
                frappe.route_flags.replace_route = true;
                return frappe.set_route(target);
            }
        }
        return show.call(this, name, ...args);
    };
})();
