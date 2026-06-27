---
name: intel-scaffolder
description: >-
  One-shot initializer for a new intel-state facility — guided setup that builds manifest.yaml, the directory structure, and optional starter entities. Trigger on "set up an intel facility", "scaffold intel-state", "init a new domain", or "/intel-state init". Use when there is no intel-state/ yet.
---

# intel-scaffolder

One-shot initializer for a new intel-state facility. Creates the directory structure, builds a customized `manifest.yaml` through guided conversation, and seeds optional starter entities from the manifest's market landscape or entity types.

## Trigger

`/intel-scaffolder` (with optional project path)

## Invocation patterns

```
/intel-scaffolder
/intel-scaffolder /path/to/project
/intel-scaffolder --from-template fintech
/intel-scaffolder --minimal
```

## What it does

### Step 1 — Locate target

Determine where to create `intel-state/`:
- If a path argument is given, use it
- Otherwise, use the current project root
- If `intel-state/manifest.yaml` already exists, abort with: "Facility already exists. Use `/intel-state validate` to check it."

### Step 2 — Gather domain context

Ask the user (in a single conversational pass, not one-at-a-time):

**Required:**
1. **Facility name** — display name (e.g., "FinTech Intel", "AgriTech Landscape")
2. **Slug** — short identifier, used as `domain` field (e.g., `fintech`, `agritech`)
3. **ID prefix** — 2-4 uppercase letters for all record IDs (e.g., `FIN`, `AGR`)
4. **Description** — what this facility tracks, what ecosystem is being mapped (1-3 sentences)
5. **Entity types** — at least 3 types of things to track (offer sensible defaults based on the description)

**Optional (offer, don't require):**
6. **Product** — name, description, target market (if this intel serves a specific product)
7. **Team** — names and roles
8. **Mandate types** — types of engagements (defaults: Integration partnership, Licensing agreement, Pilot deployment, Research engagement)
9. **Research agenda** — P0-P3 questions (can be added later)
10. **Scoring rubric** — weighted dimensions (offer a sensible default)
11. **Staleness threshold** — days before entity flagged stale (default: 14)

If the user provides context in the initial message (e.g., "scaffold an intel facility for Canadian fintech"), use it to pre-fill answers and reduce questions.

### Step 3 — Create directory structure

```
intel-state/
├── manifest.yaml
├── entities/
│   └── .gitkeep
├── signals/
│   └── .gitkeep
├── mandates/
│   └── .gitkeep
├── inbox/
│   ├── .gitkeep
│   └── processed/
│       └── .gitkeep
├── monitoring/
│   └── .gitkeep
├── network/
│   └── .gitkeep
└── reports/
    └── .gitkeep
```

### Step 4 — Write manifest.yaml

Build the manifest from gathered inputs. Set:
- `facility.version: 1`
- `next_id_counters: {entity: 1, mandate: 1, signal: 1}`
- `created` and `last_updated` to today's date
- `vocabulary.entity_id_format`, `mandate_id_format`, `signal_id_format` from the prefix
- Default `signal_types` (positive/negative/neutral with domain-appropriate examples)
- Default `inbox` config

### Step 5 — Seed starter entities (optional)

If the user provided enough domain context, offer to seed 3-5 obvious starter entities:

```
Based on your description, I can seed these starter entities:

1. "Entity Name" — Type — P0 — why it's obvious
2. "Entity Name" — Type — P1 — why it's obvious
3. "Entity Name" — Type — P1 — why it's obvious

Seed these? (you can edit/delete them later)
```

If confirmed, create entity YAML files via `intel-state add entity` pattern (write directly since intel-state skill may not have been invoked yet). Update `next_id_counters` accordingly.

### Step 6 — Update project CLAUDE.md (optional)

If a `CLAUDE.md` exists in the project root, offer to append the intel facility routing block:

```markdown
## Intel facility

This project has an `intel-state/` facility. Use the generic `intel-*` skills:

- `/intel-state` — memory layer
- `/intel-harvester` — research engine
- `/intel-orchestrator` — conductor
- `/intel-ingest` — inbox drainer
- `/intel-runner` — cron scheduler
```

If no CLAUDE.md exists, offer to create one with just this block.

### Step 7 — Report

```
# {facility.name} — Facility Created

## Structure
intel-state/ created with 7 subdirectories

## Manifest
- Slug: {slug}
- Prefix: {PREFIX}
- Entity types: N defined
- Mandate types: N defined
- Research agenda: N questions across N tiers

## Seeded entities
- {PREFIX}-E-001: Name (Type, Priority)
- {PREFIX}-E-002: Name (Type, Priority)

## Next steps
1. `/intel-orchestrator` — get your first briefing
2. `/intel-harvester longlist --dry-run` — preview what to research
3. `/intel-runner overnight` — schedule overnight research
4. Drop files in `intel-state/inbox/` and run `/intel-ingest`
```

## Options

### `--minimal`

Skip all optional questions. Create facility with just name, slug, prefix, description, and entity types. No product, team, research agenda, or starter entities.

### `--from-template <name>`

Reserved for future use. Would load a pre-built manifest template for common domains (fintech, healthtech, saas, etc.).

## Discipline

- Never overwrite an existing facility — check for `manifest.yaml` first
- Always confirm entity seeding before writing
- Always confirm CLAUDE.md modification before writing
- Write valid YAML — validate the manifest after writing
- Set dates to today
- This skill writes directly (it's a bootstrapper) — after scaffolding, all subsequent writes go through `intel-state`
