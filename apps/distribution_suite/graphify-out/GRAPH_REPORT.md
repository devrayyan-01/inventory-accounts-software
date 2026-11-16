# Graph Report - distribution_suite  (2026-11-16)

## Corpus Check
- 20 files · ~11,634 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 4, .css 2, .csv 1)

## Summary
- 87 nodes · 95 edges · 21 communities (8 shown, 13 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 8 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7dbe9f58`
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
- distribution_desk.bundle.js
- distribution_realtime.bundle.js
- realtime.py

## God Nodes (most connected - your core abstractions)
1. `setup()` - 10 edges
2. `hooks` - 7 edges
3. `accentTokens()` - 6 edges
4. `configure_navigation()` - 5 edges
5. `repos` - 4 edges
6. `ci` - 4 edges
7. `apply_colour()` - 4 edges
8. `colour_content()` - 4 edges
9. `setup()` - 4 edges
10. `blend()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `extend_bootinfo()` --calls--> `configure_navigation()`  [EXTRACTED]
  distribution_suite/branding.py → distribution_suite/navigation.py
- `apply_colour()` --calls--> `accentTokens()`  [EXTRACTED]
  distribution_suite/public/js/distribution_desk.bundle.js → distribution_suite/public/js/theme_colour.mjs
- `colour_content()` --calls--> `accentTokens()`  [EXTRACTED]
  distribution_suite/public/js/distribution_desk.bundle.js → distribution_suite/public/js/theme_colour.mjs

## Import Cycles
- None detected.

## Communities (21 total, 13 thin omitted)

### Community 0 - "navigation.py"
Cohesion: 0.20
Nodes (4): apply_terminology_metadata(), extend_bootinfo(), configure_navigation(), group_items()

### Community 1 - "setup"
Cohesion: 0.39
Nodes (6): setup(), company_dialog(), company_list(), local_logo(), refresh_company(), show_company()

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

### Community 18 - "distribution_desk.bundle.js"
Cohesion: 0.28
Nodes (9): apply_colour(), colour_content(), choose(), accentTokens(), blend(), contrast(), hex(), luminance() (+1 more)

### Community 19 - "distribution_realtime.bundle.js"
Cohesion: 0.52
Nodes (6): read_tree_node(), refresh(), refresh_tree(), schedule(), start(), subscribe()

## Knowledge Gaps
- **1 isolated node(s):** `distribution_suite`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 45 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `setup()` connect `setup` to `distribution_desk.bundle.js`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `setup()` (e.g. with `distribution_desk.bundle.js` and `colour_content()`) actually correct?**
  _`setup()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `distribution_suite` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `repos` connect `hooks` to `.pre-commit-config.yaml`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._