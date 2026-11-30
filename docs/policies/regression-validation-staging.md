<!--
SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
SPDX-License-Identifier: GPL-3.0-only
-->
# Staged regression and performance validation, thresholds and worker contract (REG2)

| Field | Value |
|---|---|
| Status | **Draft for lead review** (REG2, M1; implements owner directive [#58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58) c7287432885) |
| Applies to | the REG suite (`tests/regression/`), the POC-33 benchmark harness v2 and every track that validates a change |
| Related | [testing policy](testing-policy.md) (sections 1, 3, 7, 8), [ADR-0010](../adr/0010-performance-target-and-measurement-policy.md) (sections 2 and 4), [RD-014 annex A](../research/RD-014-annex-a-benchmark-harness-v2.md) |
| Code | `tests/regression/reg2/` (standard-library Python; image comparison needs numpy and Pillow) |

REG2 is a **layer**, not a new framework. It extends the REG runner and the harness v2 through adapters, adds no gate, changes no exit criterion, and does not touch their scripts beyond one optional output step in `reg-run.ps1`. Everything below that needs a GPU runs locally on the reference machine under the existing controls: GPU lock FIFO, quiet tickets (never `wait-quiet` inside the track's own ticket), game watchdog, reset-cvars before every run, detached jobs through the supervisor. There is no GPU CI and none is assumed.

## 1. Staged checks

| Stage | What | Where | When |
|---|---|---|---|
| **S0 static** | manifest and schema checks, script parse, REG2 unit tests on synthetic data, GATE-05 | CI (no game, no GPU) | every change |
| **S1 local smoke** | `REG-LOAD-001`, `REG-CRASH-001` (alive after load, renderer start) | reference machine, one lock ticket, not quiet | a change that touches runtime code |
| **S2 targeted GPU validation** | perf cells, image/temporal sequences, REG cells chosen by the touched **area** | reference machine, FIFO; quiet only for perf cells | a relevant merge into an integration or release branch |
| **S3 full matrix** | everything, including optional cells | reference machine | release candidate; the lead decides |

Areas (render path, lights, geometry, effects and particles, UI, loading and saves, asset pipeline) and the checks of each are data in `reg2/config/stages.json`; `python -m reg2 plan --event change|merge|release --paths ...` (or `--git-repo R --base B --head H`) prints the proposed plan with an estimate of GPU minutes. Rules:

- Documentation, schema, workflow and test-only changes get S0 only. Source code that matches no area gets S1 and a request to the lead for an area; it never escalates to S2 by itself and never skips validation silently.
- The plan only **proposes**. With `--revision` and `--ledger` it lists earlier valid ledger results (pass or fail, never inconclusive or invalidated) as `reuse_candidate`; whether revision, config, assets and code path still match is the caller's decision (testing policy section 3). A valid run is not repeated.
- Quiet-mode checks (perf cells) run last and in one ticket. Image/temporal sequences and REG cells do not need quiet mode.
- A check whose harness does not exist yet is listed with `status: planned`; the plan names it so that the gap is visible, it does not invent a result.

## 2. Result model

Every REG run, harness v2 batch and worker job can emit one **run-result** document (`reg2/schemas/run-result.schema.json`): per-run provenance plus one cell per test or measurement.

- **Provenance:** build label and, where known, reference id and manifest version, engine/RTGL1/game/umbrella revisions, pack manifest id, identity of the loaded SSTRE binaries (name and hash, never game data); OS, CPU, GPU name, **driver**, VRAM, toolchain versions (python, PowerShell, PresentMon, compiler), display client size and mode, render size, **profile** name and hash; scene mode (demo, live checkpoint, frozen checkpoint, sequence), cvars set by the run and whether the reset-cvars hook ran; isolation (GPU lock, quiet, watchdog, network off), the **CPU/GPU load guard** result with its measured and limit values, and **warm-up** handling (runs and seconds discarded, cold-cache run recorded).
- **Adapters (read-only):** `convert-reg` turns a REG `results.json` into a run-result (`reg-run.ps1` now writes `run-result.json` next to it; `-NoReg2` skips this and it never changes the exit code); `convert-perf1` does the same for harness v2 cell summaries and their per-cell `config.json`. Harness v2 itself is not modified; direct emission from the harness is a later, optional step for the PERF1 owner.
- **Status vocabulary** (the same words everywhere):

| Status | Meaning | May block? |
|---|---|---|
| `pass` | the condition held, the metric is inside its threshold, or an expected failure (a known defect detected by a control) occurred | no |
| `fail` | an **assertion** (deterministic condition on logs, files, process state) did not hold as expected | the only status that may |
| `flagged` | a heuristic or measurement is beyond its evidence-based threshold: **review**, with a confidence (`firm`, `provisional`, `marginal`) and `needs_confirmation` | never |
| `inconclusive` | the run did not test what it claims, or cannot support a conclusion; reason codes say why | never; not a pass, not a fail; never reused as evidence |
| `skipped` / `reused` | not executed (documented exception, rejected job) / satisfied by a ledger entry | no |

The CLI exit codes are 0 ok, 1 an assertion failed, 3 flagged for review, 4 inconclusive, 2 usage or environment error. Only 1 is a product failure. Scripts and CI must treat 3 and 4 as reports, so that unrelated noise never blocks development. A heuristic or measurement cell cannot be written as `fail` (the library refuses).

Reason codes in use: invalid-run detectors of the REG suite (`INV-*`), `INSUFFICIENT-RUNS`, `UNSTABLE-BASELINE`, `UNSTABLE-CANDIDATE`, `NO-WARMUP`, `BASELINE-NO-WARMUP`, `HIGH-INVALID-SHARE`, `DRIVER-DIFF`, `IDENT-MISMATCH-<field>` (api, mode, client size, profile hash, GPU, level, scene mode), `EXPOSURE-NOT-FIXED`, `NO-NOISE-FLOOR`, `CAPTURE-BLANK`, `SIZE-MISMATCH`, `FRAME-COUNT-MISMATCH`, `TOO-FEW-UNIQUE-FRAMES`, `REPLAY-DIVERGENCE`, `NO-BASELINE-CELL`, `REJECTED-*`, `JOB-CRASHED`; flag codes `REGRESSION-BEYOND-THRESHOLD`, `IMAGE-BEYOND-THRESHOLD`.

## 3. Performance thresholds (ADR-0010 section 2)

Per cell (scene x config x mode), over the **valid, measured** runs only (warm-ups, invalid runs and runs violating the load guard are excluded):

- A cell is stable when CV of the run means is at most 3 %. At least 5 valid runs per side give a **firm** verdict; 3 or 4 give a **provisional** one; fewer is `INSUFFICIENT-RUNS`.
- Regression threshold of a side: `max(1 %, 3 x CV, 3 x 1.4826 x MAD / median)`; the comparison uses the larger of baseline and candidate. The verdict metric is the median of the run means (also p99 or the 1 % low with `--metric`, lower-is-better where applicable).
- Candidate worse than the threshold: `flagged`. Worse by at least twice the threshold with 5 or more runs on both sides: `firm`, goes to review directly. Between one and two times the threshold, or with fewer runs: `marginal` or `provisional`, `needs_confirmation`: the **cell** is measured once more in a new session (the whole cell, never mixing sessions, annex A G8) before anything is escalated. Better than the threshold is reported as an improvement, not as a pass with a different meaning.
- **Comparability.** Baseline and candidate must agree on API, mode, client size, profile hash, GPU, level and scene mode; otherwise `inconclusive` (`IDENT-MISMATCH-*`). A different **driver** is `DRIVER-DIFF` (the baseline is re-measured on the new driver, once, for the cells that matter); `--allow-driver-diff` yields a verdict labelled `CROSS-DRIVER`. A different toolchain is recorded as `TOOLCHAIN-DIFF` and does not block. Warm-up is mandatory on both sides (`NO-WARMUP`).
- **ADR-0010 target criteria** (geometric mean of at least 100 FPS, 1 % low floor of 60 FPS) are reported next to the verdict (`floor_checks`) and are never mixed into the regression decision.

**Measured behaviour of the rule** (simulation, Gaussian runs, 4000 trials per row, `reg2` synthetic data): false `flagged` rate 0 to 0.13 % for CV 0.5 to 3 % and 3 to 10 runs; at CV 1 % and 5 runs the detection rate is about 9 % for a real 2 % loss, 29 % for 3 %, 80 % for 5 %, 100 % for 10 %. Cells whose true CV is above 2 % turn mostly `inconclusive` (12 to 65 %), which is the intended outcome for a noisy cell. The rule is deliberately conservative: it trades sensitivity for a negligible false-flag rate, so a loss of 3 % or less is found only through repeated measurement or a lower-variance mode. The per-cell false-flag probability is assumed at 0.3 % in `thresholds.json`; across a family of k cells expect about 0.003 k false flags, so a lone `marginal` flag in a large matrix is more likely noise than regression, which is why it is re-measured once before escalation. These numbers are to be replaced by real run-to-run data from the Preview4.1 baseline (PERF1) as soon as it exists; see section 8.

## 4. Image and temporal checks (ADR-0010 section 4)

Local captures only; nothing is copied, uploaded or published, and results are numbers. All image metrics are **heuristics** (testing policy 7.2): they flag for review and never gate.

- **Image pair** (reference build vs candidate, deterministic checkpoint, fixed exposure): `global_luma_ev` and `region_luma_ev_max` (4x4 grid, linear light), `one_minus_ssim` and `ssim_region_min_loss` (7x7 uniform-window SSIM on gamma-space luma), `pct_pixels_changed`, PSNR as information. Rectangles (normalized) can be excluded, for example a first-person weapon area. A blank capture or a size mismatch makes that pair `inconclusive`, never a difference.
- **Temporal, static camera:** frame-to-frame global luma steps (p50/p95/p99/max in EV), `temporal_diff_p95`, `flicker_events_per_100f` using the LIGHT6 `analyze6` definition (single unique-frame excursion against the rolling median of its +-3 unique neighbours), duplicate-frame handling as in `analyze6`. Fewer than 12 unique frames is `TOO-FEW-UNIQUE-FRAMES`.
- **Ghosting / temporal lag:** with a deterministic path, frame i of the candidate is compared with reference frames i and i-1; `ghost_lag_fraction` is the share of frames that match the earlier reference frame better. This needs a reference sequence of the same script and version.
- **Thresholds come from the noise floor.** For a metric the threshold is `max(absolute minimum, 2 x floor)`, where the floor is measured from two runs of the **same build** (the largest observed value below 5 repeats, the 95th percentile from 5). A value inside the absolute minimum passes without a floor; between the minimum and 5 times the minimum it is `inconclusive` (`NO-NOISE-FLOOR`: noise cannot be told from change); beyond 5 times it is flagged as `provisional`. Fixed exposure is required (`EXPOSURE-NOT-FIXED` otherwise). The absolute minimums in `reg2/config/thresholds.json` have a first calibration from real same-build noise ([EXP], local LIGHT6 captures of a static camera in TSE 1_2: two runs, 22 frames each, live world, 320x180): within one run the 95th percentile of the pair metrics was 0.022 for 1-SSIM, 0.09 EV for the worst region, 0.055 for the worst regional SSIM loss, 3.7 % of pixels changed and 0.01 EV globally, so the starting minimums are set above them (0.04, 0.15 EV, 0.10, 6 %, 0.05 EV). Two findings shape the method: (a) captures of a **live** world differ by animation and RT noise, and the same index of two separate runs differed on up to 24 % of pixels because the wall-clock sampling is not aligned in game time, so cross-build image pairs are only meaningful at **deterministic, frozen checkpoints** (section 6); (b) the frames were 40 presents apart, so the temporal minimums (flicker, step, frame difference) are indicative only until a run with consecutive captures exists. These minimums are replaced per sequence by its own same-build repeat.
- Reuse: `analyze6` is the reference for the flicker definition; `reg2.imgcmp.flicker_events` ports it unchanged (tested against the same definition) so that the suite does not depend on a local script path.

## 5. Reference copies and manifests

The accepted Preview4.1 build is **immutable**. A reference manifest (`reference-manifest.schema.json`) lists its files, sizes and SHA-256 and is versioned: a changed file list or hash is a new manifest version in a new file, never an in-place edit. The **instance is local only** (it carries hashes of a build that contains user-supplied data); only the schema is published.

- `ref-snapshot` builds the manifest from the accepted checksum listing and `stat()` only (no file contents are read).
- `ref-copy` creates a runtime **copy**: it refuses a destination inside a protected root (the accepted build folder, configured locally through `SSTRE_REG2_PROTECTED`; with no configuration it refuses to run) or nested with the source, hashes the source while it streams (a source that no longer matches the manifest aborts the copy), and re-verifies the copy. `--only-prefix/--strip-prefix` copies one game.
- `ref-verify` has two modes: **quick** (presence and size, no file reads: safe while a quiet-mode measurement runs) and **full** (SHA-256). Paths the game or the harness writes in a runtime copy are listed as `mutable_globs` (logs, temp, persisted settings, saves, harness scripts) and are never reported as extra or corrupt; persisted settings are restored per run by the REG isolation (REG-ISO-001).
- Every run-result names the reference id and manifest version it was built from.

## 6. Deterministic sequences

`reg2/schemas/sequence.schema.json` describes a camera/checkpoint sequence for the deterministic input test hook of LIGHT6 (engine branch `m01/testhook`, dev/test builds only, local file, no network): ops `wait`, `turn`, `move`, `button`, `mark`, `pause` and the capture schedule (at a mark, count, interval, frozen or live). `python -m reg2 sequence <file> [--out-dir D]` validates and compiles it to the hook's JSON-lines script plus a schedule file for the sampler. Rules: the version is bumped on any change and results are only comparable within a version; no capture inside the warm-up; a static-camera sequence cannot move; start from a player marker (a level start without one sits in NETRICSA and game time does not run); two replays must agree on marks (`reg2 determinism`, position and view heading) or every image comparison from the pair is `REPLAY-DIVERGENCE` (inconclusive). Three examples are in `reg2/examples/`.

## 7. Worker interface (specification; nothing is deployed)

For future distributed CPU or headless workers (image comparison, temporal analysis, threshold evaluation, reference verification, stage planning). File based, local, no network:

```
<queue>/inbox/<job_id>.job.json  ->  claimed/ (atomic rename)  ->  outbox/<job_id>.result.json (run-result)
                                    artifacts/<job_id>/ (size-capped)        done/<job_id>.job.json
```

Job description: `worker-job.schema.json`; result: the run-result schema, with `producer.job_id` and `producer.worker_id`. Rules, enforced in `reg2/worker.py` and covered by tests:

- Only registered job types run (`image-compare`, `temporal-analyze`, `threshold-eval`, `ref-verify`, `stage-plan`) with scalar parameters; a job never carries a command line, and the module imports no networking or process-spawning code.
- Inputs are (root name, relative path) pairs resolved against roots in the worker's **own** local config; absolute paths, drive letters, UNC paths and `..` are rejected (`REJECTED-PATH`), as are unknown roots, GPU jobs and unknown types. An optional SHA-256 per input is verified.
- A rejected job is `skipped`, a crashed or incomplete one `inconclusive`; neither is a pass nor a product failure, and a crash never leaves a half-written result (atomic writes).
- Runs at below-normal priority. Jobs that need the game, the GPU or the GPU lock are **not** worker jobs; they stay on the reference machine.
- Moving a worker to another machine, exposing the queue over a share or a network, or giving it credentials is a configuration and authorization decision for the lead and the owner. This document and the code authorize none of it.

## 8. Mapping to POCs and tracks, calibration status, open items

| Existing item | Relation |
|---|---|
| POC-133 / REG | the runner and manifest are extended by one output step; the run-result adapter reads their `results.json`; the REG pass/fail/invalid semantics are kept (invalid = inconclusive) |
| POC-33 / PERF1 | harness v2 stays the measurement tool; REG2 adds comparison, thresholds and the result schema around its cell summaries (adapter, no rewrite). Harness-side emission is a PERF1 follow-up once the baseline is done |
| POC-34, POC-35 | the scene set and baseline cells are the inputs of `PERF-CELLS:*`; thresholds use their run variance |
| POC-45, POC-99, POC-90 (R1) | image and temporal metrics, noise floors and sequences are the shared comparison engine for the quality guard, temporal-stability checks and the comparison harness; R1 keeps its register and scenes |
| POC-138 / LIGHT6 | the input hook is the camera driver; REG2 only writes scripts and reads logs |
| POC-125 / SUP, ledger | all GPU work stays in supervisor jobs and the lock; results go to the ledger as before |
| POC-87 (UI1) | `IMG-SEQ:ui-resolutions` uses the same pair comparison with masks |
| POC-100, POC-101 | cold-cache runs are recorded in the provenance (`cold_cache_run_recorded`) |

**Calibration status (honest):** the performance rule is ADR-0010's and is exercised on synthetic data; the real run-to-run CV of Preview4.1 cells comes from PERF1's baseline. The image minimums have the first calibration above (live-world static captures); per-sequence floors need two runs of the same build at the deterministic checkpoints, which needs a hook-built Game DLL and a GPU ticket that is not taken while PERF1's quiet period runs. Until then image and temporal results are numbers with `NO-NOISE-FLOOR` or `provisional`, never a regression.

**Open items for the lead:** a POC id and backlog row for REG2; who emits run-results directly from harness v2 (PERF1 follow-up); whether the REG hook-based tests (sequences) join the manifest as new `REG-*` ids once the hook build exists; owner authorization before any worker leaves this machine.
