# syntax=docker/dockerfile:1
# Adapted from frappe/frappe_docker 85ad653360e4670c2e885c4283d293e7b9efeda9.
# Upstream license and unchanged entrypoint scripts are in deploy/upstream/.
FROM frappe/build@sha256:580cbfae5e4f9b50980994829e79449b46d20d20ad6d68521b8f7858490cc637 AS builder
USER frappe
RUN python -c "import sys; assert sys.version_info[:2] == (3, 14)" \
    && node -e "if (Number(process.versions.node.split('.')[0]) < 24) process.exit(1)"
RUN --mount=type=secret,id=apps_json,target=/opt/frappe/apps.json,uid=1000,gid=0,required=true \
    bench init --apps_path=/opt/frappe/apps.json \
      --frappe-branch=v16.56.0 --frappe-path=https://github.com/frappe/frappe \
      --no-procfile --no-backups --skip-redis-config-generation --verbose \
      /home/frappe/frappe-bench \
    && cd /home/frappe/frappe-bench \
    && test "$(git -C apps/frappe rev-parse HEAD)" = "49789a1711d4dde2be9c6888efe35651465f4b64" \
    && test "$(git -C apps/erpnext rev-parse HEAD)" = "8e10a348daaa93853de8c36dc55ec789a440c219" \
    && echo "{}" > sites/common_site_config.json \
    && chmod -R g=u /home/frappe/frappe-bench

FROM frappe/base@sha256:5c736d38fc4fc118831e90a1e4f424b127d47665bf4ce280cbe0c331c4f24943 AS runtime
COPY --from=builder --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench
USER frappe
WORKDIR /home/frappe/frappe-bench
COPY --chown=frappe:0 apps/distribution_suite /home/frappe/frappe-bench/apps/distribution_suite
RUN uv pip install --python env/bin/python -e apps/distribution_suite \
	&& printf '\ndistribution_suite\n' >> sites/apps.txt \
    && bench build --app distribution_suite \
    && test -f sites/assets/distribution_suite/images/erp-system.svg \
    && chmod -R g=u apps/distribution_suite
RUN cp -r sites/assets assets && rm -rf sites/assets
USER root
COPY --chmod=755 deploy/upstream/main-entrypoint.sh /usr/local/bin/entrypoint.sh
COPY --chmod=755 deploy/upstream/start.sh /usr/local/bin/start.sh
USER frappe
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["start.sh"]
