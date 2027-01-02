# DESIGN — TUI

## Design Overview

The TUI surface is an interactive terminal screen (`psd-timelapse tui`) over the aggregates the CLI already owns: the job queue, the three debug pipeline stages, and the workspace initializer. It exists to remove three friction points of the plain commands — copying job UUIDs between invocations, one-shot status snapshots that go stale, and hand-typed paths. It adds no behaviour of its own: every action maps to an existing CLI verb, so anything the screen can do is also scriptable.

The crate is deliberately split in two halves so the behaviour is testable without a terminal. The **pure** half is the state, the key map, the state folding, and the drawing: keys become a state change plus one intent, worker reports fold into the state, and the drawing is a function from state to any ratatui buffer (including `TestBackend`). The **effects** half is the crossterm event loop and the aggregate calls. The surface consumes one dependency aggregate, so it never names a container, an orchestrator, or a capability.

`NO_COLOR` is honoured throughout, and every state carries a glyph and a word — colour is never the only signal.

## Design Requirements

### DS-TUI-001: Layer shape and dependency seam

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Taxonomy | value objects, constants, intents, worker reports, error | `layer.taxonomy` | `taxonomy_tui_*.rs` — no I/O, no aggregate handles |
| Utility | stateless mechanics shared by the screens and the controller | `layer.utility` | `utility_tui_*.rs` — formatting, text editing, styles, pipeline paths, report channel |
| Contract | the handles the surface is allowed to call | `layer.contract` | `contract_tui_dependency_aggregate::TuiDependencyAggregate` |
| Surface | smart surfaces (effects) and passive screens (drawing) | `layer.surface` | `surface_*.rs` |
| Root | composition and wiring only | `layer.root` | `root_tui_container::TuiContainer` |

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Forbidden | what the surface must never import | `layer.forbidden` | containers, orchestrators (`agent_*`), capabilities, contract protocols |
| Wiring | who builds the aggregates | `layer.wiring` | `TuiContainer::new()` in the CLI entry point, once per launch |

### DS-TUI-002: Command surface and exit codes

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Signature | one entry point for the CLI | `cmd.sig` | `run_tui_command(args: &[String], dependencies: TuiDependencyAggregate) -> i32` |
| No arguments | the only accepted invocation | `cmd.args` | `psd-timelapse tui` |
| Help | `--help` / `-h` / `help` prints the usage block and exits 0 | `cmd.help` | `TUI_USAGE` to stderr |
| Usage error | any other argument | `cmd.usage` | `usage error: tui accepts no arguments (got '<arg>')`, exit 1 |
| Success | the operator quit the session | `cmd.ok` | exit 0, terminal restored |
| Runtime error | the terminal could not be started or restored | `cmd.err` | `tui error: <detail>`, exit 1 |
| TTY guard | stdin and stdout must both be TTYs | `cmd.tty` | `tui error: ... requires an interactive terminal`, exit 1 |

### DS-TUI-003: Tabs and global navigation

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Jobs | queue list plus selected-job detail (landing tab) | `tab.jobs` | `1` |
| Pipeline | stage-by-stage debug view | `tab.pipeline` | `2` |
| Workspace | `init` invariants plus the `init` action | `tab.workspace` | `3` |
| Help | key map, CLI equivalents, accessibility | `tab.help` | `4` |
| Cycling | `Tab` / `Shift-Tab` wrap through all four | `tab.cycle` | order `Jobs → Pipeline → Workspace → Help → Jobs` |
| Help return | `?` opens Help, `Esc` returns to the previous tab | `tab.help_return` | previous tab is remembered |
| Quit | `q` or `Ctrl-C` | `tab.quit` | immediate when idle, confirm dialog while a worker runs |

### DS-TUI-004: Jobs tab

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| List row | glyph, short id, status word, last percent, PSD file name | `jobs.row` | `○ a1b2c3d4  queued     42%  fixture-simple.psd` |
| Detail pane | full id, status, input, output, stage, `█░` progress, next step | `jobs.detail` | one `label   value` line per field |
| Movement | `↑` `↓` / `j` `k`, `g` `G`, `Home` `End` | `jobs.move` | selection clamps to the list; an empty list keeps index 0 |
| Refresh | `s` / `F5`, plus every 2 s automatically | `jobs.refresh` | `job list` plus a `job status` poll of the selected job |
| Merge | a refresh keeps the last-known telemetry of surviving jobs | `jobs.merge` | `percent`/`stage` survive; new rows start without telemetry |
| Empty state | names the next keystroke | `jobs.empty` | `Press n to queue your first PSD.` |

### DS-TUI-005: Pipeline tab

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Stages | `Scripting`, `Animator`, `Compositor`, in run order | `pipeline.stages` | one row per stage, `PIPELINE_STAGES` |
| Verbs | same aggregates as `debug scripting\|animator\|compositor` | `pipeline.verbs` | scripting `orchestrate`, animator `orchestrate`, compositor `prepare_scene` |
| Path | `e` focuses the PSD path field, `Enter`/`Esc` leaves it | `pipeline.path` | defaults to the selected job's input |
| Transport | `t` toggles `mcp-stdio` ↔ `fake` | `pipeline.transport` | same value as `--effectcraft-transport` |
| Run | `Enter` starts the run on a worker thread | `pipeline.run` | refused while another worker is busy |
| Rows | `·` pending, spinner running, `✓` done with artifact, `✗` failed with error | `pipeline.rows` | a failure stops the run; later rows stay pending |

### DS-TUI-006: Workspace tab

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Root | the process working directory at launch | `workspace.root` | shown in full |
| `.gitignore` check | the `.psd` entry exists | `workspace.gitignore` | `✓ .gitignore lists .psd` / `✗ .gitignore has no .psd entry` |
| `.psd` check | the link exists, with its target when it is a symlink | `workspace.link` | `✓ .psd link present -> <target>` / `✗ .psd link missing` |
| Action | `i` or `Enter` runs `init` | `workspace.init` | both operations, then refresh the checks |

### DS-TUI-007: Dialogs

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| New job | type a PSD path, `Enter` queues it | `dialog.new` | PSD is validated first; a rejection reopens the dialog with the error |
| Render | choose `mp4` or `png-sequence`, `Enter` starts | `dialog.render` | `Tab`/`←`/`→` toggles the format |
| Cancel | confirm `job cancel` | `dialog.cancel` | `y` cancels, `n`/`Esc` keeps |
| Quit | confirm leaving while a worker runs | `dialog.quit` | `y` quits, `n`/`Esc` stays |
| Dismissal | `Esc` closes any dialog without acting | `dialog.esc` | the tab underneath keeps its state |

### DS-TUI-008: Pure key handling

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Signature | keys never execute effects | `keys.sig` | `handle_key(state: &mut InteractiveTuiState, key: KeyEvent) -> TuiIntent` |
| Intents | one variant per effect | `keys.intents` | `None`, `Quit`, `RefreshJobs`, `RenderJob`, `CancelJob`, `NewJob`, `RunPipeline`, `RunInit` |
| Execution | one entry point for every effect | `keys.exec` | `execute_intent(state, intent, dependencies, sender)` |
| Repeat guard | only `KeyEventKind::Press` is handled | `keys.press` | key release/repeat events are ignored |
| Testability | no I/O in this half | `keys.pure` | unit tests drive `handle_key` with synthetic `KeyEvent`s |

### DS-TUI-009: Screen layout

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Minimum size | smallest terminal that is drawn | `layout.min` | 78×22 cells |
| Rows | header, tab bar, body, key hints, status line | `layout.rows` | heights 1, 1, `Min(8)`, 1, 1 |
| Jobs body | list 46% / detail 54% | `layout.jobs` | two columns |
| Pipeline body | path plus transport, then the stage list | `layout.pipeline` | header `Length(3)`, stages `Min(3)` |
| Dialogs | centred over a cleared rectangle | `layout.dialog` | New job 70×8, Render 70×9, confirms 56×7 |
| Too small | explains the minimum instead of drawing a broken frame | `layout.tiny` | `need at least 78x22, now <w>x<h>` |

### DS-TUI-010: Background work and refresh cadence

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| One worker | at most one render or pipeline run in flight | `worker.one` | a busy marker blocks a second start with a hint |
| Tick | redraw and drain worker reports every 200 ms | `worker.tick` | `TUI_TICK` |
| Auto refresh | list plus selected-job status every 2 s | `worker.refresh` | `TUI_REFRESH_INTERVAL` |
| Reports | `RenderFinished`, `StageFinished`, `PipelineFinished` | `worker.report` | value-object payloads; a closed channel is not an error |
| Terminal restore | raw mode and alternate screen restored on every exit path | `worker.restore` | guard restores once, including early returns |

### DS-TUI-011: Accessibility and colour

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| `NO_COLOR` | set and non-empty disables colour | `a11y.no_color` | every colour resolves through one `paint` helper |
| Glyph + word | every state carries both | `a11y.glyph` | `○ queued`, `● running`, `✓ completed`, `✗ failed`, `⊘ cancelled` |
| Keyboard first | every action has a keyboard path | `a11y.keys` | the Help tab lists the whole map |
| Cost model | no animation frames beyond a 200 ms spinner tick | `a11y.cost` | idle CPU stays at one wake-up per tick |

### DS-TUI-012: Destructive-action policy

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Render | only queued jobs, only while idle | `safety.render` | otherwise a toast names the reason and the next key |
| Cancel | only queued or running jobs, always confirmed | `safety.cancel` | `y` in a modal, never a bare keystroke |
| Quit | confirmed while a worker runs | `safety.quit` | `ConfirmQuit` dialog |
| Errors | name the next step | `safety.errors` | `render failed: <err> — press s to refresh, then n to queue a new run` |

### DS-TUI-013: Help tab

| Variant | Use case | Token | Value |
|---------|----------|-------|-------|
| Key map | every binding, grouped by tab | `help.keys` | tabs, movement, actions, dialogs |
| CLI equivalents | the command each action mirrors | `help.cli` | `job run\|render\|list\|status\|cancel`, `init`, `debug ...` |
| Accessibility note | states what the screen cannot offer | `help.a11y` | no screen-reader tree; use the CLI equivalents |

## Reference

| Artifact     | Purpose                                         | Link |
|--------------|-------------------------------------------------|------|
| PRD          | Business goals, user stories, and scope         | [PRD.md](../../PRD.md) |
| BACKLOG.md   | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| ROADMAP.md   | Timeline, phasing, and dependencies             | [ROADMAP.md](../../ROADMAP.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infra     | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
