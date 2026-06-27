---
name: intel-harvester
description: >-
  The research engine for an intel-state facility — web search, signal creation, entity enrichment, and longlist research. Trigger on "research [entity]", "harvest signals", "find new players", "build the longlist", "sweep for updates", or "what's new in [domain]". Reads manifest.yaml for the domain, vocabulary, and research agenda; writes entities and signals via intel-state.
---

# intel-harvester

Research and harvest intelligence about the domain ecosystem defined in `intel-state/manifest.yaml`. Takes an entity or research question, investigates via web search, and writes structured signals back to `intel-state/`.

This is a **generic, manifest-driven** skill. It reads the manifest to understand what domain it's researching, what entity types exist, and what research questions are prioritized.

## Trigger

`/intel-harvester` (with target specification)

## Invocation patterns

```
/intel-harvester entity {PREFIX}-E-001
/intel-harvester question "Does vendor X have a partner API program?"
/intel-harvester agenda p0
/intel-harvester longlist
/intel-harvester longlist --tier p1 --max 10
/intel-harvester sweep
/intel-harvester competitor {PREFIX}-E-005
```

## Manifest context

On every invocation, read `intel-state/manifest.yaml` to determine:
- `facility.name` — for output headers
- `facility.description` — for understanding what intelligence is relevant
- `vocabulary.id_prefix` — for ID generation
- `entity_types` — for classifying new entities
- `signal_types` — for categorizing findings
- `research_agenda` — for the `agenda` and `longlist` subcommands
- `scoring_rubric` — for assessing intelligence value
- `product` (if present) — for understanding what the product does and what intel matters

Use `facility.description` and `product` to judge relevance. A finding is relevant if it affects the product's strategy, market position, integration options, or competitive landscape.

## Subcommands

### `entity <id>`

Research a specific entity. Read the entity's `research_questions` via `intel-state read entity <id>`, then use web search and web fetch to answer them. For each finding, create a signal via `intel-state add signal`. Update the entity with any new `key_facts` discovered.

### `question "<question>"`

Research a specific question. Find relevant entities, search the web, and create signals for findings. Link signals to referenced entities.

### `agenda <priority>`

Work through the research agenda for a priority tier (p0, p1, p2, p3). Read the agenda from manifest, take each question, research it, and create signals. Report what was found and what remains unanswered.

### `longlist`

**Systematic, breadth-first research across the entire facility.** Designed for unattended or overnight runs where you want maximum coverage.

**How it works:**

1. **Build the work queue** — gather all research targets in priority order:
   a. Unanswered P0 research agenda questions
   b. `active_research` entities with unanswered `research_questions`
   c. Unanswered P1 research agenda questions
   d. Stale entities (no signal in > `staleness_threshold_days`)
   e. `active_engagement` entities (check for news/updates)
   f. Unanswered P2–P3 research agenda questions
   g. `watch` entities with no signal in >30 days

2. **Process the queue** — for each item:
   - Research via web search (2–4 queries per item)
   - Create signals for findings
   - Update entity key_facts
   - Mark answered research questions
   - Log progress to `intel-state/reports/longlist-YYYY-MM-DD.md`

3. **Produce a longlist report** at the end:
   ```
   # {facility.name} Longlist Research — YYYY-MM-DD

   ## Summary
   Items researched: N / N total
   Signals created: N (high: N, medium: N, low: N)
   Entities updated: N
   New entity candidates: N
   Research questions answered: N

   ## Findings by priority
   ### P0
   - Question: ... → Answered by {PREFIX}-S-NNN
   - Question: ... → No findings

   ### P1
   ...

   ## New entity candidates
   - "Name" — Type — why it matters

   ## Remaining gaps
   - Question still unanswered (entity: ...)
   ```

**Options:**
- `--tier <p0|p1|p2|p3>` — only research items at this priority tier or higher
- `--max <N>` — stop after N items (default: no limit)
- `--entities-only` — skip agenda questions, only research entities
- `--agenda-only` — skip entity research questions, only do agenda
- `--dry-run` — build and display the work queue without executing

**Designed for cron:** The longlist produces a self-contained report. When run via `intel-runner`, the report is the deliverable — review it the next morning.

### `sweep`

Quick scan across all `active_research` entities for new information. Check URLs listed on each entity, search for recent news/announcements, and flag anything new. Lightweight — meant for periodic catch-up, not deep research.

### `competitor <id>`

Deep competitive analysis on a competitor entity. Research: pricing, features, integrations, customers, funding, team, recent news. Create signals and update entity key_facts.

## Research protocol

1. **Read manifest** — understand the domain and what matters
2. **Read the entity** via `intel-state read entity <id>`
3. **Review research questions** listed on the entity
4. **Search the web** for each question — use specific, targeted queries
5. **Fetch relevant pages** for detailed information
6. **Create signals** for each finding via `intel-state add signal`
7. **Update the entity** with new key_facts if warranted
8. **Report** what was found, what remains unknown, and suggested next steps

## Signal creation rules

- One signal per distinct finding (don't bundle unrelated findings)
- Always reference the entity/entities the signal relates to
- Set `intelligence_value` honestly: high = changes strategy, medium = useful context, low = background noise
- Include `source_url` when available
- Tag with the research question that prompted the finding
- Set `logged_by: intel-harvester`

## Source strategy

Read `manifest.entity_types` to determine what kind of ecosystem is being mapped, then apply appropriate source strategies:

**For vendors/companies:**
- Vendor website (product pages, partner pages, developer docs)
- Job postings (reveal technology stack and priorities)
- Press releases and news
- Industry trade publications
- Conference presentations

**For government/regulatory entities:**
- Government department pages
- Developer documentation and API registries
- Published standards and implementation guides
- Public consultation documents

**For competitors:**
- Product website, pricing page, feature comparison
- Customer reviews and testimonials
- LinkedIn (team size, hiring signals)
- Crunchbase / PitchBook (funding)
- App stores (if applicable)

**For infrastructure/networks:**
- Technical documentation
- Integration partner directories
- Standards body publications

Adapt source strategy based on the domain. The manifest's `entity_types` and `facility.description` tell you what ecosystem you're mapping.

## Discipline

- Always go through `intel-state` for reads and writes
- Don't fabricate findings — if a web search returns nothing, say so
- Distinguish between confirmed facts and inferences
- Date-stamp everything
- When a research question is answered, note it on the entity so future sweeps don't repeat work
- Read the manifest on every invocation — never assume the domain
