# intel-state skills (generic)
When the user types any `/intel-*` slash command, invoke the Skill tool with the matching skill name and pass any arguments as args. The facility lives at `intel-state/` relative to the project root. All domain config comes from `intel-state/manifest.yaml` — these skills work for any domain.

- **intel-state** — memory layer: read/write/validate `intel-state/`. Init, CRUD, validate. Trigger: `/intel-state`
- **intel-harvester** — research engine: web search, signal creation, entity updates, longlist research. Trigger: `/intel-harvester`
- **intel-orchestrator** — conductor: briefings, research sprints, landscape reports. Trigger: `/intel-orchestrator`
- **intel-ingest** — inbox drainer: process dropped docs into signals. Trigger: `/intel-ingest`
- **intel-runner** — cron scheduler: overnight research, recurring sweeps, scheduled briefings. Trigger: `/intel-runner`
- **intel-scaffolder** — one-shot initializer: guided facility setup, manifest builder, entity seeding. Trigger: `/intel-scaffolder`
- **intel-reporter** — reporting engine: per-facility dashboard + multi-project GTM portfolio map. Trigger: `/intel-reporter`

Template manifest: `~/.claude/skills/intel-state/manifest-template.yaml`

## Reporting

Two self-contained HTML report modes (no view-time build):

**Per-facility dashboard** — entity/signal stats + Wardley map for one domain:
1. (optional) add `wardley_evo`/`wardley_val` + `priority` to entity YAML
2. configure `intel-state/dashboard/config.yaml` (home node + labels)
3. `node intel-state/dashboard/generate.js` → `intel-state/dashboard/index.html`

**GTM portfolio map** — many facilities in one app (positioning map, signal
timeline + entity network, value-vs-cost, milestone timelines, per-project
Intel & Project tabs): build each facility's `report.json`
(`build_gtm_report.py`), then `bundle_reports.py` → `gtm-reports.html`. See the
`intel-reporter` skill. Deploy either output to any static host.
