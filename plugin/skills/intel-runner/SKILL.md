---
name: intel-runner
description: >-
  The scheduler for an intel-state facility — sets up and runs overnight longlist research, recurring source sweeps, and scheduled briefings via cron. Trigger on "schedule overnight research", "set up a recurring sweep", "run the nightly job", or "automate the facility".
---

# intel-runner

Automated research scheduler for the intel-* skill suite. Sets up cron jobs for unattended overnight research, periodic sweeps, and recurring briefings. Uses CronCreate to schedule prompts that invoke intel-harvester and intel-orchestrator.

## Trigger

`/intel-runner` (with subcommand)

## Invocation patterns

```
/intel-runner overnight
/intel-runner overnight --tier p1 --max 20
/intel-runner sweep-schedule
/intel-runner briefing-schedule
/intel-runner status
/intel-runner stop
```

## Subcommands

### `overnight`

Set up a one-shot late-night longlist research run. Schedules `intel-harvester longlist` to fire once at the next occurrence of a late-night window (default: ~1:30 AM local).

**What it does:**
1. Reads `intel-state/manifest.yaml` to confirm the facility exists
2. Runs `intel-state status` to show current state
3. Builds a preview of the longlist work queue (via `intel-harvester longlist --dry-run`)
4. Asks the user to confirm the research plan
5. Creates a one-shot cron job (recurring: false) scheduled for ~1:30 AM
6. Reports the job ID and expected fire time

**The cron prompt it schedules:**
```
Run /intel-harvester longlist [options]. Write the longlist report to intel-state/reports/longlist-YYYY-MM-DD.md. Do not ask for confirmation — run the full queue unattended.
```

**Options passed through to longlist:**
- `--tier <p0|p1|p2|p3>` — only research at this priority or higher
- `--max <N>` — cap the number of items researched
- `--entities-only` / `--agenda-only` — scope the run
- `--at <HH:MM>` — override the fire time (default: 01:30)

### `sweep-schedule`

Set up a recurring sweep every N hours (default: 8 hours). Quick lightweight check across active entities for new information.

**The cron prompt:**
```
Run /intel-harvester sweep. Summarize any new findings. If high-value signals are found, note them prominently.
```

**Options:**
- `--every <hours>` — interval in hours (default: 8, min: 1)

### `briefing-schedule`

Set up a recurring morning briefing. Schedules `intel-orchestrator briefing` to fire daily at a specified time (default: ~8:00 AM local).

**The cron prompt:**
```
Run /intel-orchestrator briefing. Present the full briefing output.
```

**Options:**
- `--at <HH:MM>` — override the fire time (default: 08:00)

### `research-loop`

Set up recurring longlist research that runs every N hours. Unlike `overnight` (one-shot), this repeats until stopped or the 3-day session limit.

**Options:**
- `--every <hours>` — interval (default: 12)
- `--tier`, `--max`, `--entities-only`, `--agenda-only` — passed through to longlist

### `status`

List all active intel-runner cron jobs in this session. Show job ID, schedule, next fire time, and what each job will do.

### `stop [job-id | all]`

Cancel a specific cron job by ID, or cancel all intel-runner jobs.

## Cron timing conventions

- **Overnight longlist**: ~01:30 AM (one-shot, off-peak)
- **Sweep schedule**: every 8h, offset from a random minute (e.g., `17 */8 * * *`)
- **Morning briefing**: ~08:03 AM daily
- **Research loop**: every 12h, offset minute

All times are local. Minutes are deliberately offset from :00 and :30 to avoid fleet congestion.

## Session limits

CronCreate jobs are session-only and auto-expire after 3 days. This skill will:
- Warn the user about the 3-day limit when scheduling recurring jobs
- Suggest re-running `/intel-runner` to re-establish schedules after a new session starts
- Note that one-shot jobs (overnight) are unaffected — they fire once and self-delete

## Safety

- **Overnight runs are unattended** — the longlist prompt includes "do not ask for confirmation"
- **New entity candidates are logged but NOT auto-created** — the longlist report lists them for morning review
- **Rate limiting** — the longlist naturally throttles via sequential web searches; no additional throttling needed
- **Report is always written** — even if the run is interrupted, partial results are saved to the longlist report

## Discipline

- Always confirm with the user before scheduling (show the plan first)
- Always report the cron job ID so the user can cancel if needed
- Use `intel-state status` to verify the facility exists before scheduling
- Never schedule research on a facility that hasn't been initialized
- Log scheduled jobs to `intel-state/reports/runner-log.md` for audit trail
