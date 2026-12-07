# Functional and live-update acceptance plan

> Execute within the existing phase-01 worktree using the installed debugging, test-driven-development, review and verification workflows. Existing phased implementation and the owner's 17 November request authorise this work.

**Goal:** Verify the agreed distributor workflows end to end and make affected authorised views refresh after successful changes.

**Architecture:** Retain native Frappe documents, posting, permissions and UI. Use the custom app for confirmed subscription readiness and permission-checked read refreshes. Preserve separate sites, unsaved work, native accounting controls and the single Docker gateway.

**Stack:** ERPNext 16.55.0, Frappe 16.56.0, Python, native Desk JavaScript, Socket.IO, existing Docker services. No new dependency or separate frontend.

**Spec:** [Developer handoff](../../reference/developer-handoff.md), [phased plan](2026-11-12-complete-project-plan.md), and the owner's requirement that relevant changes update automatically after each successful transaction. Drafts do not post accounting/inventory. Human approvals and actual bank execution retain their controls.

## 1. Reliable live subscription and catch-up

Observed: two isolated two-context checks missed a Customer list event after navigation; a third passed. Socket logs contain failed native permission requests. Native subscriptions do not acknowledge room readiness, and a native ListView can leave a room used by other read views. The current client also resubscribes to every business doctype on navigation/focus.

- [ ] Add a whitelisted `distribution_suite.realtime.subscription_doctypes()` returning only the server allowlist intersected with the authenticated System User's native read permissions. No caller-selected user, site or room.
- [ ] Add `apps/distribution_suite/realtime/handlers.js`: one native authenticated backend request per subscription, join dedicated `distribution:doctype:<name>` rooms, then acknowledge success. Deny Guest/Website User, clear stale own rooms, bound request time, and coalesce concurrent requests. Never join site-wide rooms for custom hints.
- [ ] Publish existing after-commit hints to those dedicated rooms. Retain doctype-only payloads, transaction deduplication and rollback suppression.
- [ ] Change `public/js/distribution_realtime.bundle.js` to await acknowledgement, retry transient failures with bounded backoff, and catch up after successful join/reconnect. Remove shared native-room ownership workarounds. Retain native document/list events.
- [ ] Catch up visible native lists through their own refresh method, preserving filters and respecting active filter edits/bulk selection. Leave unsaved forms intact. Keep existing chart/report/tree refresh paths.
- [ ] Tests first: denied permissions never join; failed backend checks never acknowledge success; acknowledgement occurs after room join; repeated subscribe coalesces; reconnect ignores stale acknowledgement; successful readiness refreshes a list; active edits/bulk selection defer it; failed transactions emit no hint.
- [ ] Run host Python/Node checks and `tests/acceptance/live_read_views.py` on an exact isolated image. Exercise failure/recovery, navigation, actual displayed values and native read permissions. No synthetic transactions on company A/B.

## 2. Whole agreed application coverage

Produce a checked evidence matrix for every curated navigation entry, tracing its form/action, native posting, report dependencies, event trigger and permission boundary. Distinguish source-inspected, runtime-verified, incomplete and business-configuration-dependent behavior.

| Area | Acceptance coverage |
| --- | --- |
| Dashboard | Fresh financial/inventory values, expiry/reorder alerts, filters, reconnect and hidden-tab catch-up; identify custom/prepared widgets separately. |
| Sales | Quotation/order, batch-aware delivery challan, invoice, returns/credit notes, receipt allocation, customer balance and credit controls. |
| Purchases | Order, receipt/GRN, supplier invoice, returns/debit notes, supplier payment/allocation and payable balance. |
| Inventory | Product images, units, batch/expiry, quantity/value, transfer, opening/count adjustment, quarantine/expired handling and recall traceability. |
| Accounts | Opening/capital, journals/expenses, payment instruments, reconciliation, period closing and balanced posting. |
| Reports | Trial balance, balance sheet, profit/loss, cash flow, ledgers, ageing, sales/purchase/margin and batch inventory/expiry; filters/export/print and fresh data. |
| System Administration | Company/profile/logo/settings, member capabilities, feature restrictions, approvals and provider oversight; use Phase 2 access plan for unfinished boundaries. |

- [ ] Re-run native synthetic transaction and statement reconciliation on the new exact image.
- [ ] Verify a real submitted transaction changes the displayed affected totals in a second session, then cancellation restores the expected balances, only on isolated synthetic fixtures.
- [ ] Document uncovered or missing business features with concrete source/test evidence and map each to the existing delivery phase. Do not call an exposed native link proof of the complete business requirement.
- [ ] Prepared reports and arbitrary custom methods require explicit safe refresh integration; record these as gaps until implemented and tested. Never silently execute arbitrary custom write methods as background refreshes.

## 3. Verified milestone and continuation

- [ ] Finish the pending static sidebar, Savtech logo, compact popup and chart-colour milestone; preserve the reviewed source and tests already in progress.
- [ ] Independent code review, focused Graphify refresh, scoped secret scan, image/recovery verification, isolated browser checks, then authorised local rollout and post-rollout checks.
- [ ] Update evidence, image lock and affected project memory; commit and push the verified feature-branch milestone.
- [ ] Continue outstanding capabilities through the established phase plans. No production readiness claim until client permissions, isolation, operational workflows and deployment gates pass.
