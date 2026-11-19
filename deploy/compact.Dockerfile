# syntax=docker/dockerfile:1
# Layer process supervision onto an already built and verified application image.
ARG APP_BASE
FROM ${APP_BASE}
USER frappe
RUN uv pip install --python /home/frappe/frappe-bench/env/bin/python supervisor==4.3.0
COPY --chown=frappe:0 deploy/runtime /opt/distribution-runtime
RUN chmod 755 /opt/distribution-runtime/start-backend.sh
CMD ["/opt/distribution-runtime/start-backend.sh"]
