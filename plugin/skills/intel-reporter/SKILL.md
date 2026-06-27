---
name: intel-reporter
description: >-
  The reporting engine for intel-state facilities — turns facility YAML into an interactive, self-contained HTML report. Two modes: (1) a per-facility dashboard (entities, signals, Wardley map) via reporting/generate.js, and (2) a multi-project GTM portfolio map (consolidated positioning map, signal timeline + entity network, value-vs-cost bubble, milestone timelines, and per-project Intel & Project tabs) via reporting/bundle_reports.py. Trigger on "build the report", "generate the dashboard", "build the GTM map", "portfolio overview", or "publish the intel report".
---

# intel-reporter

Turns an intel-state facility into an interactive, **self-contained HTML report**
— no server, no build step at view time. Everything lives in `reporting/`
(installed alongside the skills). Two modes:

1. **Per-facility dashboard** — one facility → one `index.html` with entity/signal
   stats and a Wardley positioning map. Best for a single domain.
2. **GTM portfolio map** — many facilities → one app with a portfolio cover
   (positioning map, signal timeline, value-vs-cost, milestone timelines) and a
   tabbed per-project report (Maps · GTM · Actors · Channel · Intel · Project).
   Best for a portfolio of projects.

This is a **generic, manifest-driven** skill. It reads each facility's
`manifest.yaml`, entity/signal/mandate YAML, and an optional report overlay.

## Trigger

`/intel-reporter` (with optional mode: `dashboard` or `portfolio`)

## Mode 1 — per-facility dashboard

```
node reporting/generate.js
# reads ./intel-state/manifest.yaml + entities/ + signals/
# writes ./intel-state/dashboard/index.html
```

Entities can carry optional Wardley coordinates (`wardley_evo`, `wardley_val`)
and a `priority` (P0–P3); the dashboard plots them. Configure the home node and
value-chain labels in `reporting/config-template.yaml` → copy to
`intel-state/dashboard/config.yaml`.

## Mode 2 — GTM portfolio map

The portfolio app is bundled from one **report JSON per facility** plus an
optional `portfolio.json`.

### Step 1 — build each facility's report.json

`build_gtm_report.py` projects a facility's YAML into the `report.json` the app
consumes (battle cards + actor map from entities; the conceptual sections —
value chain, GTM goals/actions, channel — from a hand-authored overlay):

```
python3 reporting/build_gtm_report.py \
  --domain <slug> --facility <path/to/facility-root> \
  --overlay reporting/overlays/<slug>.overlay.json \
  --out <facility>/reports/data/<slug>.report.json --version 1.0
```

### Step 2 — bundle all reports into one app

`bundle_reports.py` discovers `report.json`s, synthesizes the **Portfolio
Overview** (KPIs, project cards, consolidated positioning map, signal timeline +
entity-thread map, value-vs-cost bubble, project-timeline gantt), enriches each
report with its harvested signals + analyzed briefs + project-state snapshot,
and writes one self-contained HTML file:

```
python3 reporting/bundle_reports.py            # scans facility/domains/*/reports/data/
# → reporting/gtm-reports.html
```

### portfolio.json (optional)

Point the bundler at standalone facilities and brand the cover. Copy
`reporting/portfolio.example.json` → `portfolio.json`:

- `external_facilities[]` — standalone `intel-state/` roots; each overrides a
  same-slug in-repo domain (so a domain can be migrated out without removing the
  original).
- `signal_overrides` / `report_overrides` / `project_state_overrides` — for
  half-migrated facilities whose parts live elsewhere than their report.json.
- `portfolio_title` / `portfolio_kicker` / `portfolio_subtitle` — cover branding.

### What the portfolio app shows

- **Portfolio Overview** (default landing): KPI roll-up · project cards ·
  consolidated positioning map (all projects' value chains on one canvas, with
  relationship lines) · signal timeline (lanes per project, entity-threads) ·
  value-vs-cost bubble · project-timeline gantt.
- **Per-project tabs**: Maps · GTM (journey ladder + blocker/keystone + goal
  tiles + move-flow) · Actors (battle cards) · Channel · **Intel** (infographic
  dashboard: sentiment, intelligence-value donut, type mix, signals-over-time,
  entity network, analyzed briefs) · **Project** (health tiles, completion donut,
  milestone gantt, cost intelligence, risk matrix, market-value card — shown only
  when a sibling `project-state/` exists).

Data sources, in addition to `report.json`: the facility's `signals/`,
`reports/*.md` (analyzed briefs), `entities/` (id→name), the manifest `value:`
block, and a sibling `project-state/` (milestones, risks, budget, health).

## Publish

The output is a single `.html` file. Deploy the folder containing it to any
static host (Netlify, Vercel, GitHub Pages, S3) — no build step needed.

## Notes

- Requires Python 3 (PyYAML for `build_gtm_report.py`) and Node for
  `generate.js`. The CLI used to deploy is host-specific (not part of this skill).
- All branding/identity is config-driven — nothing domain-specific is hardcoded.
