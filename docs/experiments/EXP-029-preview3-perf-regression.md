# EXP-029: Preview3 vs preview2 performance regression (POC-91, P3-12) - PARTIAL

Status: **PARTIAL, paused 2026-11-29 on owner request.** Not an acceptance result. P3-12 stays open.

## Method [EXP]
- Builds: preview2 (`sprint2/integration` 7eeed884) and preview3 candidate (`m01/integration` 68e9385d), copied to a local scratch dir (build dirs untouched). EXP-009 TFE test overrides quarantined in the preview2 copies.
- Harness: EXP-011 benchmark tooling (PresentMon 2.6.0 present-to-present frame times, nvidia-smi GPU utilisation, WDDM per-process VRAM, per-process CPU counters), extended locally with a level-checkpoint mode and the game watchdog. Demo playback (`+demo`), 3 s trim, 1 warm-up per build/mode/game, 3 measured runs per cell, each hold under `gpu-lock run -Quiet`.
- GPU: RTX 4070. Settings: enhanced-texture launcher profile, windowed 2560x1440, `srt_iUpscaleMode=0` (linear), `srt_fResolutionScale=1.0`: native resolution, no DLSS/FSR (DLSS is off in the build), no frame generation.
- A run is invalid on user input, focus loss, timeout or watchdog kill. Two p3 runs of TSE demo 1 were invalidated by real keyboard/mouse input on the desktop during the run.
- Deviation from P3-12 text: 3 runs per cell (work-package order), not 5.

## Completed cells (RT, 1440p, TSE enhanced)
| cell | valid | FPS | 1 % low | p50 ms | p95 ms | p99 ms | GPU % | CPU % (game, of machine) | proc VRAM MiB |
|---|---|---|---|---|---|---|---|---|---|
| preview2 TSE demo 1 (1_2) | 3/3 | 38.8 | 30.8 | 26.01 | 30.83 | 32.50 | 100 | 0.7 | 2109 |
| preview2 TSE demo 3 (Citadel) | 3/3 | 28.6 | 21.1 | 34.10 | 40.99 | 47.42 | 61 | 6.9 | 2110 |
| preview3 TSE demo 1 (1_2) | 1/3 | incomplete (no stable median from 1 run; engine FPS 39.9 vs 38.9-40.1) | | | | | 99 | | |
| preview3 TSE demo 3 (Citadel) | 3/3 | 28.1 | 19.8 | 34.57 | 42.62 | 50.39 | 69 | 6.6 | 2142 |

| pair | dFPS | d1 % low | dp50 | dp95 | dp99 |
|---|---|---|---|---|---|
| TSE demo 3 RT 1440p | -1.9 % | -5.9 % | +1.4 % | +4.0 % | +6.3 % |

TSE demo 3: 1 % low and p99 exceed 5 % (run CV 1.1-1.2 %), mean FPS does not. Cause not yet attributed; candidates are the M0.1 light budget (`srt_iLegacyLights`) and translucency/effect modes. No cvar A/B has been run, so this is **unconfirmed** [ASM]. Run-to-run order effects (preview2 cells ran first in the hold) are not excluded.

## Missing (not run)
- preview3 TSE demo 1 RT 1440p (2 more valid runs).
- TSE RT 1440p checkpoints (2); TFE RT 1440p demos (d1, d2) and checkpoints (2).
- All 1080p RT cells (TSE and TFE, demos and checkpoints).
- Vulkan raster 1440p (`gfx_vk_iPresentMode=2`): TSE d1, d3; TFE d1, d2.
- cvar-toggle confirmation runs for every regression > 5 %.

Metrics unavailable: none of the requested; CPU % is the game process share of the whole machine (counter logs only >= 1 % samples).

## Resume
Scripts and raw results are local under `G:\sstre-tmp\e3\p23\` (per-cell data stays local, GATE-05). See E3 status file for the command.
