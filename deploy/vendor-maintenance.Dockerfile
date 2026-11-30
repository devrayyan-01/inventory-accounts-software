# Local base tag must resolve to sha256:f23fdfc0d3e7120f3deecbd60f984b446294015cac8731af2a8aa438770d79aa.
# Reuse the already built 16.60.1 dependency layer for this incremental update.
FROM inventory-accounts:frappe-maintenance AS maintenance-base
FROM frappe/build@sha256:580cbfae5e4f9b50980994829e79449b46d20d20ad6d68521b8f7858490cc637 AS builder
COPY --from=maintenance-base --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench
USER frappe
WORKDIR /home/frappe/frappe-bench
COPY --chown=frappe:0 deploy/upstream/query-report-load-failure.patch /tmp/query-report-load-failure.patch
RUN test "$(git -C apps/frappe rev-parse HEAD)" = "199a0385c00e572664a099a57a00be6ce7404eeb" \
    && git -C apps/frappe apply --reverse --check /tmp/query-report-load-failure.patch \
    && git -C apps/frappe apply --reverse /tmp/query-report-load-failure.patch \
    && git -C apps/frappe fetch --depth=1 https://github.com/frappe/frappe tag v16.61.0 \
    && git -C apps/frappe checkout --detach 8b19f8c8e334b48e14ecee7231a1a98774c2ebd5 \
    && test "$(git -C apps/frappe rev-parse HEAD)" = "8b19f8c8e334b48e14ecee7231a1a98774c2ebd5" \
    && UV_HTTP_TIMEOUT=30 UV_HTTP_RETRIES=2 uv pip install --python env/bin/python --no-deps \
        'GitPython==3.2.1' 'plutoprint==0.23.0' -e apps/frappe \
    && uv pip check --python env/bin/python
# Keep the vendor lockfile versions and hashes, using npm's canonical registry host.
ENV npm_config_registry=https://registry.npmjs.org
RUN sed -i 's|https://registry.yarnpkg.com/|https://registry.npmjs.org/|g' \
        apps/frappe/yarn.lock apps/frappe/flow/yarn.lock \
    && (cd apps/frappe && yarn install --frozen-lockfile --check-files --network-timeout 30000) \
    && (cd apps/frappe/flow && yarn install --frozen-lockfile --network-timeout 30000) \
    && uv pip install --python env/bin/python --no-deps --reinstall ./apps/frappe/flow/harness \
    && uv pip check --python env/bin/python
RUN git -C apps/frappe apply --check /tmp/query-report-load-failure.patch \
    && git -C apps/frappe apply /tmp/query-report-load-failure.patch \
    && cp -a assets sites/assets \
    && bench set-config -gp socketio_port 9000 \
    && bench build --apps frappe,erpnext,distribution_suite \
    && env/bin/python -c "import frappe,json; assert frappe.__version__ == '16.61.0'; m=json.load(open('sites/assets/assets.json')); assert all(k in m for k in ('desk.bundle.js','report.bundle.js','login.bundle.css','distribution_realtime.bundle.js','navigation_details.bundle.js'))" \
    && cp -a sites/assets/. assets/ \
    && rm -rf sites/assets

FROM maintenance-base
COPY --from=builder --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench
USER frappe
RUN env/bin/python -c "import cv2, erpnext, frappe, onnxruntime, plutoprint; assert (frappe.__version__, erpnext.__version__) == ('16.61.0', '16.55.0')"
