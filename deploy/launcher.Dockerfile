# Incremental layer over the currently verified local image.
FROM inventory-accounts:vendor-recovery-20261121
USER frappe
COPY --chown=frappe:0 deploy/launcher/ /opt/company-launcher/
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite/public/js/theme_colour.mjs /opt/company-launcher/theme_colour.mjs
COPY --chown=frappe:0 deploy/launcher/company-launcher.conf /etc/nginx/conf.d/zz-local-entry.conf
