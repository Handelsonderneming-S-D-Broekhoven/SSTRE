# EXP-029: Preview3 vs preview2 performance regression (POC-91, P3-12)

Status: **COMPLETE for the planned matrix.** Verdict for P3-12: **regression confirmed** (see Verdict).

## Method [EXP]
- Builds: preview2 (`sprint2/integration` 7eeed884) and preview3 candidate (`m01/integration` 68e9385d), copied to a local scratch dir (build dirs untouched). EXP-009 TFE test overrides quarantined in the preview2 copies.
- Harness: EXP-011 benchmark tooling (PresentMon 2.6.0 present-to-present frame times, nvidia-smi GPU utilisation, WDDM per-process VRAM, per-process CPU counters), extended locally with a level-checkpoint mode and the game watchdog. Demo playback (`+demo`) or level checkpoint (8 s trim, 30 s measure), 1 warm-up per build/mode/game, 3 measured runs per cell, each hold under `gpu-lock run -Quiet`.
- GPU: RTX 4070. Enhanced-texture profile, 2560x1440 (also 1920x1080), `srt_iUpscaleMode=0`, `srt_fResolutionScale=1.0`: native resolution, no DLSS/FSR, no frame generation. Vulkan raster cells at 1440p (`gfx_vk_iPresentMode=2`, uncapped).
- A run is invalid on user input, focus loss, timeout or watchdog kill. The first p3 TSE demo 1 runs were spoiled by desktop input; that cell was deleted and rerun whole (3/3 valid) so runs are not mixed.
- Result: 128 valid runs in holds H2-H9b plus 3 top-up and 3 A/B runs, 0 invalid.
- Deviation from P3-12 text: 3 runs per cell (work-package order), not 5. Scene names: d1/d2/d3 = demos, cp-out/cp-room = level checkpoints.

## Results (all cells; FPS, ms frame-time percentiles)
| cell | n | FPS | 1% low | p50 | p95 | p99 | GPU% | CPU% | VRAM MiB | CV |
|---|---|---|---|---|---|---|---|---|---|---|
| p2-tfe-cp-out-rt1080 | 3/3 | 93.9 | 82.6 | 10.63 | 11.25 | 12.10 | 97 | 1.5 | 1356 | 1.4% |
| p2-tfe-cp-out-rt1440 | 3/3 | 55.6 | 50.6 | 17.95 | 18.55 | 19.77 | 98 | 1.4 | 2041 | 4.1% |
| p2-tfe-cp-room-rt1080 | 3/3 | 59.9 | 53.8 | 16.66 | 17.27 | 18.58 | 97 | 1.4 | 1357 | 1.8% |
| p2-tfe-cp-room-rt1440 | 3/3 | 35.3 | 32.7 | 28.24 | 29.19 | 30.60 | 98 | 2.6 | 2042 | 1.2% |
| p2-tfe-d1-rt1080 | 3/3 | 106.1 | 76.9 | 9.15 | 12.15 | 13.00 | 95 | 2.2 | 1357 | 2.3% |
| p2-tfe-d1-rt1440 | 3/3 | 61.4 | 43.3 | 15.85 | 21.53 | 23.12 | 97 | 4.1 | 2043 | 1.1% |
| p2-tfe-d1-vk1440 | 3/3 | 1232.2 | 548.4 | 0.70 | 1.32 | 1.82 | 32 | 6.2 | 687 | 5.6% |
| p2-tfe-d2-rt1080 | 3/3 | 117.5 | 82.4 | 8.24 | 10.89 | 12.13 | 99 | 0.7 | 1357 | 0.8% |
| p2-tfe-d2-rt1440 | 3/3 | 68.2 | 46.0 | 14.02 | 19.65 | 21.72 | 98 | 1.9 | 2042 | 1.4% |
| p2-tfe-d2-vk1440 | 3/3 | 1186.0 | 467.9 | 0.72 | 1.51 | 2.14 | 34 | 6.4 | 687 | 1.0% |
| p2-tse-cp-out-rt1080 | 3/3 | 23.7 | 18.8 | 41.33 | 46.59 | 53.11 | 35 | 7.7 | 1426 | 0.8% |
| p2-tse-cp-out-rt1440 | 3/3 | 23.5 | 19.2 | 41.90 | 47.16 | 52.12 | 54 | 7.8 | 2111 | 0.4% |
| p2-tse-cp-room-rt1080 | 3/3 | 82.1 | 62.9 | 12.05 | 13.13 | 15.91 | 96 | 1.2 | 1357 | 0.4% |
| p2-tse-cp-room-rt1440 | 3/3 | 48.0 | 41.1 | 20.80 | 21.85 | 24.34 | 97 | 1.9 | 2042 | 1.0% |
| p2-tse-d1-rt1080 | 3/3 | 69.0 | 54.2 | 14.51 | 17.48 | 18.43 | 99 | 1.5 | 1424 | 2.9% |
| p2-tse-d1-rt1440 | 3/3 | 38.8 | 30.8 | 26.01 | 30.83 | 32.50 | 100 | 0.7 | 2109 | 3.6% |
| p2-tse-d1-vk1440 | 3/3 | 362.8 | 204.6 | 2.75 | 4.00 | 4.89 | 36 | 0.0 | 689 | 1.1% |
| p2-tse-d3-rt1080 | 3/3 | 30.4 | 23.5 | 32.32 | 36.12 | 42.58 | 39 | 7.4 | 1424 | 1.8% |
| p2-tse-d3-rt1440 | 3/3 | 28.6 | 21.1 | 34.10 | 40.99 | 47.42 | 61 | 6.9 | 2110 | 1.1% |
| p2-tse-d3-vk1440 | 3/3 | 471.1 | 181.2 | 2.21 | 4.12 | 5.52 | 33 | 0.0 | 688 | 1.5% |
| p3-tfe-cp-out-rt1080 | 3/3 | 82.3 | 71.7 | 12.12 | 12.75 | 13.95 | 97 | 1.5 | 1375 | 2.8% |
| p3-tfe-cp-out-rt1440 | 3/3 | 46.0 | 42.5 | 21.72 | 22.33 | 23.53 | 98 | 1.1 | 2074 | 2.4% |
| p3-tfe-cp-room-rt1080 | 3/3 | 55.6 | 49.3 | 17.93 | 19.22 | 20.28 | 98 | 1.2 | 1375 | 0.5% |
| p3-tfe-cp-room-rt1440 | 3/3 | 33.0 | 30.6 | 30.36 | 30.85 | 32.63 | 98 | 1.7 | 2074 | 1.4% |
| p3-tfe-d1-rt1080 | 3/3 | 97.7 | 76.2 | 10.02 | 12.55 | 13.13 | 95 | 2.5 | 1376 | 1.2% |
| p3-tfe-d1-rt1440 | 3/3 | 56.6 | 43.8 | 17.22 | 21.71 | 22.81 | 97 | 2.5 | 2075 | 0.6% |
| p3-tfe-d1-vk1440 | 3/3 | 1247.1 | 552.4 | 0.71 | 1.27 | 1.81 | 33 | 6.5 | 687 | 5.0% |
| p3-tfe-d2-rt1080 | 3/3 | 116.5 | 80.9 | 8.34 | 10.91 | 12.36 | 98 | 1.6 | 1376 | 1.8% |
| p3-tfe-d2-rt1440 | 3/3 | 68.2 | 46.1 | 14.09 | 19.45 | 21.70 | 98 | 1.3 | 2074 | 1.2% |
| p3-tfe-d2-vk1440 | 3/3 | 1156.9 | 467.3 | 0.73 | 1.53 | 2.14 | 33 | 6.6 | 687 | 5.0% |
| p3-tse-cp-out-rt1080 | 3/3 | 23.8 | 19.3 | 41.28 | 46.03 | 51.91 | 38 | 7.7 | 1445 | 0.5% |
| p3-tse-cp-out-rt1440 | 3/3 | 23.6 | 18.7 | 41.57 | 47.29 | 53.35 | 56 | 7.6 | 2143 | 0.7% |
| p3-tse-cp-room-rt1080 | 3/3 | 60.5 | 51.9 | 16.50 | 17.51 | 19.26 | 97 | 1.3 | 1376 | 0.3% |
| p3-tse-cp-room-rt1440 | 3/3 | 35.5 | 32.6 | 28.20 | 29.32 | 30.63 | 98 | 1.9 | 2074 | 0.8% |
| p3-tse-d1-rt1080 | 3/3 | 71.0 | 55.3 | 13.95 | 17.54 | 18.10 | 99 | 0.6 | 1443 | 0.8% |
| p3-tse-d1-rt1440 | 3/3 | 39.9 | 31.6 | 25.14 | 30.64 | 31.66 | 100 | 0.6 | 2147 | 1.5% |
| p3-tse-d1-vk1440 | 3/3 | 362.5 | 208.2 | 2.77 | 3.96 | 4.80 | 36 | 0.0 | 689 | 1.3% |
| p3-tse-d3-rt1080 | 3/3 | 29.7 | 24.4 | 33.13 | 36.80 | 40.95 | 43 | 7.5 | 1443 | 0.7% |
| p3-tse-d3-rt1440 | 3/3 | 28.1 | 19.8 | 34.57 | 42.62 | 50.39 | 69 | 6.6 | 2142 | 1.2% |
| p3-tse-d3-rt1440-ab | 3/3 | 29.8 | 23.9 | 32.90 | 37.26 | 41.91 | 66 | 7.7 | 2142 | 0.3% |
| p3-tse-d3-vk1440 | 3/3 | 478.7 | 187.7 | 2.33 | 4.00 | 5.33 | 36 | 0.0 | 688 | 0.7% |

## p3 vs p2 deltas (flag: any of mean/1 % low/p99 beyond 5 %)
| cell pair | dFPS | d1%low | dp50 | dp95 | dp99 | flag |
|---|---|---|---|---|---|---|
| tfe-cp-out-rt1080 | -12.4% | -13.2% | +14.0% | +13.3% | +15.2% | REGRESSION |
| tfe-cp-out-rt1440 | -17.3% | -16.0% | +21.0% | +20.4% | +19.0% | REGRESSION |
| tfe-cp-room-rt1080 | -7.2% | -8.4% | +7.6% | +11.3% | +9.2% | REGRESSION |
| tfe-cp-room-rt1440 | -6.6% | -6.2% | +7.5% | +5.7% | +6.7% | REGRESSION |
| tfe-d1-rt1080 | -8.0% | -1.0% | +9.4% | +3.3% | +1.0% | REGRESSION |
| tfe-d1-rt1440 | -7.8% | +1.3% | +8.7% | +0.8% | -1.3% | REGRESSION |
| tfe-d1-vk1440 | +1.2% | +0.7% | +2.2% | -4.1% | -0.7% |  |
| tfe-d2-rt1080 | -0.8% | -1.8% | +1.3% | +0.2% | +1.9% |  |
| tfe-d2-rt1440 | +0.1% | +0.1% | +0.4% | -1.0% | -0.1% |  |
| tfe-d2-vk1440 | -2.5% | -0.1% | +0.8% | +0.8% | +0.1% |  |
| tse-cp-out-rt1080 | +0.3% | +2.3% | -0.1% | -1.2% | -2.2% |  |
| tse-cp-out-rt1440 | +0.3% | -2.3% | -0.8% | +0.3% | +2.4% |  |
| tse-cp-room-rt1080 | -26.2% | -17.4% | +36.9% | +33.4% | +21.1% | REGRESSION |
| tse-cp-room-rt1440 | -26.1% | -20.5% | +35.6% | +34.2% | +25.9% | REGRESSION |
| tse-d1-rt1080 | +2.8% | +1.9% | -3.9% | +0.4% | -1.8% |  |
| tse-d1-rt1440 | +2.7% | +2.7% | -3.4% | -0.6% | -2.6% |  |
| tse-d1-vk1440 | -0.1% | +1.8% | +0.8% | -1.0% | -1.8% |  |
| tse-d3-rt1080 | -2.4% | +4.0% | +2.5% | +1.9% | -3.8% |  |
| tse-d3-rt1440 | -1.9% | -5.9% | +1.4% | +4.0% | +6.3% | REGRESSION |
| tse-d3-vk1440 | +1.6% | +3.6% | +5.6% | -2.9% | -3.5% |  |

## cvar A/B (p3, TSE d3, RT 1440p)
`srt_iLegacyLights=0` on p3 (cell `p3-tse-d3-rt1440-ab`, 3/3 valid): FPS 29.8 (p3 default 28.1, p2 28.6), 1 % low 23.9 (19.8 / 21.1), p99 41.91 ms (50.39 / 47.42). The p3 1 % low / p99 deficit on TSE d3 therefore comes from the legacy-light path (M0.1 light budget): disabling it removes the deficit and beats preview2 (it changes lighting, so this is a diagnosis, not a fix). [EXP] Only this cell was A/B tested.

## Verdict (P3-12)
- **Regression confirmed**, concentrated in checkpoint scenes: TSE cp-room -26 % FPS (1080p and 1440p, p99 +21-26 %); TFE cp-out -12 to -17 %, cp-room -7 %; TFE d1 RT -8 % mean (1 % low flat). TSE cp-out (CPU-bound, GPU 35-56 %) unchanged.
- Demos: TSE d1 +2.7 %, TFE d2 flat (no regression); TSE d3 RT 1440p 1 % low -5.9 %, p99 +6.3 % (attributed to legacy lights, see A/B). Vulkan raster: no regression (all within +-3.6 %).
- p3 uses +20 to +33 MiB more process VRAM per cell.
- Not A/B tested (lead decision): cp-room (TSE, TFE), TFE cp-out and TFE d1 causes. Suggest the `srt_iLegacyLights=0` A/B there first.
- Caveats [ASM]: 3 runs per cell; p2 cells ran before p3 within each hold (order effect not excluded, CV 0.3-5.6 %); checkpoint scenes may differ in content between builds if level data changed.

Per-cell raw data stays local under `G:\sstre-tmp\e3\p23esults\main` (GATE-05).

## Run-count policy (owner option A) and follow-up plan
- The 3-run cells (P3-12 asks for >= 5) are an accepted exception **only** for non-regressing, low-variance cells: all of mean FPS, 1 % low and p99 within +-5 % of preview2 and run CV <= 3 % in both builds. Eligible (3 runs kept): TFE d2 RT 1080p/1440p, TSE cp-out RT 1080p/1440p, TSE d1 RT 1080p, TSE d1 Vulkan 1440p, TSE d3 RT 1080p, TSE d3 Vulkan 1440p.
- **Not eligible, need >= 5 runs** (regression or borderline/high variance): TSE d3 RT 1440p; TSE cp-room RT 1080p/1440p; TFE d1 RT 1080p/1440p; TFE cp-out RT 1080p/1440p; TFE cp-room RT 1080p/1440p; TSE d1 RT 1440p (CV 3.6 %); TFE d1/d2 Vulkan 1440p (CV 5.0-5.6 %).
- Regression cells additionally get a 5-run `srt_iLegacyLights=0` A/B (one more A/B with another M0.1 cvar if L0 does not explain a cell).
- Comparability check [EXP]: level, demo, archive and launcher files are identical between the two builds; the only configuration difference is the new M0.1 persistent cvars (exposure, translucency, viewmodel, legacy lights, UI) with their defaults; checkpoint cells are comparable.
- Method note: an A/B value of `srt_iLegacyLights=0` leaked into the persisted p3 TSE cvar file after the first A/B run; it was reset to the default (3) and the runner now resets the A/B cvars on every p3 cell. The first A/B result (above) is unaffected because it was the last run.
- Status: **ON HOLD** (owner runtime hold 2026-11-29 17:26); the 5-run reruns and A/B wait for "HOLD RELEASED".
