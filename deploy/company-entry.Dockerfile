# Incremental recovery-safe layer; this local tag must resolve to the recovery
# digest recorded in docs/evidence/company-entry.md before building.
FROM inventory-accounts:compact-direct-entry
USER frappe
COPY --chown=frappe:0 deploy/local-entry.conf /etc/nginx/conf.d/zz-local-entry.conf
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/navigation_details.bundle.js apps/distribution_suite/distribution_suite/public/js/navigation_details.bundle.js
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/comment_controls.js apps/distribution_suite/distribution_suite/public/js/comment_controls.js
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/distribution_navigation.bundle.js apps/distribution_suite/distribution_suite/public/js/distribution_navigation.bundle.js
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/product_tags.mjs apps/distribution_suite/distribution_suite/public/js/product_tags.mjs
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/css/navigation_details.bundle.css apps/distribution_suite/distribution_suite/public/css/navigation_details.bundle.css
RUN printf '\napp_include_js.append("navigation_details.bundle.js")\napp_include_css = [app_include_css, "navigation_details.bundle.css"]\n' >> apps/distribution_suite/distribution_suite/hooks.py \
    && cp -a assets sites/assets \
    && bench build --app distribution_suite \
    && env/bin/python -c "import json; m=json.load(open('sites/assets/assets.json')); assert all(k in m for k in ('frappe-web.bundle.js','desk.bundle.js','login.bundle.css','direct_entry.bundle.js','navigation_details.bundle.js','navigation_details.bundle.css'))" \
    && cp -a sites/assets/. assets/ \
    && rm -rf sites/assets
