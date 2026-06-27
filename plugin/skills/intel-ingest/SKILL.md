---
name: intel-ingest
description: "Drain intel-state/inbox/ of dropped documents — PDFs, markdown, images, text files, URL lists. Read each file, extract domain-relevant findings per manifest.yaml, create signals via intel-state, propose new entities when unknown players appear, and move processed files to inbox/processed/. Use when the user says 'ingest the inbox', 'process dropped docs', 'drain intel inbox', 'I dropped files in the inbox', or any request to process documents for intelligence extraction."
---

# intel-ingest — the inbox drainer

Every file in `intel-state/inbox/` is a potential source of intelligence. This skill reads it, extracts findings relevant to the domain defined in `manifest.yaml`, and writes them as signals.

This is a **generic, manifest-driven** skill. It reads the manifest to understand what domain it's extracting intel for, what entity types to match against, and what research questions might be answered.

## Trigger

`/intel-ingest` (with optional subcommand or filename filter)

## Inputs

Files in `intel-state/inbox/`:
- `.pdf` — product brochures, whitepapers, regulatory docs, conference materials
- `.md`, `.txt` — notes, meeting summaries, research dumps, analyses
- `.png`, `.jpg`, `.jpeg` — screenshots, slides, diagrams
- `.csv` — data exports, market data, pricing tables
- `.url` or `.urls` — plain text files containing one URL per line to fetch and process

Excluded: `processed/` subdirectory, `.gitkeep`, any dotfiles.

## Outputs (per file)

- One or more signals created via `intel-state add signal`
- Entity updates when new key_facts are discovered for existing entities
- Entity proposals when unknown players, products, or systems appear
- Source file moved to `intel-state/inbox/processed/{YYYY-MM-DD}--{original-filename}`
- Summary reported to the user

## How a drain runs

### Step 1 — Read manifest

Via `intel-state`:
- Load `facility.name`, `facility.slug`, `facility.description` — to understand what domain intel is relevant
- Load `product` (if present) — to understand what product this intel serves
- Load the entity list (id, name, type) for matching
- Load the research agenda for relevance scoring
- Note the next signal ID counter and `vocabulary.id_prefix`

### Step 2 — Enumerate inbox files

List all files in `intel-state/inbox/` (non-recursive, skip `processed/`, `.gitkeep`, dotfiles). Sort by mtime (oldest first).

If no files found, report "Inbox empty — nothing to process." and stop.

### Step 3 — Process each file

For each file, in order:

#### 3a. Read the file

- **PDF**: Read via the Read tool. For large PDFs, process page ranges.
- **Markdown/text/CSV**: Read the full content.
- **Images**: Read via the Read tool (vision). Extract visible text, identify entities, UI elements.
- **URL files**: Read each URL, fetch via WebFetch, process the fetched content.

#### 3b. Extract findings

Analyze the content for intelligence relevant to `facility.description` and `product` (if present). For each distinct finding, determine:

1. **Summary**: What was learned and why it matters to this facility.
2. **Signal type**: `market_intelligence`, `competitive`, `integration`, `regulatory`, `customer`, `technology`
3. **Intelligence value**: `high` (changes strategy), `medium` (useful context), `low` (background)
4. **Entity matches**: Which existing entities does this relate to? Match by name, product, or domain.
5. **New entity candidate?** If a previously unknown player/product/system appears, flag it with proposed name, type (from `manifest.entity_types`), and priority.
6. **Research question answered?** Does this finding answer any P0-P3 research agenda item?

Rules:
- One signal per distinct finding — don't bundle unrelated facts
- Skip content that is generic, promotional fluff, or not relevant to the facility's domain
- If a file contains zero intel-worthy findings, still move it to processed and note "no actionable intel"
- Distinguish confirmed facts from inferences — mark inferences in the signal summary

#### 3c. Create signals

For each finding, create a signal via `intel-state add signal`:

```yaml
signal_type: <type>
source: document_inbox
source_url: "inbox/{original-filename}"
logged_by: intel-ingest
summary: >
  What was learned and why it matters.
entities_referenced:
  - {PREFIX}-E-NNN
intelligence_value: high|medium|low
tags: [source-document, <additional>]
```

#### 3d. Update entities

If a finding adds a new key_fact to an existing entity, update via `intel-state update entity`.

If a finding reveals a new research question, add it to the entity's `research_questions`.

#### 3e. Propose new entities

If an unknown player appears with enough substance to warrant tracking, propose it to the user:

```
New entity candidate:
  Name: "Entity Name"
  Type: <type from manifest.entity_types>
  Priority: P2
  Summary: Why this matters.

Create? (will use next available ID)
```

Wait for user confirmation before creating. If running in batch mode, collect all proposals and present at the end.

#### 3f. Archive source file

Move the processed file to `intel-state/inbox/processed/`:

```bash
mv intel-state/inbox/filename intel-state/inbox/processed/YYYY-MM-DD--filename
```

### Step 4 — Report

After all files are processed:

```
# {facility.name} Inbox Drain — YYYY-MM-DD

Files processed: N
Signals created: N (high: N, medium: N, low: N)
Entities updated: N
New entity candidates: N

## Signals created
- {PREFIX}-S-NNN: summary (entity, value)

## Entity updates
- {PREFIX}-E-NNN: added key_fact "..."

## New entity candidates (pending approval)
- "Entity Name" — Type — why it matters

## Research questions answered
- "Question text" — answered by {PREFIX}-S-NNN
```

## Subcommands

### `drain` (default)

Process all files in the inbox. Full pipeline as described above.

### `peek`

List inbox contents without processing. Show filename, type, size, and mtime.

### `file <filename>`

Process a single named file. Same pipeline as drain but for one file only.

## Discipline

- All signal writes go through `intel-state` — never write YAML directly
- Don't fabricate findings — if a document contains nothing useful, say so
- One signal per finding — don't stuff multiple unrelated facts into one signal
- Always move processed files to `processed/` — the inbox should be empty after a drain
- Propose entities, don't auto-create them — the user decides what to track
- Set `source: document_inbox` on all signals created by this skill
- Always read manifest first — use it to judge relevance
