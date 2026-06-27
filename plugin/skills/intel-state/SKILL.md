---
name: intel-state
description: >-
  The shared memory layer of an intel-state facility — read, write, and validate the manifest, entities, signals, mandates, and activity log under intel-state/. Every other intel-* skill routes its reads and writes through this one. Trigger on "intel-state status", "validate the facility", "add/update an entity", "log a signal", "what's in the facility", or whenever another intel-* skill needs to read or write intel-state/. Generic and manifest-driven.
---

# intel-state

The shared memory layer for a project's intel facility. All reads and writes to `intel-state/` go through this skill. Other intel-* skills call this skill — they never read or write YAML directly.

This is a **generic, manifest-driven** skill. All domain-specific configuration (entity types, ID prefixes, vocabulary, scoring rubric, research agenda) lives in `intel-state/manifest.yaml`. The skill reads the manifest and adapts to whatever domain it finds.

## Trigger

`/intel-state` (with optional subcommand)

## Facility location

The intel-state directory lives at `intel-state/` relative to the project root. The skill auto-discovers it by walking up from `cwd` looking for a directory containing `intel-state/manifest.yaml`.

## Directory structure

```
intel-state/
├── manifest.yaml        # facility identity, vocabulary, scoring, research agenda
├── entities/            # ecosystem players (typed per manifest.entity_types)
│   └── {PREFIX}-E-NNN.yaml
├── signals/             # intelligence signals (market, competitive, integration)
│   └── {PREFIX}-S-NNN.yaml
├── mandates/            # active engagements (typed per manifest.mandate_types)
│   └── {PREFIX}-M-NNN.yaml
├── inbox/               # drop documents here for ingestion
│   └── processed/       # archived after processing
├── monitoring/          # watch lists and monitoring rules
├── network/             # relationship maps between entities
└── reports/             # generated intelligence reports
```

`{PREFIX}` is read from `manifest.vocabulary.id_prefix`.

## Manifest-driven behavior

On every invocation, read `intel-state/manifest.yaml` first. Use these fields:

| Manifest field | What it controls |
|---|---|
| `facility.name` | Display name in all output headers |
| `facility.slug` | The `domain` field written into all YAML records |
| `vocabulary.id_prefix` | Prefix for all IDs (e.g., `PHA`, `FIN`, `MFG`) |
| `vocabulary.entity_id_format` | Pattern for entity IDs |
| `vocabulary.mandate_id_format` | Pattern for mandate IDs |
| `vocabulary.signal_id_format` | Pattern for signal IDs |
| `vocabulary.entity_label` | What to call entities in output (default: "Entity") |
| `vocabulary.mandate_label` | What to call mandates in output (default: "Engagement") |
| `entity_types` | Valid values for entity `type` field |
| `mandate_types` | Valid values for mandate `type` field |
| `signal_types` | Categorized signal type examples (for harvester guidance) |
| `scoring_rubric` | Weighted scoring dimensions for entity prioritization |
| `research_agenda` | Tiered research questions (p0–p3) |
| `staleness_threshold_days` | Days before an entity is flagged stale |
| `next_id_counters` | Current counters for entity, mandate, signal |

## Subcommands

### `init`

Initialize a new intel-state facility. Create the directory structure and a starter `manifest.yaml`. Prompt the user for:
- `facility.name` and `facility.slug`
- `vocabulary.id_prefix`
- A brief `facility.description`
- At least 3 `entity_types`
- At least 1 `mandate_type`

Set `next_id_counters` to `{entity: 1, mandate: 1, signal: 1}`.

### `status`

Read manifest and return summary: facility name, entity count, signal count, mandate count, last_updated, staleness alerts.

### `validate`

Check all YAML files for schema violations:
- Every entity has: id, domain, type, name, priority, status
- Every signal has: id, domain, signal_type, date, source, summary
- Every mandate has: id, domain, type, entity_id, status
- `domain` field matches `facility.slug` on all records
- `type` field matches a value in `entity_types` or `mandate_types`
- ID counters in manifest match actual highest IDs
- No orphaned entity references in signals/mandates

### `read entity <id>`

Return the full YAML for an entity.

### `read signal <id>`

Return the full YAML for a signal.

### `read mandate <id>`

Return the full YAML for a mandate.

### `list entities [--priority P0|P1|P2|P3] [--type <type>] [--status <status>]`

List entities with optional filters. Return: id, name, type, priority, status.

### `list signals [--entity <id>] [--type <type>] [--since <date>]`

List signals with optional filters.

### `list mandates [--entity <id>] [--status <status>]`

List mandates with optional filters.

### `add entity`

Create a new entity. Auto-increment the entity counter in manifest. Required fields: type, name, priority, status, summary. Auto-generates ID from `vocabulary.entity_id_format`.

### `add signal`

Create a new signal. Auto-increment the signal counter. Required fields: signal_type, source, summary. Optional: entity references, urls, tags.

### `add mandate`

Create a new mandate. Auto-increment the mandate counter. Required fields: type, entity_id, status, summary.

### `update entity <id> <field> <value>`

Update a single field on an entity.

### `update signal <id> <field> <value>`

Update a single field on a signal.

### `research-agenda`

Return the research agenda from manifest, grouped by priority tier.

## Schema: Entity

```yaml
id: {PREFIX}-E-NNN          # auto-generated from vocabulary.entity_id_format
domain: {facility.slug}     # from manifest
type: "<entity_type from manifest.entity_types>"
name: "Entity Name"
priority: P0|P1|P2|P3
status: active_research|active_engagement|watch|inactive|archived

summary: >
  Multi-line description of the entity and its relevance.

key_facts:
  - "Fact 1"
  - "Fact 2"

research_questions:
  - "Question 1"
  - "Question 2"

urls:
  - "https://..."

relationships:
  - entity: {PREFIX}-E-NNN
    type: relationship_type
    note: "Description"

tags: [tag1, tag2]
created: YYYY-MM-DD
last_updated: YYYY-MM-DD
```

## Schema: Signal

```yaml
id: {PREFIX}-S-NNN           # auto-generated from vocabulary.signal_id_format
domain: {facility.slug}      # from manifest
signal_type: market_intelligence|competitive|integration|regulatory|customer|technology
subtype: "<optional refinement>"
date: YYYY-MM-DD
source: web_harvest|slack|email|meeting|document|document_inbox|manual
source_url: "https://..."
logged_by: intel-harvester|intel-ingest|manual

summary: >
  What was learned and why it matters.

entities_referenced:
  - {PREFIX}-E-NNN

intelligence_value: high|medium|low

tags: [tag1, tag2]
created: YYYY-MM-DD
```

## Schema: Mandate

```yaml
id: {PREFIX}-M-NNN           # auto-generated from vocabulary.mandate_id_format
domain: {facility.slug}      # from manifest
type: "<mandate_type from manifest.mandate_types>"
entity_id: {PREFIX}-E-NNN
status: prospecting|proposed|active|completed|stalled|closed
owner: "<person name>"

summary: >
  What this engagement is and its current state.

milestones:
  - title: "Milestone 1"
    status: planned|in_progress|completed
    date: YYYY-MM-DD

tags: [tag1, tag2]
created: YYYY-MM-DD
```

## Discipline

- Never write to intel-state without going through this skill
- Always validate after bulk writes
- Keep manifest.next_id_counters in sync
- Update manifest.last_updated on any write operation
- Signals are append-only — never edit a signal after creation (add a new one instead)
- Entities can be updated freely — they represent evolving understanding
- Always read manifest first — never assume ID prefix or domain
