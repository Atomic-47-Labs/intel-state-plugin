---
name: intel-orchestrator
description: >-
  The conductor of the intel-* suite — reads facility state, decides what needs attention, and proposes briefings, research sprints, and landscape reports. Delegates research to intel-harvester. Trigger on "what should I do in [domain]", "morning briefing", "run a research sprint", "landscape report", or "what needs attention". Manifest-driven.
---

# intel-orchestrator

The conductor of the intel-* skill suite. Reads the state of the intel facility, identifies what needs attention, and proposes actions. Does not do the research itself — delegates to `intel-harvester`.

This is a **generic, manifest-driven** skill. It reads `intel-state/manifest.yaml` to understand the domain, vocabulary, and research priorities.

## Trigger

`/intel-orchestrator` (with optional routine name)

## Routines

### `briefing` (default)

Morning briefing / on-demand status check:

1. **Read manifest** — get facility name, vocabulary, staleness threshold
2. **Check inbox** — any files waiting in `intel-state/inbox/`? If so, recommend `intel-ingest drain`
3. **Load state** via `intel-state status`
4. **Check staleness** — any entities past `staleness_threshold_days` since last signal?
5. **Check research agenda** — what P0 questions remain unanswered?
6. **Check mandates** — any active engagements needing attention?
7. **Recent signals** — summarize last 7 days of signals
8. **Check longlist reports** — any overnight research reports to review?
9. **Recommend actions** — prioritized list of what to research next

Output format:
```
# {facility.name} Intel Briefing — YYYY-MM-DD

## Facility status
Entities: N | Signals: N | Mandates: N

## Overnight research (if longlist report exists)
- Longlist ran: YYYY-MM-DD, N signals created
- [Review report](intel-state/reports/longlist-YYYY-MM-DD.md)

## Stale entities (no signal in >{staleness_threshold_days} days)
- {PREFIX}-E-NNN: Entity Name (last signal: date)

## Unanswered P0 research questions
- Question (entity: {PREFIX}-E-NNN)

## Recent signals (7 days)
- {PREFIX}-S-NNN: summary (entity, value)

## Recommended actions
1. Action (skill: intel-harvester, target: ...)
2. Action ...

What would you like to do first?
```

### `research-sprint`

Focused research session. Works through the P0 research agenda systematically:

1. Read all P0 questions from manifest
2. Check which have existing signals (already answered)
3. For unanswered questions, delegate to `intel-harvester question "..."`
4. After each question, report findings and move to next
5. At the end, summarize: questions answered, questions still open, new entities discovered

### `landscape-report`

Generate a comprehensive landscape report:

1. Read all entities, group by type
2. Read all signals, group by entity
3. Produce a markdown report with:
   - Market map (entities by type/tier)
   - Relationship landscape (who connects to whom)
   - Competitive positioning (if applicable)
   - Key unknowns and research gaps
4. Write report to `intel-state/reports/landscape-YYYY-MM-DD.md`

### `entity-deep-dive <id>`

Focus session on one entity:

1. Read entity + all related signals
2. Identify unanswered research questions
3. Delegate to `intel-harvester entity <id>`
4. Summarize current understanding and remaining gaps

### `relationship-map`

Produce a focused relationship/integration document:

1. Read all entities with relationships defined
2. Map connections between entity types
3. Identify clusters, bottlenecks, and critical dependencies
4. Output as structured markdown with relationship tables

### `overnight-plan`

Preview what an overnight longlist research run would cover:

1. Build the longlist work queue (same algorithm as `intel-harvester longlist --dry-run`)
2. Estimate the scope: N items, approximate signal output
3. Recommend tier and max settings based on facility size
4. Offer to schedule via `intel-runner overnight`

## Scheduling

The orchestrator does not run itself. Invoke it:
- On demand ("what should I research?")
- Before strategic meetings ("give me the landscape report")
- Weekly ("run the briefing")
- Via `intel-runner briefing-schedule` for automated daily briefings

## Discipline

- Don't do the research — delegate to `intel-harvester`
- Don't write signals — only the harvester and ingest create signals
- Read through `intel-state` — never read YAML directly
- When recommending actions, specify the exact skill and subcommand
- If there's nothing to do, say so — a quiet intel facility means the landscape is well-mapped
- Always read manifest first — use `facility.name` in all headers
