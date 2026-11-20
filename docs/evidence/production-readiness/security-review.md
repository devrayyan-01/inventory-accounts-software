# Defensive security review checkpoint

The review uses the pinned source and baseline image recorded in [the readiness report](report.html). It reviewed 18 scoped areas across authentication, permissions, reports, real-time updates, file handling, accounting and deployment. The independent coverage check reopened the saved-report and attachment list permission area. The full audit remains open.

Source reviewers identified six leads concerning native record sharing, revocation of live document access, live identifiers, real-time process resilience, background-task messages and upload ownership. They remain unconfirmed. Verify policy invariants before changing source or scoring these paths as passed. Keep per-record and current-company restrictions in force during list reads, changes of permissions and background delivery. Require upload state to belong to the authenticated uploader and preserve read authorization for completed files.

Separate functional checks confirmed that the current test role setup grants more access than the intended client policy. The observed gaps include purchase-cost visibility and native posting/cancellation permissions. The required client profiles and general rate limiting remain release gates. Evidence for ordinary login, CSRF and logout checks is in [authentication.json](authentication.json). The synthetic accounts were removed after the simulation.

The follow-up source review found a conditional difference between native list visibility and direct document authorization for Company, Prepared Report and File. Apply the site and owner rules consistently to list results even when sharing is enabled. The direct document hooks still apply independently. Current evidence does not establish production exposure or access to file contents.
