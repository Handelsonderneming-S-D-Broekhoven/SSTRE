# RD-014 annex A: benchmark harness v2 (POC-33) design and test specification

| Field | Value |
|---|---|
| Parent | [RD-014](RD-014-rt-performance.md) §5 (measurement design) |
| Work package | backlog POC-33 (extended by owner issue #34), feeding POC-34, 35, 45, 46, 101 |
| Author | track M1PREP, 2026-11-29 |
| Status | **Draft specification.** Desk work only: the existing tools were read, nothing was run. M1 has not started. |
| Policy | [ADR-0010](../adr/0010-performance-target-and-measurement-policy.md) (proposed; parameters P1–P5 owner-approved, [owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/65#issuecomment-7258230448)), [testing policy](../policies/testing-policy.md), RD-008 §8.4 |

## 1. Goal and rule

Harness v2 produces the M1 numbers: the four-way comparison A/B/C/D at 2560×1440 in modes N, S-Q, T-FSR-Q (FSR 3.1 temporal upscaler, upscaler only; once it exists), T-DLSS (local only) and FG (reported, never counted). It records every metric the owner directive lists. As the backlog requires, it **extends the POC-28 harness** (SSTRE-Engine `tools/benchmark/`) and is not a second harness. The in-game benchmark mode (POC-101) later calls the same measurement core.

## 2. What exists (read, not run)

| Component | Where (local) | Provides today | Evidence |
|---|---|---|---|
| POC-28 harness `Invoke-SstreBenchmark.ps1` (E3 variant "p23" for POC-91) | E3 track tools; the canonical copy is SSTRE-Engine `feature/poc-28-benchmarks` `tools/benchmark/` | demo mode (`+demo`), **checkpoint mode** (`-Level`/`-Marker`, god mode, fixed measurement window `-MeasureSec` after `-TrimStartSec`), `-PreScript` (launcher include), `-ExtraScript` (cvars), width/height, warm-up + N runs, PresentMon 2.6.0 capture, `nvidia-smi` (VRAM, utilization) at 250 ms, per-process WDDM dedicated/shared memory, foreground and input tracking, foreign-process GPU/CPU contention watch, **game watchdog** per run, `gpu-lock.ps1 run -Quiet` integration, `run.json` with machine metadata and the demo hash (local only) | [SRC] script parameters and run loop |
| `analyze_benchmark.py` | same | per run: p50/p95/p99/p99.9, max frame time, mean FPS, 1 % low, median GPU busy, VRAM idle/peak/mean (GPU and process), mean GPU utilization; per config: medians, CV, regression threshold `max(1 %, 3 × CV, 3 × 1.4826 · MAD / median)` | [SRC] |
| `Invoke-SstreBenchMatrix.ps1`, E3 `run-p23.ps1` / `holds.ps1` | same / E3 track | a list of configs or "cells" (build, game, scene, mode, extra) run under **one** lock hold; warm-up only for the first cell per build/game/mode | [SRC] |
| R1 comparison harness `r1-compare.ps1` (POC-90) | R1 track | deterministic checkpoints in up to 8 configurations, **frozen world** at a game time (`gam_fRealTimeFactor=0` through `cmd_cmdOnTick`), demo freeze, fixed-exposure diagnostics, debug view modes, window captures with per-capture image statistics, `wait-quiet`, mouse parking, watchdog, **ledger entries and reuse** (`-Reuse` by config key and revision) | [SRC] script header and parameters |
| Shared ledger and lock | local `ledger-add.ps1`, `gpu-lock.ps1`, `watchdog-start/stop.ps1` | run records, quiet flag, watchdog | testing policy §4 |

## 3. Gaps (to close in v2)

| ID | Gap | Observed | Required behaviour |
|---|---|---|---|
| G1 | **Exact 1440p** | [EXP] E3's 1440p runs report a 2560×1415 client area: a decorated window does not fit the 1440-pixel display | borderless or exclusive fullscreen at 2560×1440; read back the client size and the RT render size; a run whose client area ≠ 2560×1440 is invalid |
| G2 | **Render-mode tag** | the mode is implicit in `-ExtraScript` (`srt_iUpscaleMode`, `srt_fResolutionScale`) | an explicit `-Mode` parameter (N, S-Q, T-FSR-Q, T-DLSS, FG) that sets the upscaler cvars (technique, resolution mode, scale) and writes the mode, upscaler (for T-FSR-Q: FSR 3.1 temporal, owner decision P4) and render resolution into `run.json`; T-DLSS results are marked local-only |
| G3 | **FG guard** | no check | before each run, record the driver frame-generation / Smooth Motion setting and the registered implicit Vulkan layers (`VK_LAYER_NV_present` or equivalent); record PresentMon's frame-type information (the 2.6.0 default CSV captured by E3 has no frame-type column, so the capture flag that adds it must be verified and pinned [ASM]); any non-application frame or active FG layer invalidates N/S/T runs |
| G4 | **One 1 % low definition** | the analyzer uses `1000 / p99`; RD-014 §5 defines `1000 / mean of the slowest 1 % frame times` | report both, label which one the target table uses (proposed: RD-014's definition as "1 % low", the p99 FPS as "p99 FPS") and never mix the two between baselines. The per-scene floor check (G16) uses the labelled "1 % low" |
| G5 | **Busiest-thread CPU** | only machine and per-process CPU are sampled | sample per-thread CPU of the game process (thread performance counters or ETW CPU sampling) at ≥ 1 Hz; report the busiest thread's mean and p95 utilization; this is what tells us whether the main thread is the limit (ADR-0010 rank 1) |
| G6 | **CPU- vs GPU-bound per frame** | PresentMon CSV already has `MsCPUBusy`, `MsCPUWait`, `MsGPUBusy`, `MsGPUWait`, `MsGPUTime`; the analyzer uses only GPU busy | per run, the share of frames with GPU busy ≥ 95 % of the frame interval (GPU-bound) vs the rest; median CPU busy and GPU busy; a per-run verdict |
| G7 | **Ledger** | E3's tools write no ledger entries; R1's do | one ledger entry per cell (track, stage, question, revision, config key incl. mode and profile hash, result, evidence, GPU minutes), and a reuse check before the lock is taken (same rules as R1 `-Reuse`) |
| G8 | **Run count and validity** | POC-91 cells use 3 runs | ≥ 5 valid runs per cell for POC-35/46 baselines; top-up runs replace the **whole** cell (no mixing of sessions); CV ≤ 3 % or the cell is flagged unstable |
| G9 | **Live vs frozen checkpoints** | E3's checkpoint mode measures a live world (enemies move), R1 freezes but does not measure frame times | checkpoint mode gets `-Freeze <s>` (R1 mechanism): live for gameplay cost, frozen for per-pass attribution (POC-36) and quality-guard captures (POC-45) |
| G10 | **Desktop-input invalidation** | [EXP] two Preview3 TSE demo runs on 2026-11-29 were invalidated by desktop input | keep the invalidation; add the mouse parking from R1; the quiet-mode notice states "no desktop interaction" for the duration of the hold |
| G11 | **Config identity for A/B/C/D** | labels are free text | `run.json` records the engine revision, the RTGL1 revision, the asset-overlay manifest hash (local; public reports say "upscaled pack vN"), the profile name and hash ("High-v1"), and the config letter |
| G12 | **"High" profile** | ad-hoc cvars per cell | a versioned profile file applied after the launcher include and hashed into `run.json`; for config A (Serious-Engine-RT, TFE only), a mapping table from the profile to the fork's cvars, with any setting that cannot be matched listed in the report |
| G13 | **Cold vs warm cache** | warm-up run discarded | a recorded cold run per build × game (shader/pipeline cache cleared) with hitch count (frames > 2 × median), for POC-100/101 |
| G14 | **Publishable script** | the E3 variant calls the watchdog by an absolute local path | watchdog and ledger helpers become parameters with defaults, so the copy in SSTRE-Engine `tools/benchmark/` contains no machine paths |
| G15 | **Engine counters** (later, with POC-36) | none | optional log lines from the RT layer every N frames: accepted models, reached sectors, dynamic vertices, light counts, AS builds/refits, upload bytes; the analyzer parses them when present |
| G16 | **Target aggregate and floor** (owner decision P1, [owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/65#issuecomment-7258230448)) | no aggregate | per mode, compute the **geometric mean of the per-scene median mean FPS** over the agreed scene set and compare with 100 FPS; per scene, a **1 % low floor check** against 60 FPS (pass/miss, using the G4 "1 % low"); list every scene result and every miss individually. Scenes with a documented P2 exception are flagged as such and are never dropped from the table or silently waived |
| G17 | **FSR 3.1 mode** (owner decision P4) | the fork has FSR 1.0 and DLSS only | the T-FSR-Q mode selects the FSR 3.1 temporal upscaler at the Quality preset (RTGL1 integration is an M1 work item); `run.json` records the upscaler name and version. Frame generation is never enabled in any N, S or T mode, and the FG guard (G3) applies |
| G18 | **Pack pinning** (owner decision P5) | the pack is identified by manifest hash (G11) | the pack version and manifest are pinned for M1 and the coverage per campaign is recorded; the pack is never changed mid-comparison, and a pack change invalidates the baselines, which are rebuilt |

## 4. Run model

```
cell  = build × game × scene × config(A|B|C|D) × mode(N|S-Q|T-FSR-Q|T-DLSS|FG) × profile(High-v1)
scene = demo:<shipped or local demo id> | cp:<level name>:<marker>[:freeze=<s>]
hold  = one gpu-lock run -Quiet acquisition for a list of cells (≤ 30 min, as E3 does today)
```

Per cell: reuse check (ledger) → apply profile and mode → 1 warm-up (first cell per build/game/mode) → ≥ 5 measured runs with a cool-down → validity checks → ledger entry. The scene list, the level names and the demo durations go into the EXP report. Demo hashes and paths stay local (GATE-05).

## 5. Outputs

- Per run (local): `run.json` (all identity fields from G11/G12, mode, client and render size, FG-guard record, validity reasons), PresentMon CSV, `nvidia-smi` CSV, per-process memory CSV, per-thread CPU CSV, engine log.
- Per scene set and mode: geometric mean FPS, per-scene 1 % low floor result and the list of misses (G16).
- Per cell: `summary.json`/`.csv` with mean FPS, 1 % low (both definitions, G4), p50/p95/p99/p99.9, GPU utilization mean, GPU-bound share, busiest-thread CPU, process and machine CPU, VRAM peak/mean (GPU and process), CV, regression threshold, valid/total runs.
- Public (EXP reports): tables by game and mode, with level names, config letters and pack version only.

## 6. Test specification (acceptance of harness v2)

Each test names the cheapest run that answers it (testing policy §2). All tests run under the lock in quiet mode and are recorded in the ledger.

| Test | Question | Method | Pass |
|---|---|---|---|
| T1 resolution | Is the client area exactly 2560×1440? | one checkpoint run, borderless | `run.json` client = render (N) = 2560×1440; a forced windowed run is marked invalid |
| T2 mode tag | Are N, S-Q and T-DLSS set and recorded correctly? | one short checkpoint run per mode | render size N = 2560×1440, S-Q = 1715×965 ± 1 px (0.67 per axis), T-DLSS per DLSS Quality; the mode is in `run.json` |
| T3 FG guard | Is frame-generated output rejected? | a run with the driver's frame-generation feature forced on, or a synthetic CSV with non-application frames (analyzer-only test) | the run is invalid with the reason "frame generation detected"; an unmodified run stays valid |
| T4 metrics | Are all metrics present and consistent? | analyzer unit test on a synthetic CSV with known frame times (CI, no game) | p50/p95/p99, both 1 % lows and mean FPS match hand-computed values to 0.01 ms / 0.01 FPS |
| T5 repeatability | Is the harness stable enough? | 5 runs of one RT cell (TFE demo, config B, N) | CV of mean FPS ≤ 3 % (POC-33 acceptance) |
| T6 contention | Are disturbed runs rejected? | analyzer test with synthetic contention and input records; one real run with a deliberate foreground switch | invalid with the right reason |
| T7 watchdog | Does a hung game get killed, and the run marked invalid? | synthetic hang (an engine build waiting on purpose, or a stand-in process) | process killed within the watchdog limit; lock released; ledger entry `fail` with the reason |
| T8 ledger/reuse | Is a matching cell reused instead of re-run? | run a cell twice with the same revision, config and profile hash | second invocation records `reused` with the first run id and does not start the game |
| T9 per-thread CPU | Is the busiest thread identified? | one TSE large-scene checkpoint | busiest-thread mean reported; the game's main thread is identifiable |
| T10 frozen checkpoint | Does freezing give a stable scene for attribution? | 3 runs of one frozen checkpoint | CV ≤ 2 % [ASM target]; captures at the freeze point fall within the quality-guard noise floor (POC-45) |
| T12 aggregate and floor | Are the geomean and the 1 % low floor computed and reported per scene? | analyzer unit test on synthetic per-scene summaries with known values, including one scene below 60 FPS 1 % low | geomean matches the hand-computed value to 0.01 FPS; the failing scene is listed as a miss; the verdict is not "met" |
| T11 four-way identity | Can A, B, C and D be told apart from the record alone? | inspect `run.json` of one run per config | config letter, engine and RTGL1 revisions, pack version and profile hash present; config A records the profile mapping table |

## 7. Out of scope

Optimization work (POC-37..42), the quality-guard metric itself (POC-45, which reuses the frozen checkpoints and R1's capture path), the in-game benchmark UI (POC-101), and Linux runs (later, with the same output format).
