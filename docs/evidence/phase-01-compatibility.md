# Phase 1 compatibility evidence

Observed 13 November 2026. Exact public refs and container manifest digests are in `deploy/versions.lock.json`.

- Reviewed the pinned Frappe Docker README, Compose, MariaDB/Redis overrides, custom/layered Containerfiles, entrypoints and MIT license before adapting them.
- ERPNext 16.55.0 declares Frappe >=16.55.0,<17 and Python >=3.14. Frappe 16.56.0 declares Python >=3.14,<3.15 and Node >=24. The selected source pair meets these declarations.
- The bootstrap Docker build succeeded, including native Frappe/ERPNext asset builds. Dockerfile assertions verify both source commits after checkout; a moved tag fails the build.
- Observed inside the image: Python 3.14.10, Node 24.22.3, Bench 5.31.1. `bench version` in the running backend reported Frappe 16.56.0 (49789a1) and ERPNext 16.55.0 (8e10a34).
- The pinned database image reports MariaDB 11.8.9; Redis reports 8.6.8. Both Redis services and MariaDB passed their container health checks.
- Nine long-running application/infrastructure containers started; the configurator exited successfully. Only the frontend publishes a host port: 127.0.0.1:8090. MariaDB/Redis port listings without a host mapping are internal ports.
- The initial shell probe used `bash -lc`, which reset the image's Node PATH. Repeating through the image's normal PATH (`bash -c`) observed Node 24.22.3. No runtime image change was needed.
- Native `bench new-app distribution_suite --no-git` generated and built the skeleton successfully. It is application infrastructure only; no distribution business behavior is implemented by this skeleton.

Business posting, authenticated site isolation and restoration acceptance subsequently passed; see the separate native-flow, sites and restore evidence. Container health and dependency declarations alone do not establish those outcomes.

Rebuilds pin source commits and base images, but upstream dependency resolution still includes ranges and Git-based dependencies. Preserve the resulting application digest for deployment; do not claim byte-identical rebuilds from the Dockerfile alone.
