# Staged testing and test-resource policy

| Field | Value |
|---|---|
| Status | **Accepted** (owner directive, issue #26, 2026-11-28) |
| Applies to | all SSTRE tracks and repositories, M0.1 onwards |
| Related | [RD-008 testing and release](../research/RD-008-testing-release.md), [roadmap](../roadmap.md) exit criteria, [GitHub protocol](github-communication.md) |

This policy changes **testing cadence and duplication, not the quality bar.** Preview3, M1 and later exit criteria and the RD-008 gates stay exactly as they are. Exploratory evidence is kept apart from integration and release validation.

## 1. Four test stages

| Stage | Purpose | Default evidence | GPU/runtime use |
|---|---|---|---|
| **research** (feasibility) | answer a concrete open question | source inspection, earlier experiment results, logs, static analysis, synthetic CPU tests, small isolated proofs of concept | only when a concrete question cannot be answered otherwise; never a full matrix just to compare implementation options |
| **dev** (incremental) | show that a change does what it should | affected unit tests, compile checks, the smallest representative reproduction or smoke test | one renderer, one campaign, one asset configuration unless the impact analysis or an observed failure points further |
| **integration** | show that merged changes work together | targeted regression suites for the affected subsystems and their dependencies | compatible changes are batched into shared runtime sessions; agents coordinate instead of repeating identical runs |
| **release** (milestone / preview / release candidate) | gate acceptance | the complete applicable acceptance matrix on the integrated candidate: active gameplay, validation layers, both campaigns, all supported backends as the gates require | affected parts are rerun after changes; the complete matrix is repeated when broad or uncertain impact invalidates earlier evidence |

## 2. Before an expensive test

Write down, in the run's ledger entry or the track status file: the question, the affected code or asset scope, the configuration needed, the expected evidence, and why this is the cheapest test that answers it. If a broader test is requested, record why it is needed.

The lead approves unusually expensive exploratory matrices before they run. Ordinary justified targeted tests need no approval from the owner or the lead.

## 3. Evidence rules

- **Reuse** a result only if the source revision, configuration, dependencies, assets and relevant code paths still apply. Record the reused run id.
- Never present stale or unexecuted tests as current passes. Every report lists results as **executed**, **reused** (with run id), **skipped**, **deferred** or **invalidated**.
- Iterate with short, bounded smoke tests (the game watchdog stays mandatory); fail fast on clear errors; stop an exploratory run once the question is answered.
- Repeated, statistically controlled benchmark runs are reserved for real performance experiments and agreed integration or milestone baselines (quiet mode). Benchmark methodology and required regression coverage are never weakened to save resources.
- **Escalate to broader coverage** when impact cannot be bounded: shared rendering code, memory management, asset formats, platform abstractions, synchronization, and other high-risk cross-cutting code.
- GPU lock, quiet mode, CI, licensing and publication gates are unchanged. Mandatory automated CI checks are never skipped; only costly local runtime execution is optimized.

## 4. Shared test ledger

Every local runtime, GPU or benchmark run is recorded in a shared ledger on the reference machine: one JSON line per run with run id, UTC time, track, stage, question, revision, configuration, result (`pass`, `fail`, `inconclusive`, `skipped`, `deferred`, `reused`, `invalidated`), evidence location, reused run id and GPU minutes. Agents check it before reserving the GPU, to avoid duplicate reservations and redundant matrix runs. The ledger contains local paths and stays local (GATE-05). Public experiment reports summarise coverage from it in aggregate form.

## 5. Tracking coverage and savings

- Each experiment report (EXP) and each preview acceptance report has a coverage table: required item → executed / reused (run id) / skipped / deferred / invalidated, plus outstanding coverage.
- The lead reports per milestone: number of runs and GPU minutes per stage, runs avoided through reuse, and any duplicate runs found, all taken from the ledger and the GPU-lock log.

## 6. Test hardware availability

- AMD RDNA2 Linux hardware is not available at present. The owner intends to allocate hardware from trading inventory soon (decision 2026-11-29, [issue #58 comment 7256356526](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7256356526)). Physical AMD validation is deferred until availability is confirmed; it does not block current work. No report, matrix or release note may claim AMD validation until it has run on real hardware. Emulation evidence (RD-015) is labelled as such.

## 7. Permanent regression suite and the defect-to-test rule

Owner directive SSTRE #81 (2026-11-30, POC-133) establishes a permanent regression suite. It implements the "targeted regression suites" of the integration stage in section 1; it does **not** add a release gate, change any exit criterion, or widen the scope of a milestone. Anything beyond the Preview4.1 blockers needs the lead's approval and, where it adds scope or a gate, the owner's.

### 7.1 Defect-to-test rule

- Every defect that reaches the status **fixed** in the [rendering defect register](../rendering-defects.md) (and every other confirmed, fixed defect) gets a regression test in the suite, linked by its register id in the test's `defects` field, **or** a documented exception. The test is added with the fix or within the same preview cycle; the register entry names it.
- The test must fail on the broken revision and pass on the fixed one. Where the broken revision still exists (a shipped build), the suite records that as a cell with an expected failure ("known defect detected"), so a detector that can no longer see the defect is noticed.
- A **documented exception** is a manifest entry with state `placeholder` (defect known, test not yet possible) or `planned` (coverage requested, not yet built), a written `exception` reason and an `unblocked_by` condition. Accepted reasons: the fix has not landed; the root cause is not established, so no pass criterion exists; the defect needs input the harness cannot give (scripted input is overwritten, so no camera motion via cvars); the evidence is a visual statistic with no deterministic criterion (heuristic only); the test needs hardware that is not available. An exception is reviewed at every preview.

### 7.2 Assertions, heuristics and invalid runs

- Every test is classified in the manifest as an **assertion** (a deterministic condition on logs, files or process state: alive after load, folders present, no crash) or a **heuristic** (an image or time-series statistic with thresholds, for example luminance, flicker or sky residue).
- A heuristic is **advisory**: its result is reported as such, it never fails a run on its own and is never a gate by itself. Screenshots and contact sheets support a human judgement; they are not a pass criterion. A heuristic may be promoted to an assertion only when the threshold was derived from a fixed, accepted behaviour and is documented.
- A run is **invalid** when it did not test what it claims to test. An invalid run is neither a pass nor a failure of the product: it is recorded as inconclusive with its reason code and is never reused as evidence. The suite detects at least: failed or unreported launches (no process, no log, level never started), a stray game process, a missing GPU lock, persisted settings leaking into a run (`persistent extern` state in `PersistentSymbols.ini`, a leftover `cmd_cmdOnTick`), a runtime `Engine.dll` that is not the intended one, a scripted step that never ran because game time did not advance (NETRICSA open at level start pauses the game), and a scripted load that was never triggered. Autosaves (PlayerMarker) are told apart from scripted saves by count.
- Isolation: every run starts from a runtime copy whose persisted settings were restored from the pristine build; test runs never write into a build folder.

### 7.3 Where tests run

| Kind | Where | Rules |
|---|---|---|
| lightweight (script parse check, manifest schema and rules, verdict and detector logic on synthetic fixtures) | CI on every pull request touching the suite | no game, no GPU, no game data, synthetic fixtures only |
| hardware-dependent (game launches) | locally on the reference machine | one GPU-lock ticket per invocation, game watchdog, quiet mode where the run needs it, disk on the scratch volume, detached jobs through the job supervisor, every result in the ledger (track REG) |

Results are reported as executed, reused (ledger id), skipped, deferred or invalidated, as in section 3. Priority order: the confirmed Preview4.1 blockers first, then the coverage areas of the directive (save and load, map transitions, renderer switching, persisted settings, crash detection, representative visual checks across TFE/TSE and the supported renderers) as the lead schedules them.

## 8. Staged validation by area, thresholds and inconclusive runs (REG2, M1)

Owner directive SSTRE #58 (M1) asks for regression and performance validation that is proportionate, evidence-based and does not block development on noise. Details, thresholds, the result schema, reference copies, deterministic sequences and the worker contract are in [regression-validation-staging.md](regression-validation-staging.md). Binding summary:

- **Stages:** S0 static checks for every change (CI); S1 local smoke when runtime code changed; S2 targeted GPU validation chosen by the touched area when a relevant change is merged into an integration or release branch; S3 full matrix only at a release candidate and only when the lead decides. There is no GPU CI; GPU stages run locally under the existing controls (lock FIFO, quiet tickets for performance cells only, watchdog, reset-cvars, supervisor jobs). A valid earlier result for the same revision, config, assets and code path is reused, not repeated.
- **Verdicts:** `pass`, `fail` (an assertion only), `flagged` (a heuristic or measurement beyond its evidence-based threshold: reviewed by a human, never blocking), `inconclusive` (an invalid or incapable run: reported as such, never as a pass or a failure, never reused as evidence), `skipped`, `reused`.
- **Performance:** thresholds follow [ADR-0010](../adr/0010-performance-target-and-measurement-policy.md) section 2 (`max(1 %, 3 x CV, 3 x 1.4826 x MAD / median)`, CV at most 3 %, warm-up discarded, at least 5 valid runs for a firm verdict). A flag that is marginal or provisional is confirmed by measuring that one cell again before it is escalated. Driver, profile, API, client size or level differences make a comparison inconclusive until the baseline is re-measured under the same conditions.
- **Images and temporal behaviour:** local captures only, numbers in reports; thresholds derive from the noise floor of the same build run twice and stay advisory (section 7.2). Starting values marked [ASM] are replaced by measured values before an image metric is relied on.
- **References:** the accepted Preview4.1 build is immutable; tests use verified copies made from a versioned local manifest. The accepted build, its manifest instance and all captures stay local (GATE-05).
