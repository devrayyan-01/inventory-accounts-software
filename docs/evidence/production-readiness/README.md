# Local multi-user readiness review ? 20 November 2026

Open [report.html](report.html) for the searchable, offline HTML report. [results.json](results.json) is its reviewed scoring input. The report contains 87 requirement rows (84 applicable and three excluded), plus 294 supporting observations. Supporting observations do not add score credit.

**Release decision: not cleared for production.** This is a bounded local assessment of the retained inventory/accounting product, not exhaustive upstream-module coverage or certification. The tested image is `inventory-accounts@sha256:0dec2fc1d675438e5d0adfad5a9f32e565970b20fcbc08688658f948b4525ce1`; application source milestone is `a2ce3fb748eadd4b37aaa6ebabb456b9df9d3758`. This report milestone changes tests and evidence, not the deployed app.

## Actual users and activity

Twelve synthetic accounts were created on the existing acceptance site and all twelve signed in successfully. Four distinct sessions performed a synchronized read. Two browser agents exercised one user per role for detailed UI and draft scenarios. This is neither twelve people using every function nor a load-capacity benchmark.

| Cohort | Accounts | Native roles | What this establishes |
| --- | ---: | --- | --- |
| Admin baseline | 3 | Sales User, Stock User, Accounts User | Combined business-role behavior; no System Manager or completed Company Admin profile |
| Sales | 3 | Sales User | Native sales access and selected Customer/Quotation/Order draft workflows |
| Warehouse | 3 | Stock User | Native inventory access and selected Stock Entry draft workflow |
| Accounts | 3 | Accounts User | Native finance access and selected Journal/Payment/Invoice draft workflows |

The proposed operational v2 capability policy is not installed. Missing desired access, default cost exposure and overbroad intended approval capabilities are product-profile gaps. They do not establish an upstream framework vulnerability.

[HTTP persona evidence](http-personas.json) records 56 results. [Sales/inventory evidence](sales-inventory.json) records 60; [Accounts/Admin evidence](accounts-admin.json) records 114; [operator catalogue](operator-catalogue.json) records 59 native entries; [authentication controls](authentication.json) records five bounded cases. The role agents used native forms and API calls; some form values were populated programmatically before native Save. Opening a page, checking a permission, and submitting a transaction are different evidence types.

All twelve users and their sessions were removed after the probes. Agent-owned drafts and master records were removed with exact-name, site and ownership checks; [cleanup.json](cleanup.json) records the outcome. Company A/B/Demo business records were not used for persona writes. No Docker containers were added.

## Most important gaps

- Complete and test the operational Company Admin/member profiles, optional cost access, approvals, purchased-feature restrictions and export controls at the server boundary.
- Resolve denied required staff routes and the recorded browser errors; the original Accounts Payment Entry form timeout did not recur in a [focused recheck on the same image](payment-form-recheck.json).
- Site-wide rate limiting is not configured on A/B/Demo. Native login thresholds are configured separately; no saturation or lockout-threshold experiment was performed.
- Prepared report snapshots/custom widgets and all final staff workflows lack complete live-update acceptance.
- Complete the untested workflows listed in the HTML, including opening imports, instrument lifecycle, recalls, alerts, credit/discount policies and final report/print reconciliation.
- Production domains, HTTPS, off-server backups, exact-image restoration, realistic capacity, monitoring, legal/business configuration and accountant pilot acceptance remain blocked or untested. No hosting exists yet.

## Reproduce the report

From this worktree:

```powershell
py -3 scripts/readiness_report.py docs/evidence/production-readiness/results.json docs/evidence/production-readiness/report.html
py -3 -m unittest discover -s tests -p test_readiness_report.py
py -3 -B tests/acceptance/readiness_report_ui.py
```

The fresh [host checks](host-verification.json) passed 110 Python and 40 JavaScript cases. These are code checks, not proof of every production workflow.

The renderer is dependency-free and uses no remote resources. Browser checks use the installed Playwright/Edge and only open the local HTML. The app acceptance runners require the existing synthetic site; their cleanup guards must remain enabled. Do not run persona fixtures on a real company site.

Skills applied: Security Audit for source-led boundary review; Graphify for source relationships; systematic-debugging and test-driven-development for reproduced defects; Matt Pocock TDD for the report scoring regression; dispatching-parallel-agents for independent persona/review work; Impeccable for report polish; verification-before-completion for evidence and milestone claims. The independent security audit is in progress and tracked separately from functional acceptance evidence.
