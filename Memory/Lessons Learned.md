---
type: lessons-learned
project: "Inventory Accounts Software"
updated: 2026-11-14
---

# Inventory Accounts Software Lessons Learned

- Verify resolved Compose project name and published port before applying an image. The development overlay overrides the project even with a test env file; use the matching test overlay. A mismatch was caught and reversed without schema/business-data changes during the simplified-Desk work.
- Native boot extensions run before top-level setup_complete is assigned. Use sysdefaults.setup_complete as fallback so incomplete setup remains untouched and completed sites receive navigation.
- Native dock refresh can detach the clicked element before document click-away handlers run. Test mobile opening; use the composed event path to identify clicks inside navigation.
- Native Dashboard.refresh rebuilds/appends widget groups. Refresh existing widgets for a Refresh All action; verify counts remain stable after repeated refreshes.
