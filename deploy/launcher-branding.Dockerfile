# Apply the current launcher and Desk assets to a verified local base.
ARG APP_BASE=inventory-accounts:launcher-appearance-20261130
FROM ${APP_BASE} AS company-branding
USER frappe
COPY --chown=frappe:0 deploy/launcher/ /opt/company-launcher/
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/theme_colour.mjs /opt/company-launcher/theme_colour.mjs
COPY --chown=frappe:0 deploy/launcher/company-launcher.conf /etc/nginx/conf.d/zz-local-entry.conf
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/hooks.py apps/distribution_suite/distribution_suite/company_branding.py apps/distribution_suite/distribution_suite/
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/templates/includes/splash_screen.html apps/distribution_suite/distribution_suite/templates/includes/splash_screen.html
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/css/scroll_grips.css apps/distribution_suite/distribution_suite/public/css/login.css apps/distribution_suite/distribution_suite/public/css/

FROM company-branding AS desk-appearance
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs apps/distribution_suite/distribution_suite/public/js/distribution_desk.bundle.js apps/distribution_suite/distribution_suite/public/js/navigation_details.bundle.js apps/distribution_suite/distribution_suite/public/js/distribution_navigation.bundle.js apps/distribution_suite/distribution_suite/public/js/
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/css/distribution_desk.bundle.css apps/distribution_suite/distribution_suite/public/css/navigation_details.bundle.css apps/distribution_suite/distribution_suite/public/css/
RUN cp -a assets sites/assets \
    && bench build --app distribution_suite \
    && env/bin/python -c "import json; m=json.load(open('sites/assets/assets.json')); assert all(k in m for k in ('desk.bundle.js','distribution_desk.bundle.js','distribution_desk.bundle.css','distribution_navigation.bundle.js','navigation_details.bundle.js','navigation_details.bundle.css'))" \
    && cp -a sites/assets/. assets/ \
    && rm -rf sites/assets
