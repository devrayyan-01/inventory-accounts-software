# Direct company login

The owner superseded the company launcher with separate company URLs and separate production hosting. This milestone removes the local selector only; it does not provision VPS servers or change business data.

Local development shortcut `http://localhost:8090/` and legacy `/companies`, `/desk`, `/login` entries redirect to Company A's login. Company A, Company B and Demo retain their own native login endpoints. The local shortcut configuration is for development, not a production domain mapping.

Image: `inventory-accounts@sha256:340d7de34ef3ea3423e77fe13f0c73583e51b679b42ef3d9dc0160eac4807ff0`.
Recovery/base: `inventory-accounts@sha256:621441a626faa8f14c813d484fd13cda49a2116f61f8fcb472b75f0c5e1c0d6c`, retained as `inventory-accounts:pre-launcher-removal`.

Build with `docker build -f deploy/direct-login.Dockerfile -t inventory-accounts:direct-company-login .` after verifying that local base tag. The layer deletes only the old nginx selector configuration and its static assets, then installs the development redirect configuration. No application bundles or database schemas change. Five existing containers remain; no test containers are created.

Recovery: set the ignored development APP_IMAGE back to the retained recovery digest and apply the existing development Compose files with `up -d --wait`. The recovery image restores the former selector; company databases remain in their existing volumes.

Verification: the new browser regression failed against the former selector, then passed against this image. Four localhost entry routes redirect correctly; three independent login pages load; the retired launcher stylesheet returns 404. Company A login, dashboard, explicit desktop-route bypass and inventory deep link passed with zero launcher requests/browser errors. Company B login preserved its unfinished native setup. Six login assets return HTTP 200. Three direct-entry Node tests passed. Nginx syntax passed; the backend and its database/Redis dependencies are healthy, with five project containers and only frontend port 8090 published. No transaction or schema mutation was part of this change.
