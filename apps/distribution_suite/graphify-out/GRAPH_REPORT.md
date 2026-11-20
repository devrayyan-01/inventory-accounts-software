# Graph Report - distribution_suite  (2026-11-20)

## Corpus Check
- 38 files · ~16,981 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 8 file(s) not represented in the graph (top: (none) 4, .css 3, .csv 1)

## Summary
- 219 nodes · 333 edges · 28 communities (12 shown, 16 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f4417262`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- company_scope.py
- report_scope.py
- navigation_details.bundle.js
- hooks
- fixture.py
- distribution_realtime.bundle.js
- distribution_navigation.bundle.js
- distribution_suite/README.md
- setup
- frappe
- distribution_suite
- bank_import.py
- v2_policy.py

## God Nodes (most connected - your core abstractions)
1. `_scope()` - 13 edges
2. `_admin()` - 9 edges
3. `require_current_company()` - 9 edges
4. `setup()` - 9 edges
5. `get_current_company()` - 8 edges
6. `hooks` - 7 edges
7. `_member()` - 7 edges
8. `assign_member()` - 7 edges
9. `revoke_member()` - 7 edges
10. `_request_fields()` - 6 edges

## Surprising Connections (you probably didn't know these)
- `Access foundation fixture` --references--> `apply()`  [INFERRED]
  distribution_suite/access/README.md → distribution_suite/access/fixture.py
- `extend_bootinfo()` --calls--> `get_current_company()`  [EXTRACTED]
  distribution_suite/branding.py → distribution_suite/company_scope.py
- `extend_bootinfo()` --calls--> `configure_navigation()`  [EXTRACTED]
  distribution_suite/branding.py → distribution_suite/navigation.py
- `prepared_file_query_condition()` --calls--> `require_current_company()`  [EXTRACTED]
  distribution_suite/report_scope.py → distribution_suite/company_scope.py
- `prepared_report_has_permission()` --calls--> `require_current_company()`  [EXTRACTED]
  distribution_suite/report_scope.py → distribution_suite/company_scope.py

## Import Cycles
- None detected.

## Communities (28 total, 16 thin omitted)

### Community 0 - "company_scope.py"
Cohesion: 0.09
Nodes (10): apply_terminology_metadata(), extend_bootinfo(), _company(), company_has_permission(), company_query_condition(), get_current_company(), get_current_company_info(), prevent_extra_company() (+2 more)

### Community 1 - "report_scope.py"
Cohesion: 0.10
Nodes (18): require_current_company(), _allowed_filters(), _batch_expiry(), _budget_actual_transactions(), _budget_variance(), export_query(), get_reports_in_queued_state(), guard_prepared_report() (+10 more)

### Community 2 - "navigation_details.bundle.js"
Cohesion: 0.19
Nodes (13): colourProfitLine(), colourProfitMarks(), decorateChartAppearance(), ageing, chartColours(), hasExplicitChartColours(), isProfitSeries(), lossRed (+5 more)

### Community 3 - "hooks"
Cohesion: 0.11
Nodes (17): ci, autoupdate_schedule, skip, submodules, default_stages, exclude, fail_fast, args (+9 more)

### Community 4 - "fixture.py"
Cohesion: 0.25
Nodes (3): apply(), Access foundation fixture, Required gate before client use

### Community 5 - "distribution_realtime.bundle.js"
Cohesion: 0.57
Nodes (6): read_tree_node(), refresh(), refresh_tree(), schedule(), start(), subscribe()

### Community 6 - "distribution_navigation.bundle.js"
Cohesion: 0.53
Nodes (3): route_changed(), setup(), update_expanded()

### Community 7 - "distribution_suite/README.md"
Cohesion: 0.40
Nodes (4): Contributing, Distribution Suite, Installation, License

### Community 18 - "setup"
Cohesion: 0.17
Nodes (16): apply_colour(), colour_content(), choose(), constructor(), setup(), local_logo(), refresh_company(), show_company() (+8 more)

### Community 20 - "frappe"
Cohesion: 0.17
Nodes (16): _admin(), assign_member(), create_member(), _has_external_share(), _identity(), _invalidate_after_commit(), list_members(), _member() (+8 more)

### Community 26 - "bank_import.py"
Cohesion: 0.22
Nodes (4): create_bank_entries(), _hold_lock(), _lock_name(), reject_duplicate_transaction()

### Community 27 - "v2_policy.py"
Cohesion: 0.31
Nodes (4): can_use_cost_surface(), cost_access_approved(), _entitled(), role_for_assignment()

## Knowledge Gaps
- **1 isolated node(s):** `distribution_suite`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 97 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `get_current_company()` connect `company_scope.py` to `report_scope.py`, `frappe`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `setup()` (e.g. with `distribution_desk.bundle.js` and `colour_content()`) actually correct?**
  _`setup()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `distribution_suite` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `company_scope.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09401709401709402 - nodes in this community are weakly interconnected._
- **Why does `_scope()` connect `report_scope.py` to `frappe`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `report_scope.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09523809523809523 - nodes in this community are weakly interconnected._
- **Should `hooks` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._