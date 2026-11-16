# Local ERPNext demo

This demonstration uses its own `demo.localhost` site, database, file area, and generated Administrator password in the existing development stack. It does not use Company A, Company B, the acceptance baseline, or the restore site. All names and product pack images are illustrative sample data.

From the active worktree, after the development stack is running:

```powershell
py -3 scripts/create_site.py dev demo.localhost
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site demo.localhost install-app distribution_suite
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site demo.localhost execute "__import__('runpy').run_path('/opt/acceptance/demo_data.py')"
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T backend bench --site demo.localhost execute "__import__('runpy').run_path('/opt/acceptance/demo_dock.py')"
```

The site creation command is one-time and refuses an existing password file. The seed refuses all sites except `demo.localhost`, requires an empty site, and verifies existing demo data instead of posting duplicate ledgers on rerun. For read-only verification:

```powershell
docker compose --env-file .local/dev/compose.env -f deploy/compose.yaml -f deploy/compose.local.yaml exec -T -e DEMO_MODE=verify backend bench --site demo.localhost execute "__import__('runpy').run_path('/opt/acceptance/demo_data.py')"
```

Open `http://demo.localhost:8090/desk/accounts/dashboard-view/Accounts` and log in as `Administrator` using the local ignored `.local/dev/demo.localhost.admin_password` file. Browse **Inventory → Item** for five illustrated pharmaceutical and surgical products, batches, and available quantities. **Buying** contains a submitted receipt and invoice. **Selling** contains a submitted delivery note and invoice. **Accounting** contains the linked receipts/payments and PKR balances. The Accounting workspace's invoice and payment cards use the native submitted records. Demo imagery is original labeled illustration, not a representation of a specific licensed product or medical advice.

The demo Administrator's native dock shows Setup, Accounts, Sales, Purchases and Inventory. Its preference hides seven extra icons from the dock; the modules remain available through ERPNext's module chooser and their permissions are unchanged. The dock script refuses a different site and preserves any later Administrator customization instead of overwriting it.

Verified on 13 November 2026: the seed and a second run returned the same counts (one purchase receipt/invoice, one delivery note/sales invoice, one capital entry, two payments). Five item images loaded in the native Item image view. The Accounts dashboard showed populated native metrics. The script reconciled PKR 45,500 purchased, PKR 7,490 sold, PKR 33,500 payable, PKR 3,990 receivable, PKR 40,615 remaining stock value, and PKR 2,605 profit. Assets of PKR 86,105 equal liabilities of PKR 33,500 plus equity of PKR 50,000 plus profit. This is a demonstration fixture, not a production company profile or tax setup.

## Curated navigation update (14 November)

The shared catalogue now replaces the older demo-only dock preference. Use Inventory > Products (Image view for pictures), Purchases > receiving or supplier invoices, Sales > invoices or delivery challans, and Accounts > receipts/payments. Six business sections plus permitted System Administration replace the earlier native workspace grids. Tutorials, onboarding videos and unrelated module links are omitted; financial demo records remain unchanged. See native-desk.md.
