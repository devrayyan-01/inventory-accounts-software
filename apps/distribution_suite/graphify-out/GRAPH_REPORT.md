# Graph Report - distribution_suite  (2026-11-16)

## Corpus Check
- 17 files · ~10,363 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .css 2, .csv 1)

## Summary
- 67 nodes · 62 edges · 18 communities (6 shown, 12 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 6 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7500a5b6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- navigation.py
- setup
- hooks
- .pre-commit-config.yaml
- distribution_navigation.bundle.js
- README.md
- distribution_suite

## God Nodes (most connected - your core abstractions)
1. `setup()` - 10 edges
2. `hooks` - 7 edges
3. `configure_navigation()` - 5 edges
4. `repos` - 4 edges
5. `ci` - 4 edges
6. `setup()` - 4 edges
7. `apply_colour()` - 3 edges
8. `colour_dialog()` - 3 edges
9. `show_company()` - 3 edges
10. `company_list()` - 3 edges

## Surprising Connections (you probably didn't know these)
- `extend_bootinfo()` --calls--> `configure_navigation()`  [EXTRACTED]
  distribution_suite/branding.py → distribution_suite/navigation.py

## Import Cycles
- None detected.

## Communities (18 total, 12 thin omitted)

### Community 0 - "navigation.py"
Cohesion: 0.20
Nodes (4): apply_terminology_metadata(), extend_bootinfo(), configure_navigation(), group_items()

### Community 1 - "setup"
Cohesion: 0.27
Nodes (8): apply_colour(), colour_dialog(), setup(), company_dialog(), company_list(), local_logo(), refresh_company(), show_company()

### Community 2 - "hooks"
Cohesion: 0.20
Nodes (10): args, exclude, files, id, name, types_or, repos, hooks (+2 more)

### Community 3 - ".pre-commit-config.yaml"
Cohesion: 0.25
Nodes (7): ci, autoupdate_schedule, skip, submodules, default_stages, exclude, fail_fast

### Community 4 - "distribution_navigation.bundle.js"
Cohesion: 0.53
Nodes (3): route_changed(), setup(), update_expanded()

### Community 5 - "README.md"
Cohesion: 0.40
Nodes (4): Contributing, Distribution Suite, Installation, License

## Knowledge Gaps
- **1 isolated node(s):** `distribution_suite`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 43 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `repos` connect `hooks` to `.pre-commit-config.yaml`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `setup()` (e.g. with `distribution_desk.bundle.js` and `colour_dialog()`) actually correct?**
  _`setup()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `distribution_suite` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._