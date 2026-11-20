# Remove the selector without rebuilding or releasing pending app changes.
# Local base tag must resolve to 621441a626faa8f14c813d484fd13cda49a2116f61f8fcb472b75f0c5e1c0d6c.
FROM inventory-accounts:pre-launcher-removal
USER root
RUN rm -f /etc/nginx/conf.d/zz-company-launcher.conf /opt/company-launcher/index.html /opt/company-launcher/launcher.css /opt/company-launcher/company-launcher.conf \
    && rmdir /opt/company-launcher
COPY --chown=frappe:0 deploy/local-entry.conf /etc/nginx/conf.d/zz-local-entry.conf
USER frappe
