# Local company launcher

Open [the launcher](http://localhost:8090/), choose a company, then sign in with that company's account. Savtech and Company B also accept their direct login links. Demo and Acceptance are separate test environments.

Hover over or select the handle at the top of the launcher. **Theme** switches between Light, Dark and Automatic. **Colours** opens the presets and the inline custom picker. The launcher saves these preferences in the current browser.

The company card and startup screen read the site's saved Company Logo. A logo used before sign-in must be a public site file. When a company has no public logo, its name provides the identity.

## Create a company

1. Choose **New Company** from the launcher on the host computer. The linked form uses a separate operator sign-in. The username is `operator`. The local service creates its password in `.local/launcher-admin/operator_password` on first start.
2. Enter the company name, the part of the address between `company-` and `.localhost`, and a password for the new site's `Administrator` account. Wait for the confirmation before leaving the page.
3. Open the new company's login and finish its initial setup, including country, currency and chart of accounts. The launcher loads the updated directory when it opens.

Start the form from the active project worktree with `python -B -m scripts.launcher_admin` if it isn't running. It listens on `127.0.0.1:8092`. Keep the operator password, setup logs and site passwords in the ignored `.local` folders.

Each site has its own database, database user, sign-in and file directories. The host, MariaDB service and application release are shared in the local setup.

## Recovery

If site installation succeeded but the login check or directory write failed, submit the same name, address and password again after the service is healthy. The setup record allows the form to retry publication with the existing site. For a failed installation, inspect the local setup logs and the site's state before changing credential files or retrying.

The public directory is `.local/launcher/companies.json` with a baked-in list of the two initial companies as fallback. Keep a copy of that directory with the local site configuration. The launcher layer does not run schema migrations. The previous frontend image is recorded in the company directory evidence.
