# intel-state — Claude Code plugin

A portable, **manifest-driven intelligence facility** for Claude Code. Stand up an
`intel-state/` for any domain from a single `manifest.yaml`, then map ecosystems,
track entities, harvest research, ingest documents, run overnight sweeps — and
publish an **interactive GTM portfolio map**.

Generic and domain-agnostic: nothing about any particular business is hardcoded.
Everything adapts to whatever your `manifest.yaml` defines.

This repo is the **distribution marketplace** for the plugin.

## Install

```
/plugin marketplace add Atomic-47-Labs/intel-state-plugin
/plugin install intel-state@intel-state-plugin
```

Then set up your first domain:

```
/intel-scaffolder
```

Offline / manual install: `./install.sh` (copies skills to `~/.claude/skills/`),
or `./install.sh --scaffold .` to also scaffold a facility here.

## The 7 skills

| Skill | What it does |
|-------|--------------|
| **intel-state** | Memory layer — read/write/validate the facility (manifest, entities, signals, mandates, log). Every other skill routes through it. |
| **intel-scaffolder** | One-shot initializer — builds `manifest.yaml` + the directory tree + optional starter entities. |
| **intel-harvester** | Research engine — web search, signal creation, entity enrichment, longlist research. |
| **intel-orchestrator** | Conductor — reads facility state and proposes briefings, research sprints, landscape reports. |
| **intel-ingest** | Inbox drainer — turns dropped documents into structured signals. |
| **intel-runner** | Scheduler — overnight longlist research, recurring sweeps, scheduled briefings via cron. |
| **intel-reporter** | Reporting engine — per-facility dashboard **and** multi-project GTM portfolio map. |

## What a facility looks like

```
intel-state/
├── manifest.yaml      # facility identity, vocabulary, scoring, research agenda — drives everything
├── entities/          # ecosystem players (typed per manifest.entity_types)
├── signals/           # intelligence signals (market / competitive / integration)
├── mandates/          # active engagements
├── inbox/             # drop documents here for ingestion
├── monitoring/  network/  reports/
└── dashboard/         # self-contained HTML dashboard (from intel-reporter)
```

## Reporting

Two self-contained HTML outputs — no server, no view-time build:

- **Per-facility dashboard** (`reporting/generate.js`) — entity/signal stats and a
  Wardley positioning map for one domain.
- **GTM portfolio map** (`reporting/bundle_reports.py`) — many facilities in one
  app: a Portfolio Overview (KPIs, consolidated positioning map, signal timeline +
  entity-thread network, value-vs-cost bubble, milestone timelines) plus a tabbed
  per-project report (Maps · GTM · Actors · Channel · **Intel** · **Project**).
  Optionally pulls a sibling `project-state/` for milestone/cost/risk dashboards.

Deploy either output to any static host (Netlify, Vercel, GitHub Pages, S3).
See the `intel-reporter` skill for the full workflow.

## Requirements

- Python 3 (+ PyYAML, for `build_gtm_report.py`) — the report engine.
- Node — the per-facility dashboard generator.

## License

MIT — see [LICENSE](LICENSE).
