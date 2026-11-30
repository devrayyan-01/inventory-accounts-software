# Company directory and local provisioning

**Goal.** Everyone can open the launcher and choose a company. An operator can create a new company from the launcher. A newly created company appears automatically and has its own native sign-in, database and site files.

**Design.** Restore the original standalone launcher design at `localhost:8090`. Nginx serves a read-only JSON directory containing company names and local site hostnames. Company cards open the native login at the company's own hostname. A local operator form at `127.0.0.1:8092` uses a separate operator password. The workstation process runs the existing Docker/bench provisioning workflow and writes the directory only after successful site and distribution app installation. This keeps database administration credentials in the workstation operator process. The existing five Docker services remain sufficient.

- [x] Restore the original layout and render a validated company directory. Default entries are Savtech and Company B. Demo and Acceptance are fixtures outside the company list. Keep direct company URLs usable.
- [x] Add a local administrative form that accepts company name, unique slug, and a company Administrator password. Require operator authentication, verify same-origin form submission, validate input and refuse hostname reuse. Use native site setup through the existing backend. Publish a company card using atomic file replacement after the app is installed.
- [x] Run focused registry, form and Compose checks. Verify ordinary users can open the directory without signing in and that cards open distinct native login pages. Exercise provisioning against one explicitly labeled disposable site and retain evidence of the separate database and credentials.
- [x] Build the launcher as a small layer over the verified baseline. Deploy to the local gateway and start the workstation operator form. Update the runbook and current project memory. Preserve existing company data and unrelated staged work.
