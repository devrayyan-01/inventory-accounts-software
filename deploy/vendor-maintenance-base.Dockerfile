# Local base tag must resolve to sha256:49ba605f79516ac9aa65e17b45ed88301d7ba33c1e7c5cc15f77de4cd31a6c7c.
FROM inventory-accounts:vendor-recovery-20261121 AS verified-runtime
FROM frappe/build@sha256:580cbfae5e4f9b50980994829e79449b46d20d20ad6d68521b8f7858490cc637 AS builder
COPY --from=verified-runtime --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench
USER frappe
WORKDIR /home/frappe/frappe-bench
COPY --chown=frappe:0 deploy/upstream/query-report-load-failure.patch /tmp/query-report-load-failure.patch
RUN git -C apps/frappe apply --reverse --check /tmp/query-report-load-failure.patch \
    && git -C apps/frappe apply --reverse /tmp/query-report-load-failure.patch \
    && git -C apps/frappe fetch --depth=1 https://github.com/frappe/frappe tag v16.60.1 \
    && git -C apps/frappe checkout --detach 199a0385c00e572664a099a57a00be6ce7404eeb \
    && test "$(git -C apps/frappe rev-parse HEAD)" = "199a0385c00e572664a099a57a00be6ce7404eeb" \
    && UV_HTTP_TIMEOUT=30 UV_HTTP_RETRIES=2 uv pip install --python env/bin/python -e apps/frappe
RUN bench setup requirements --node frappe
RUN git -C apps/frappe apply --check /tmp/query-report-load-failure.patch \
    && git -C apps/frappe apply /tmp/query-report-load-failure.patch \
    && cp -a assets sites/assets \
    && bench set-config -gp socketio_port 9000 \
    && bench build --apps frappe,erpnext,distribution_suite \
    && env/bin/python -c "import frappe,json; assert frappe.__version__ == '16.60.1'; m=json.load(open('sites/assets/assets.json')); assert all(k in m for k in ('desk.bundle.js','report.bundle.js','login.bundle.css','distribution_realtime.bundle.js','navigation_details.bundle.js'))" \
    && cp -a sites/assets/. assets/ \
    && rm -rf sites/assets

FROM verified-runtime
COPY --from=builder --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench
USER frappe
