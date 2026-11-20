# Local integration image; verify base tag against versions.lock.json before use.
FROM inventory-accounts:direct-company-login
USER frappe
COPY --chown=frappe:0 apps/distribution_suite/distribution_suite /home/frappe/frappe-bench/apps/distribution_suite/distribution_suite
COPY --chown=frappe:0 apps/distribution_suite/realtime /home/frappe/frappe-bench/apps/distribution_suite/realtime
COPY --chown=frappe:0 deploy/upstream/query-report-load-failure.patch /tmp/query-report-load-failure.patch
RUN git -C apps/frappe apply --check /tmp/query-report-load-failure.patch \
    && git -C apps/frappe apply /tmp/query-report-load-failure.patch \
    && cp -a assets sites/assets \
    && bench build --apps frappe,distribution_suite \
    && env/bin/python -c "import json; m=json.load(open('sites/assets/assets.json')); assert all(k in m for k in ('frappe-web.bundle.js','desk.bundle.js','report.bundle.js','login.bundle.css','distribution_realtime.bundle.js','navigation_details.bundle.js'))" \
    && cp -a sites/assets/. assets/ \
    && rm -rf sites/assets
