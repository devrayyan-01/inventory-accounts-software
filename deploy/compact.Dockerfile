# syntax=docker/dockerfile:1
# Layer process supervision onto an already built and verified application image.
ARG APP_BASE
FROM ${APP_BASE}
USER frappe
RUN uv pip install --python /home/frappe/frappe-bench/env/bin/python supervisor==4.3.0
COPY --chown=frappe:0 deploy/runtime /opt/distribution-runtime
COPY --chown=frappe:0 deploy/launcher /opt/company-launcher
# Keep frappe.conf first: it is the default server for all tenant hosts.
COPY --chown=frappe:0 deploy/launcher/company-launcher.conf /etc/nginx/conf.d/zz-company-launcher.conf
RUN chmod 755 /opt/distribution-runtime/start-backend.sh
CMD ["/opt/distribution-runtime/start-backend.sh"]
