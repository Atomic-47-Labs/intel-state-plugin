# Changelog

All notable changes to the **intel-state** plugin.

## [1.0.0] — 2026-06-26

First public release. Consolidates the generic `intel-*` skill suite and the
GTM reporting engine into a single, best-in-breed Claude Code plugin.

### Added
- **7 skills**, each with proper plugin frontmatter (`name` + `description`):
  `intel-state`, `intel-scaffolder`, `intel-harvester`, `intel-orchestrator`,
  `intel-ingest`, `intel-runner`, and the new **`intel-reporter`**.
- **Reporting engine** (`reporting/`):
  - `generate.js` — per-facility HTML dashboard (entities, signals, Wardley map).
  - `build_gtm_report.py` — projects facility YAML → `report.json`.
  - `bundle_reports.py` + `_app.template.html` — multi-project **GTM portfolio
    map**: Portfolio Overview (KPIs, consolidated positioning map, signal
    timeline + entity network, value-vs-cost bubble, milestone timelines) and a
    tabbed per-project report (Maps · GTM · Actors · Channel · Intel · Project).
  - Pulls a sibling `project-state/` (when present) for milestone gantt, cost
    intelligence, risk matrix, and a market-value card.
- Plugin + marketplace manifests (`.claude-plugin/`), `install.sh`, scaffold,
  templates, and `portfolio.example.json`.

### Changed
- Genericized the report engine: portfolio branding is config-driven via
  `portfolio.json` (`portfolio_title` / `portfolio_kicker` / `portfolio_subtitle`);
  removed organization-specific defaults. No domain data is bundled.
