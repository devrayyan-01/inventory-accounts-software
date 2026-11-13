# Isolated restoration evidence

Observed 13 November 2026. Source: synthetic `acceptance.localhost` in development. Target: fresh `restore.localhost` in `inventory-accounts-test`, with independent network, volumes and generated database/admin credentials. User company sites were not restore targets.

- Native `bench backup --with-files` produced database, public/private archives and site-config backup, generation `20261113_213828-acceptance_localhost`. Database was approximately 987 KiB; public/private archives approximately 10 KiB each.
- Source backup artifacts were copied to ignored access-restricted `.local/backups/acceptance`. The restore operator mounted them read-only and checked that the fixed target contained no Company, Item, GL or Stock Ledger records before invoking native restore.
- Native restore completed in **120.36 seconds** on this workstation, including operator/container startup. Target database configuration remained unchanged. Only the source site encryption key was transferred; the target Administrator password was reset to its separately generated value.
- Native transaction reconciliation and report verification passed on the restored site: stock 70/7,000, bank 18,000, AR 2,500, AP 6,000, profit 1,500, assets and liabilities/equity 27,500; Trial Balance closing debit/credit 30,500 each.
- Private attachment content and ownership matched. The stored encrypted marker decrypted and matched the SHA-256 in that attachment, proving recovery of both encrypted data and its required site key. The marker is on the isolated evaluation account with no API key; it is not an active API credential.
- The complete test stack was restarted without volume deletion and waited for readiness. Restored login succeeded; authenticated private-file download returned 200, anonymous download returned 403. Final post-restart quantity/balance/encryption and installed-app checks are recorded in the phase ledger.

This is a small synthetic recovery rehearsal, not a production recovery-time or recovery-point commitment. It does not yet establish off-host backup custody, automatic rotation, backup-at-rest encryption, alerting or disaster recovery from loss of this workstation. Those belong to deployment hardening.
