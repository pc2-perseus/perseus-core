# How project workflows are executed

> This document describes the execution engine as it is currently implemented.
> The original requirements are in `Project-Workflow-Spec.html` at the repository
> root. Not every action proposed there exists yet. For the workflow data model and
> condition language, see
> [`datamanager/ProjectWorkflow.md`](datamanager/ProjectWorkflow.md).

A workflow says *when something happens* (trigger), *if the project is in a certain
shape* (conditions), *do this* (actions). This document explains who actually makes
that happen, and when.

## The core idea: a heartbeat

Nothing in the system "waits" for a workflow. Instead PERSEUS registers **one single
cron job that runs every minute**. That is the heartbeat, and each beat is called a
**tick**.

Every minute the tick wakes up and asks one question:

> *Since the last time I woke up, did anything happen that should start a workflow?*

That is all. There is no scheduler juggling hundreds of timers — just one clock that
ticks, looks around, and does the work.

## Why "since the last time" matters

This is the important detail. The tick does not ask *"is it exactly 3:00 right now?"*.
It asks *"was there a 3:00 in the window between my last beat and now?"*

That one difference buys a lot:

| Situation | Window | Result |
|---|---|---|
| Normal operation | 10:04 → 10:05, one minute | Business as usual |
| Restarted at 2:59, back at 3:05 | 2:58 → 3:05, seven minutes | The daily 3am workflow still runs, six minutes late. Nothing silently lost |
| Down for two weeks | Capped at 24h | At most **one** catch-up run per subscribed project, not two weeks of emails at once |

The engine stores the timestamp of its last completed tick in
`PersistentServiceStorage`, so this survives restarts. The cap comes from
`WORKFLOW_CATCHUP_MAX_SECONDS` (default 24h).

The catch-up window applies to **time triggers**. Events that were already written to
the durable event mailbox remain pending until a tick consumes them, even when they
are older than the time-trigger catch-up window.

## What one tick does

```mermaid
flowchart TD
    A["Tick wakes up (every minute)"] --> B{"Previous tick<br/>still running?"}
    B -- yes --> Z["Log and skip"]
    B -- no --> C["Drain the event mailbox"]
    C --> D["For each workflow:<br/>did any trigger fire in the window?"]
    D -- no --> D2["Skip workflow"]
    D -- yes --> E["Load the subscribed projects"]
    E --> F{"Project exists?<br/>Subscription enabled?<br/>In its time window?<br/>Firing applies to project?<br/>Repetitions left?<br/>Cooldown expired?"}
    F -- no --> F2["Skip this project"]
    F -- yes --> G["Evaluate the conditions"]
    G -- false --> G2["Skip this project"]
    G -- true --> H["Write WorkflowExecution (running)"]
    H --> I["Run actions in order,<br/>stop at the first failure"]
    I --> J["Update WorkflowExecution<br/>(success / failed)"]
    D2 --> K["After all workflows:<br/>mark events consumed,<br/>store last_tick"]
    F2 --> K
    G2 --> K
    J --> K
```

### 1. "Am I already busy?"

If the previous tick is somehow still running — a slow mail server, say — this one logs
*"still busy, skipping"* and goes back to sleep. Nothing is lost, because the next
beat's window will simply be two minutes wide instead of one.

### 2. "Which events came in?"

Events are collected separately (see [Events](#how-events-work) below). The tick takes
a snapshot of all unconsumed events whose occurrence time is not in the future. Events
created while actions are running are therefore not part of the current snapshot.

### 3. "Which workflows woke up?"

It loads all workflows and asks each trigger: *did you fire in this window?*

* A **time trigger** (`0 3 * * *`) checks in UTC whether a matching minute falls inside
  the window. Several missed matches collapse into one firing at the latest matching
  minute.
* An **event trigger** (`project_state_changed`) checks whether a matching event is
  sitting in the mailbox.

A workflow's triggers are OR'd, so one is enough. If nothing fired, the workflow is
skipped immediately — this is the cheap check, and most workflows fail it most minutes.

### 4. "Who subscribed?"

For each woken workflow, look up the projects subscribed to it. One workflow, many
projects — this is the fan-out.

### 5. "Is this project allowed to run it right now?"

The project is loaded first; an orphaned subscription whose project was deleted is
ignored. Then the engine applies these gates, cheapest first:

| Gate | Question |
|---|---|
| `enabled` | Is the subscription switched on? |
| Window | Are we inside its `start`/`end` — or the project's, if the subscription sets none? |
| Project scope | Does at least one firing apply to this project, or to all projects? |
| Repetitions | Has it already hit `workflow.repetitions`? Counted over **all** runs ever, so switching a subscription off and on again does not reset it |
| Cooldown | Is it still cooling down from the last run? The spec's rule: *the cooldown beats the trigger* |

Fail any one → skip this project, move to the next.

### 6. "Do the conditions hold?"

Only now, for projects that survived every gate, are the condition expressions
evaluated (`project.end <= now + timedelta(days=30)` and friends). This is last on
purpose: some condition helpers hit the database, so we only pay for them once
everything cheaper has already said yes. A condition error is logged and treated as
`False`, so it never accidentally permits an execution.

### 7. Run the actions, in order

Run the actions one after another in their configured order. If one raises an
exception, the execution is marked failed and the remaining actions are not run.

The action types currently implemented are:

| Type | Effect |
|---|---|
| `send_email` | Sends a formatted email to the project's PI, PC, or a literal email address. Subject, content, and optional call-to-action fields use the normal project email formatter. |
| `event_trigger` | Emits a named Blinker signal with the project/workflow IDs and an optional fixed payload. If a workflow listens for that event, it can react on the next tick. |

Other actions mentioned by the specification, such as changing project state,
enabling another subscription, opening a support ticket, or generating a usage
report, are not part of this implementation yet.

### 8. Write it down

A `WorkflowExecution` row records which project, which workflow, when, and whether it
succeeded or which action broke. This log is what the cooldown and repetition counters
read next time, and what the frontend shows in the project details table.

One subtlety: **the row is written before the actions run**, not after. If PERSEUS
crashes halfway through sending an email, the run is still recorded — otherwise the
workflow would look "never run" and retry every single minute forever.

All execution rows count toward repetitions and cooldown, including `failed` and
crash-left `running` rows. The timestamp is the start of the run, not its completion.

## How events work

Time triggers are easy: the tick can just do the arithmetic. Events are trickier,
because an event happens *instantly*, at some arbitrary moment, and the tick might be
50 seconds away.

So events go through a **mailbox**:

1. At startup each application worker collects every event name any workflow listens
   for and subscribes to those process-local signals. The listener also resynchronizes
   when workflows are added, updated, or deleted, and once at the start of every tick.
2. When such an event fires anywhere in PERSEUS, the listener does **not** run a
   workflow. It writes a note to the database: *"event X happened at 10:04:37, and it
   was about project Y."*
3. At the next tick the engine empties the mailbox and hands the notes to the triggers.

Three useful consequences fall out of this:

* **Recorded events survive a restart.** Once the listener has persisted an event it
  lives in the database, not in memory. Naturally, PERSEUS cannot record signals that
  occur while no application process is running.
* **Events know their project.** If the event was about project Y specifically (such as
  "project Y changed state"), the workflow runs *only* for project Y. If no project is
  attached, it fans out to everyone subscribed.
* **Loops cannot run away inside a tick.** A workflow action can fire an event, and
  that event can wake another workflow—but only on the *next* tick. This makes a chain
  advance at most one hop per tick instead of recursing immediately. Cooldown and
  repetitions can bound it further.
* **Payloads are deliberately limited.** Primitive JSON values are kept, ObjectIds
  become strings, datetimes become ISO strings, and database/domain objects or other
  unsupported values are dropped. Nested dictionaries and lists are sanitized too.

After all workflows have been inspected, the snapshot rows are marked `consumed`
rather than deleted. They remain available as an audit trail. If the tick aborts before
this final step, they remain unconsumed and are offered again on the next tick.

## Startup and configuration

Workflow execution is enabled by default and controlled by two environment variables:

| Variable | Default | Meaning |
|---|---:|---|
| `WORKFLOW_ENGINE_ENABLED` | `True` | Starts event listeners and the execution engine. Values `true` and `1` enable it. |
| `WORKFLOW_CATCHUP_MAX_SECONDS` | `86400` | Maximum look-back interval for missed time-trigger matches. |

Blinker signals exist only inside one process, so **every worker starts a
`WorkflowEventListener`** and writes observed events to the shared database. Only the
primary worker registers the once-per-minute `WorkflowEngine.tick()` cron job. This is
important when changing application startup: starting an engine in every worker would
allow the same workflow to be processed concurrently.

Time schedules use five fields: minute, hour, day of month, month, and day of week
(`0` is Sunday). The current parser supports `*`, `*/n`, comma-separated values, and
plain numeric values. Ranges (`1-5`), named months/weekdays, six-field schedules, and
macros such as `@daily` are not interpreted by the execution engine. Any friendly
placeholder must be converted to a supported five-field expression before storage.

## Where the pieces live

| Component | Responsibility |
|---|---|
| `perseus/services/project_workflow/engine/engine.py` | Tick window, trigger polling, subscription gates, action execution, event consumption, and `last_tick` persistence |
| `perseus/services/project_workflow/engine/listener.py` | Converts process-local signals into durable `WorkflowEvent` rows |
| `perseus/services/project_workflow/engine/initialize_workflow_engine.py` | Starts listeners and registers the primary worker's cron job |
| `perseus/datamanager/ProjectWorkflow/Trigger/` | Trigger contract and the time/event implementations |
| `perseus/datamanager/ProjectWorkflow/Action/` | Action contract and the email/event implementations |
| `perseus/services/project_workflow/execution/` | Reads and writes the execution history used by the gates and API |

## A worked example

The "Project End Email" workflow from the spec, stored with the supported daily UTC
schedule `0 3 * * *`: condition
`project.end <= now + timedelta(days=30)`, action *send email to PI and PC*,
repetitions `1`.

| Tick | What happens |
|---|---|
| 09:00 | The daily trigger's minute is not in the window. Skipped in microseconds |
| 03:00 | The trigger fired. 40 projects subscribed, all enabled and in window, none run before. Conditions evaluated for each: 3 projects end within 30 days. Those 3 get an email, 37 do not. Three log rows written |
| 03:00 next day | The trigger fires again. Those 3 projects now have 1 execution each and the maximum is 1, so they are filtered out at the repetitions gate — before conditions are even evaluated. The other 37 are checked again as usual |

## Why the design looks like this

**No cron job in PERSEUS can be removed.**
[`add_cronjob`](../perseus/utils/add_cronjob.py) throws away the handle `aiocron`
returns, so once a job is registered it stays until restart. Registering one cron job
per time trigger would mean building removal infrastructure first, and every workflow
edit would need to re-register. One fixed tick avoids all of that — and gives
catch-after-downtime for free.

**Triggers stay dumb.**
A trigger only has to answer *did I fire in this window?*. It knows nothing about
projects, subscriptions, cooldowns or actions. All orchestration lives in the engine.
Adding a new trigger type later is one new class with one method, plus one registry
entry — and nothing else changes.

**The tick is driven by an explicit `now`.**
The tick takes the current time as a parameter rather than reading the clock deep
inside its scheduling logic, which makes catch-up and gate behavior testable without
waiting a real minute. Condition evaluation uses its own context timestamp created
when conditions are checked.

## Delivery guarantees and failure boundaries

This engine deliberately favors avoiding an endless retry loop over exactly-once
delivery:

* A run is recorded before its first action, but recording it and performing the
  external action are not one transaction. A process crash can therefore leave a
  `running` row even if an email or signal was partly delivered.
* A failure in one workflow/project pair is logged and does not stop other
  subscriptions from being processed.
* Multiple trigger matches for the same workflow are coalesced: each subscription is
  processed at most once per tick.
* The process-local lock prevents overlapping ticks in one engine instance. It is not
  a distributed lock; correctness depends on registering the engine only in the
  primary worker.
