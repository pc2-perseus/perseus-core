# Project workflows

A workflow automates an operation on a project: *when something happens*
(trigger), *if the project is in a certain shape* (conditions), *do this*
(actions).

```
Workflow
├── triggers   : list[WorkflowTrigger]    when should we look?
├── conditions : list[WorkflowCondition]  are we allowed to run?
└── actions    : list[WorkflowAction]     what do we do?
```

| File                                                               | What it holds                                                                    |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| `../../perseus/datamanager/ProjectWorkflow/Workflow.py`            | The workflow itself, plus `check_conditions()`                                    |
| `../../perseus/datamanager/ProjectWorkflow/WorkflowCondition.py`   | One condition: a stored expression + its parsed syntax tree                       |
| `../../perseus/datamanager/ProjectWorkflow/ConditionContext.py`    | The runtime environment a condition is evaluated in                               |
| `../../perseus/datamanager/ProjectWorkflow/evaluate_conditions.py` | Combines a list of conditions into one boolean                                    |
| `../../perseus/datamanager/ProjectWorkflow/Trigger`                | `WorkflowTrigger` (abstract), `WorkflowTriggerTime`, `WorkflowTriggerEvent`        |
| `../../perseus/datamanager/ProjectWorkflow/Action`                 | `WorkflowAction` (abstract), `WorkflowActionSendEmail`, `WorkflowActionEventTrigger` |
| `../../perseus/datamanager/ProjectWorkflow/WorkflowEvent.py`       | A durable record of one event occurrence, queued for the next engine tick         |
| `../../perseus/datamanager/ProjectWorkflow/WorkflowSubscription.py` | A project's enabled/disabled subscription and optional execution window           |
| `../../perseus/datamanager/ProjectWorkflow/WorkflowExecution.py`   | The durable history and outcome of workflow runs                                  |

Everything in this table is a `DatabaseItem`, so the usual `db_repr()` /
`load()` rules apply. Triggers, conditions, and actions are embedded in the workflow
document; subscriptions, executions, and queued events have their own records. For
how workflows actually get run—the tick, event queue, gating, and execution—see
[`../ProjectWorkflowExecution.md`](../ProjectWorkflowExecution.md).

## Implemented triggers and actions

The specification is intentionally broader than the current implementation. These are
the types the API, persistence layer, and execution engine currently understand:

| Kind | API `type` | Class | Important fields |
|---|---|---|---|
| Trigger | `time` | `WorkflowTriggerTime` | `cron_schedule_expression` |
| Trigger | `event` | `WorkflowTriggerEvent` | `event` |
| Action | `send_email` | `WorkflowActionSendEmail` | `recipient`, `subject`, `content`, optional CTA text/URL |
| Action | `event_trigger` | `WorkflowActionEventTrigger` | `event_name`, optional fixed `payload` |

Email recipients may be `PI`, `PC`, or a literal address. The email formatter expands
the configured text against the project at execution time. Event actions always add
the current project and workflow IDs; the listener uses the project ID to scope a
following event-triggered workflow to that project's subscription.

Actions such as changing project state, enabling/disabling another workflow, opening
a ticket, and producing a usage report are examples in the specification, not current
action implementations.

## Conditions in one paragraph

A condition is a **python-like expression string** that a user writes, for example `end - now < timedelta(days=30)`. It
is stored in the database as text. It is **never** run through `eval()`. Instead it is parsed into an abstract syntax
tree once, and that tree is evaluated by
[simpleeval](https://github.com/danthedeckie/simpleeval) against a namespace we control completely. An expression can
only reach the names and functions we explicitly hand it — there are no builtins, no imports and no modules in scope.

## How the evaluation works

The design splits into two phases that happen at very different times.

```mermaid
flowchart TD
    A["User writes an expression string"] --> B["WorkflowCondition(...)"]
    B --> C{"__post_init__<br/>parse + validate"}
    C -- " syntax error / unknown name " --> D["raise ValueError<br/>(never stored)"]
    C -- ok --> E["_parsed: AST<br/>stored in memory, not in Mongo"]
    F["Engine tick: workflow is due"] --> G["Workflow.check_conditions(project)"]
    G --> H["ConditionContext(project, db_manager, now)"]
    H --> I["evaluate_conditions(conditions, context)"]
    E -.-> I
    I --> J["condition.check(context)<br/>per condition"]
    J --> K["simpleeval evaluates the AST<br/>names + functions from the context"]
    K --> L["bool"]
```

### Phase 1 — when the condition is created

`WorkflowCondition.__post_init__` parses the expression **once** and rejects anything suspect immediately, by raising a
`ValueError`. A broken expression can therefore never reach the database.

Rejected at creation:

* syntax errors (`1 +`)
* anything that is not a single expression (`x = 1`)
* unknown names (`nonexistent_name > 1`, `__import__("os")`)
* expressions longer than `MAX_EXPRESSION_LENGTH` (1000 characters)
* a `logical_operation` other than `"and"` / `"or"`

Name checking is possible this early because the vocabulary is fixed and does not depend on a project: `ALLOWED_NAMES`
in `../../perseus/datamanager/ProjectWorkflow/ConditionContext.py` is the union of all `Project` fields, the special
names and the function names. Names bound by a comprehension (`[job for job in get_jobs()]`) are treated as local and
allowed.

The resulting tree lives in `_parsed`. It is deliberately **not** persisted (`db_repr()` strips it) and is rebuilt by
`__post_init__` after every `load()`.

### Phase 2 — when the engine decides a workflow is due

Once the execution engine's gates (subscription enabled, window, repetitions, cooldown - see
[`../ProjectWorkflowExecution.md`](../ProjectWorkflowExecution.md)) are all satisfied, it calls
`Workflow.check_conditions(project)`, which builds one `ConditionContext` and hands it to `evaluate_conditions`, which
walks the condition list.

`ConditionContext` is the answer to "what does this expression *mean*, for this project, at this moment, against this
database". It supplies simpleeval with the two things it needs — `names` and `functions` — and owns the data access
behind them.

The split matters: a `WorkflowCondition` is a **stored rule** that outlives any single evaluation and gets applied to
many projects, while a `ConditionContext`
is a **throwaway runtime environment** for exactly one check. Nothing about a project or a database connection is baked
into the stored condition.

Three properties of the context are worth knowing:

* **`now` is frozen** when the context is created. Every condition in one check sees the same instant, so a workflow
  checked at 13:59:59.9 cannot have one condition think it is before 14:00 and the next think it is after.
* **Names resolve lazily.** `names` is handed to simpleeval as a *callable*, not a dict, so a value is only computed if
  the expression actually mentions it. An expression that reads only `abbreviation` performs zero database queries — it
  never touches jobs, usages or resources.
* **Database items are cached.** `jobs`, `usages` and `resources` are loaded at most once per context and shared by
  every condition in the list. Five job-related conditions cost one query, not five.

### Combining several conditions

`logical_operation` connects a condition to the **next** one. The list is folded strictly from left to right, with **no
operator precedence**:

```
[a (or), b (and), c]   ->   (a or b) and c
```

Note this is *not* Python precedence, where `and` would bind tighter and give
`a or (b and c)`. The `logical_operation` of the last condition is unused. A workflow with no conditions may always run,
so an empty list evaluates to
`True`.

Python's `and` / `or` short circuit, so a condition that can no longer change the result is never evaluated — put cheap
checks first and expensive ones (`get_jobs`, `get_usage_*`) last.

### What happens when something goes wrong

| When       | Failure                                                      | Result                       |
|------------|--------------------------------------------------------------|------------------------------|
| Creation   | Syntax error, unknown name, too long                         | `ValueError` — never stored  |
| Evaluation | Missing attribute, type error, bad regex, DB returns nothing | Logged, condition is `False` |

The runtime rule is deliberate: a condition that cannot be evaluated must never let a workflow run. `check()` catches
the failure, writes it to
`production_logger` (with a traceback on `development_logger`) and returns
`False`.

### Why this is safe

There are two independent layers, and they catch different things.

**Layer 1 — the name allowlist, at creation.** The validator walks the tree for
`ast.Name` nodes and rejects anything outside `ALLOWED_NAMES`. This stops an expression from ever *naming* something
dangerous.

**Layer 2 — simpleeval, at evaluation.** Attribute access is not a name, so it survives layer 1 and is stopped here:
simpleeval blocks attributes prefixed with
`_` or `func_`, blocks `format`, `mro` and frame attributes, refuses modules, and caps `MAX_POWER`, `MAX_STRING_LENGTH`
and comprehension length. The failure surfaces as `FeatureNotAvailable`, which `check()` turns into `False`.

| Attempt                         | Blocked by                     |
|---------------------------------|--------------------------------|
| `__import__("os").system("id")` | Layer 1 — creation fails       |
| `open("/etc/passwd").read()`    | Layer 1 — creation fails       |
| `eval("1+1")`                   | Layer 1 — creation fails       |
| `title.__class__`               | Layer 2 — evaluates to `False` |
| `project.__class__.__mro__`     | Layer 2 — evaluates to `False` |
| `title.format()`                | Layer 2 — evaluates to `False` |

So do not read "it was accepted at creation" as "it is allowed". It means only that every *name* in it is known.

## Writing an expression

### Names

| Name                    | Type        | Meaning                                                                                        |
|-------------------------|-------------|------------------------------------------------------------------------------------------------|
| any `Project` attribute | —           | `title`, `abbreviation`, `start`, `end`, `member_ids`, `granted_resources`, `custom_fields`, … |
| `project`               | `Project`   | The project itself, if you prefer `project.title`                                              |
| `current_states`        | `list[str]` | The currently active states of the project                                                     |
| `now`                   | `datetime`  | The moment the workflow is being checked                                                       |
| `JobState`              | enum        | So you can write `JobState.RUNNING`                                                            |

### Operators

Comparisons (including chaining: `1 < x < 10`), `and`, `or`, `not`, `in`, arithmetic, ternary (`a if c else b`),
indexing, list and dict literals and comprehensions.

### Functions

`abs`, `all`, `any`, `datetime`, `float`, `int`, `len`, `max`, `min`, `round`,
`sorted`, `str`, `sum`, `timedelta` — plus:

| Function                                              | Returns                                                                                                                                                               |
|-------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `matches(value, pattern)`                             | `True` if the regex is found in `str(value)`; `False` if the value is `None`                                                                                          |
| `get_item(array, criteria)`                           | First item matching every key in `criteria`, else `None`. If several match and they carry `start`/`end`, the one covering `now` wins                                  |
| `get_jobs(...)`                                       | `list[Job]` for the project. Optional filters: `cluster_id`, `partition`, `state`, `priority`, `submitted_before/after`, `started_before/after`, `ended_before/after` |
| `get_usage_total(resource_id, ...)`                   | Total usage over **all** phases                                                                                                                                       |
| `get_usage_current_phase(resource_id, ...)`           | Usage inside the current phase, `0` if there is none                                                                                                                  |
| `get_used_contingent_total(resource_id, ...)`         | Same as `get_usage_total`, but using `ResourceUsage.total_contingent()`                                                                                               |
| `get_used_contingent_current_phase(resource_id, ...)` | Same, restricted to the current phase                                                                                                                                 |

All four usage functions accept the optional filters `before`, `after`,
`partition` and `priority`.

### Examples

```python
"'ComputeProjectRunning' in current_states"
"end is not None and end - now < timedelta(days=30)"
"matches(abbreviation, '^HPC-')"
"len(get_jobs(state=JobState.RUNNING)) > 100"
"get_usage_current_phase('core-h') > 0.9 * 1_000_000"
"get_item(granted_resources, {'resource_id': 'core-h'}).value > 1000"
```

## Domain rules baked into the usage functions

These mirror the aggregation in `../../perseus/services/Usage.py`; change them together.

* A **phase** is not a class. It is the `(start, end)` window of a
  `ResourceValue` in `Project.granted_resources`. The *current* phase is the one covering `now`; if none does, the
  `*_current_phase` functions return `0`.
* A usage belongs to a phase when it is fully contained in it (`phase.start <= usage.start and phase.end >= usage.end`).
* `Resource.resource_type` decides the aggregation: `cumulative` resources are **summed**, `snapshot` resources use the
  **latest** value by `usage.start`.
* Usage rolls up the **whole resource subtree**. `Resource.parent_oid` holds the parent's Mongo `_id` as a string, *not*
  its business `id`, so the lookup goes through `db_id`. The walk is recursive and cycle-safe.
* Usage is summed across **all compute projects** of the project.

## Where the database manager comes from

`Workflow.check_conditions` is decorated with `@inject` and takes
`db_manager: DatabaseManager = Provide["db_manager"]`, resolved from
`Container` in `../../perseus/container.py`. The string form is used on purpose so this package never imports
`perseus.container` — that would invert the layering (`datamanager` → `container` → `services`).

A `Workflow` is loaded from the database by `DatabaseManager`, not built by the container, so constructor injection is
not available to it. This is the one place in `../../perseus` using `@inject` outside the API layer.

> **The container must be wired.** `../../perseus/container.py` lists
> `.datamanager.ProjectWorkflow` in its `WiringConfiguration`, and `main.py`
> constructs a `Container`, so anything running inside the application is fine.
> In a script or test that never builds a container, `db_manager` stays an
> unresolved `Provide` marker; the first condition that touches the database
> then fails and evaluates to `False` **without an obvious error**. Either build
> a `Container` first, or pass `db_manager=` explicitly — an explicit argument
> always wins over the injected one.

`ConditionContext` can also be obtained from the container directly, which supplies `db_manager` and lets the caller
fill in the rest:

```python
context = container.condition_context(project=project)
```

## Extending

**A new function in expressions.** Add it to `STATIC_FUNCTIONS` in
`../../perseus/datamanager/ProjectWorkflow/ConditionContext.py` if it needs no project, or add a method plus its name to
`CONTEXT_FUNCTION_NAMES` if it does. `ALLOWED_NAMES` is derived from both, so the creation-time validator picks it up
automatically — do not maintain a second list.

**A new name.** Add it to `SPECIAL_NAMES` and handle it in
`ConditionContext.resolve_name`. Keep the resolution lazy; `resolve_name` is only called for names the expression
actually uses.

**A new trigger.** Subclass `WorkflowTrigger`, implement
`poll(context: TriggerPollContext) -> list[TriggerFiring]`, and set a unique
`TYPE: ClassVar[str]`. Add the class to `WORKFLOW_TRIGGER_TYPES` in
`Trigger/__init__.py` and to the trigger payload/response unions there—that
one dict is the single source of truth `Workflow.load()`,
`WorkflowProvider.validate_workflow_trigger` and the payload-to-domain
construction all read from, so nothing else needs to change. See
[`../ProjectWorkflowExecution.md`](../ProjectWorkflowExecution.md) for how
`poll()` is called and what `TriggerPollContext` carries.

**A new action.** Same shape: subclass `WorkflowAction`, implement `run(project,
workflow)`, set `TYPE`, add payload and response models, and register all three in the
discriminated unions and `WORKFLOW_ACTION_TYPES` in `Action/__init__.py`.
