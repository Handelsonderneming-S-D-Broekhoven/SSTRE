# EXP-029: Preview3 vs preview2 performance regression (POC-91, P3-12)

Status: **COMPLETE.** P3-12 verdict: **regression confirmed in light-heavy scenes; cause attributed to the legacy-light path (`srt_iLegacyLights`, M0.1)**; no regression in the other cells.

## Method [EXP]
- Builds: preview2 (`sprint2/integration` 7eeed884) and preview3 candidate (`m01/integration` 68e9385d), copied to a local scratch dir (build dirs untouched). EXP-009 TFE test overrides quarantined in the preview2 copies.
- Harness: EXP-011 benchmark tooling (PresentMon 2.6.0 frame times, nvidia-smi GPU utilisation, WDDM per-process VRAM, per-process CPU counters), extended locally with a level-checkpoint mode and the game watchdog. Demo playback (`+demo`) or level checkpoint (8 s trim, 30 s measure); 1 warm-up per build/mode/game per hold; each hold under `gpu-lock run -Quiet`, one lock ticket per hold.
- GPU: RTX 4070, enhanced-texture profile, 2560x1440 or 1920x1080, `srt_iUpscaleMode=0`, `srt_fResolutionScale=1.0` (native, no DLSS/FSR/frame generation). Vulkan raster cells: 1440p, `gfx_vk_iPresentMode=2` (uncapped).
- A run is invalid on user input, focus loss, timeout or watchdog kill; invalid cells are deleted and rerun whole. All 5-run reruns were valid (0 invalid).
- Comparability [EXP]: level, demo, archive and launcher files are identical between builds; the only configuration difference is the new M0.1 persistent cvars at their defaults. Checkpoint cells are comparable.
- Method note: the first A/B value (`srt_iLegacyLights=0`) leaked into the persisted p3 TSE cvar file; it was reset to the default (3) and the runner now sets the A/B cvars explicitly on every p3 cell. The earlier 3-run TSE d3 hint (1 % low -5.9 %, p99 +6.3 %) was not reproduced with 5 runs (see below).

## Run counts (deviation from P3-12 ">= 5 runs")
- **5 runs (valid):** TSE d3 RT 1440p; TSE d1 RT 1440p; TSE cp-room RT 1080p/1440p; TFE d1 RT 1080p/1440p; TFE cp-out RT 1080p/1440p; TFE cp-room RT 1080p/1440p; TFE d1 and d2 Vulkan 1440p; each p3 regression cell also has a 5-run `srt_iLegacyLights=0` A/B.
- **3 runs (owner-approved exception, option A: non-regressing, all deltas within 5 %, run CV <= 3 %):** TFE d2 RT 1080p/1440p; TSE cp-out RT 1080p/1440p; TSE d1 RT 1080p; TSE d1 Vulkan 1440p; TSE d3 RT 1080p; TSE d3 Vulkan 1440p. The cell table column n shows 3/3 or 5/5.
- Hold lengths: several holds exceeded the 25-30 min target (up to ~58 min for TFE cp-out) because 3 cells x 5 runs x checkpoint/level load; noted for the lead.

## Results (all cells; ms frame-time percentiles)
| cell | n | FPS | 1% low | p50 | p95 | p99 | GPU% | CPU% | VRAM MiB | CV |
|---|---|---|---|---|---|---|---|---|---|---|
| p2-tfe-cp-out-rt1080 | 5/5 | 93.6 | 79.6 | 10.66 | 11.34 | 12.57 | 97 | 1.3 | 1356 | 4.3% |
| p2-tfe-cp-out-rt1440 | 5/5 | 53.3 | 48.6 | 18.76 | 19.53 | 20.56 | 98 | 1.2 | 2041 | 4.2% |
| p2-tfe-cp-room-rt1080 | 5/5 | 59.3 | 53.8 | 16.85 | 17.46 | 18.59 | 97 | 1.2 | 1357 | 1.3% |
| p2-tfe-cp-room-rt1440 | 5/5 | 34.9 | 31.6 | 28.65 | 29.49 | 31.60 | 98 | 2.1 | 2042 | 0.4% |
| p2-tfe-d1-rt1080 | 5/5 | 104.3 | 75.1 | 9.24 | 12.46 | 13.32 | 96 | 2.1 | 1357 | 1.2% |
| p2-tfe-d1-rt1440 | 5/5 | 62.6 | 44.0 | 15.63 | 21.10 | 22.74 | 95 | 4.0 | 2043 | 1.7% |
| p2-tfe-d1-vk1440 | 5/5 | 1231.4 | 598.2 | 0.72 | 1.26 | 1.67 | 33 | 6.6 | 687 | 4.0% |
| p2-tfe-d2-rt1080 | 3/3 | 117.5 | 82.4 | 8.24 | 10.89 | 12.13 | 99 | 0.7 | 1357 | 0.8% |
| p2-tfe-d2-rt1440 | 3/3 | 68.2 | 46.0 | 14.02 | 19.65 | 21.72 | 98 | 1.9 | 2042 | 1.4% |
| p2-tfe-d2-vk1440 | 5/5 | 1166.3 | 475.4 | 0.72 | 1.51 | 2.10 | 34 | 6.6 | 687 | 1.7% |
| p2-tse-cp-out-rt1080 | 3/3 | 23.7 | 18.8 | 41.33 | 46.59 | 53.11 | 35 | 7.7 | 1426 | 0.8% |
| p2-tse-cp-out-rt1440 | 3/3 | 23.5 | 19.2 | 41.90 | 47.16 | 52.12 | 54 | 7.8 | 2111 | 0.4% |
| p2-tse-cp-room-rt1080 | 5/5 | 81.1 | 64.8 | 12.15 | 13.52 | 15.43 | 97 | 1.6 | 1357 | 0.5% |
| p2-tse-cp-room-rt1440 | 5/5 | 47.8 | 40.1 | 20.84 | 22.20 | 24.97 | 98 | 1.4 | 2042 | 1.0% |
| p2-tse-d1-rt1080 | 3/3 | 69.0 | 54.2 | 14.51 | 17.48 | 18.43 | 99 | 1.5 | 1424 | 2.9% |
| p2-tse-d1-rt1440 | 5/5 | 38.8 | 30.4 | 26.05 | 31.01 | 32.94 | 100 | 0.6 | 2109 | 1.0% |
| p2-tse-d1-vk1440 | 3/3 | 362.8 | 204.6 | 2.75 | 4.00 | 4.89 | 36 | 0.0 | 689 | 1.1% |
| p2-tse-d3-rt1080 | 3/3 | 30.4 | 23.5 | 32.32 | 36.12 | 42.58 | 39 | 7.4 | 1424 | 1.8% |
| p2-tse-d3-rt1440 | 5/5 | 29.4 | 23.2 | 33.37 | 37.94 | 43.05 | 64 | 7.4 | 2110 | 3.2% |
| p2-tse-d3-vk1440 | 3/3 | 471.1 | 181.2 | 2.21 | 4.12 | 5.52 | 33 | 0.0 | 688 | 1.5% |
| p3-tfe-cp-out-rt1080 | 5/5 | 82.3 | 74.2 | 12.15 | 12.66 | 13.48 | 97 | 0.7 | 1375 | 1.7% |
| p3-tfe-cp-out-rt1080-abL0 | 5/5 | 94.0 | 84.9 | 10.64 | 11.15 | 11.77 | 97 | 1.0 | 1375 | 3.5% |
| p3-tfe-cp-out-rt1440 | 5/5 | 47.1 | 43.0 | 21.22 | 22.15 | 23.27 | 99 | 1.2 | 2074 | 3.0% |
| p3-tfe-cp-out-rt1440-abL0 | 5/5 | 56.0 | 49.4 | 17.81 | 18.84 | 20.24 | 98 | 1.4 | 2074 | 2.6% |
| p3-tfe-cp-room-rt1080 | 5/5 | 57.7 | 53.3 | 17.34 | 17.89 | 18.77 | 98 | 1.4 | 1375 | 1.0% |
| p3-tfe-cp-room-rt1080-abL0 | 5/5 | 60.2 | 54.3 | 16.64 | 17.21 | 18.42 | 97 | 1.3 | 1375 | 1.4% |
| p3-tfe-cp-room-rt1440 | 5/5 | 32.8 | 31.0 | 30.54 | 31.34 | 32.21 | 98 | 1.8 | 2074 | 0.7% |
| p3-tfe-cp-room-rt1440-abL0 | 5/5 | 35.1 | 31.8 | 28.57 | 29.41 | 31.44 | 98 | 1.8 | 2074 | 1.2% |
| p3-tfe-d1-rt1080 | 5/5 | 98.0 | 74.9 | 10.02 | 12.58 | 13.36 | 95 | 2.1 | 1376 | 2.1% |
| p3-tfe-d1-rt1080-abL0 | 5/5 | 104.6 | 75.7 | 9.27 | 12.49 | 13.20 | 95 | 1.9 | 1376 | 1.4% |
| p3-tfe-d1-rt1440 | 5/5 | 56.7 | 43.3 | 17.20 | 21.77 | 23.08 | 97 | 3.9 | 2075 | 1.5% |
| p3-tfe-d1-rt1440-abL0 | 5/5 | 60.7 | 43.4 | 15.98 | 21.75 | 23.06 | 97 | 4.1 | 2075 | 1.0% |
| p3-tfe-d1-vk1440 | 5/5 | 1240.4 | 567.3 | 0.71 | 1.27 | 1.76 | 31 | 6.8 | 687 | 6.3% |
| p3-tfe-d2-rt1080 | 3/3 | 116.5 | 80.9 | 8.34 | 10.91 | 12.36 | 98 | 1.6 | 1376 | 1.8% |
| p3-tfe-d2-rt1440 | 3/3 | 68.2 | 46.1 | 14.09 | 19.45 | 21.70 | 98 | 1.3 | 2074 | 1.2% |
| p3-tfe-d2-vk1440 | 5/5 | 1195.3 | 491.8 | 0.72 | 1.47 | 2.03 | 34 | 6.6 | 687 | 3.0% |
| p3-tse-cp-out-rt1080 | 3/3 | 23.8 | 19.3 | 41.28 | 46.03 | 51.91 | 38 | 7.7 | 1445 | 0.5% |
| p3-tse-cp-out-rt1440 | 3/3 | 23.6 | 18.7 | 41.57 | 47.29 | 53.35 | 56 | 7.6 | 2143 | 0.7% |
| p3-tse-cp-room-rt1080 | 5/5 | 59.8 | 50.5 | 16.66 | 17.83 | 19.79 | 97 | 1.6 | 1376 | 0.6% |
| p3-tse-cp-room-rt1080-abL0 | 5/5 | 81.1 | 62.3 | 12.20 | 13.53 | 16.05 | 96 | 2.3 | 1376 | 1.1% |
| p3-tse-cp-room-rt1440 | 5/5 | 34.7 | 31.1 | 28.78 | 30.29 | 32.11 | 98 | 2.0 | 2074 | 0.8% |
| p3-tse-cp-room-rt1440-abL0 | 5/5 | 47.8 | 40.6 | 20.89 | 22.63 | 24.63 | 98 | 1.3 | 2074 | 0.6% |
| p3-tse-d1-rt1080 | 3/3 | 71.0 | 55.3 | 13.95 | 17.54 | 18.10 | 99 | 0.6 | 1443 | 0.8% |
| p3-tse-d1-rt1440 | 5/5 | 40.7 | 32.1 | 24.61 | 30.36 | 31.18 | 99 | 0.6 | 2141 | 2.0% |
| p3-tse-d1-vk1440 | 3/3 | 362.5 | 208.2 | 2.77 | 3.96 | 4.80 | 36 | 0.0 | 689 | 1.3% |
| p3-tse-d3-rt1080 | 3/3 | 29.7 | 24.4 | 33.13 | 36.80 | 40.95 | 43 | 7.5 | 1443 | 0.7% |
| p3-tse-d3-rt1440 | 5/5 | 29.7 | 24.0 | 33.22 | 37.26 | 41.63 | 73 | 7.6 | 2142 | 0.7% |
| p3-tse-d3-rt1440-abL0 | 5/5 | 29.3 | 22.8 | 33.27 | 38.66 | 43.95 | 63 | 7.3 | 2142 | 0.8% |
| p3-tse-d3-vk1440 | 3/3 | 478.7 | 187.7 | 2.33 | 4.00 | 5.33 | 36 | 0.0 | 688 | 0.7% |

## p3 vs p2 deltas (flag: any of mean, 1 % low, p99 beyond 5 %)
| cell pair | dFPS | d1%low | dp50 | dp95 | dp99 | flag |
|---|---|---|---|---|---|---|
| tfe-cp-out-rt1080 | -12.0% | -6.8% | +13.9% | +11.6% | +7.3% | REGRESSION |
| tfe-cp-out-rt1440 | -11.6% | -11.7% | +13.1% | +13.4% | +13.2% | REGRESSION |
| tfe-cp-room-rt1080 | -2.5% | -0.9% | +2.9% | +2.4% | +0.9% |  |
| tfe-cp-room-rt1440 | -6.0% | -1.9% | +6.6% | +6.3% | +1.9% | REGRESSION |
| tfe-d1-rt1080 | -6.1% | -0.3% | +8.4% | +0.9% | +0.3% | REGRESSION |
| tfe-d1-rt1440 | -9.3% | -1.5% | +10.0% | +3.2% | +1.5% | REGRESSION |
| tfe-d1-vk1440 | +0.7% | -5.2% | -1.7% | +0.8% | +5.5% | REGRESSION |
| tfe-d2-rt1080 | -0.8% | -1.8% | +1.3% | +0.2% | +1.9% |  |
| tfe-d2-rt1440 | +0.1% | +0.1% | +0.4% | -1.0% | -0.1% |  |
| tfe-d2-vk1440 | +2.5% | +3.5% | +0.0% | -2.3% | -3.3% |  |
| tse-cp-out-rt1080 | +0.3% | +2.3% | -0.1% | -1.2% | -2.2% |  |
| tse-cp-out-rt1440 | +0.3% | -2.3% | -0.8% | +0.3% | +2.4% |  |
| tse-cp-room-rt1080 | -26.2% | -22.0% | +37.1% | +31.9% | +28.3% | REGRESSION |
| tse-cp-room-rt1440 | -27.3% | -22.2% | +38.1% | +36.5% | +28.6% | REGRESSION |
| tse-d1-rt1080 | +2.8% | +1.9% | -3.9% | +0.4% | -1.8% |  |
| tse-d1-rt1440 | +4.9% | +5.7% | -5.5% | -2.1% | -5.4% |  |
| tse-d1-vk1440 | -0.1% | +1.8% | +0.8% | -1.0% | -1.8% |  |
| tse-d3-rt1080 | -2.4% | +4.0% | +2.5% | +1.9% | -3.8% |  |
| tse-d3-rt1440 | +1.0% | +3.4% | -0.5% | -1.8% | -3.3% |  |
| tse-d3-vk1440 | +1.6% | +3.6% | +5.6% | -2.9% | -3.5% |  |

## Cause A/B: `srt_iLegacyLights=0` on p3 (5 runs, same hold as p2/p3)
| cell | p2 FPS | p3 FPS | p3 L0 FPS | p3 p99 ms | L0 p99 ms | verdict |
|---|---|---|---|---|---|---|
| TSE cp-room RT 1440p | 47.8 | 34.7 | 47.8 | 32.11 | 24.63 | fully explained (-27 % -> 0 %) |
| TSE cp-room RT 1080p | 81.1 | 59.8 | 81.1 | 19.79 | 16.05 | fully explained (-26 % -> 0 %) |
| TFE cp-out RT 1440p | 53.3 | 47.1 | 56.0 | 23.27 | 20.24 | explained (L0 faster than p2) |
| TFE cp-out RT 1080p | 93.6 | 82.3 | 94.0 | 13.48 | 11.77 | explained |
| TFE cp-room RT 1440p | 34.9 | 32.8 | 35.1 | 32.21 | 31.44 | explained (-6.0 %, just above threshold) |
| TFE d1 RT 1440p | 62.6 | 56.7 | 60.7 | 23.08 | 23.06 | mostly explained; -3.0 % remains, below threshold |
| TFE d1 RT 1080p | 104.3 | 98.0 | 104.6 | 13.36 | 13.20 | explained |
| TSE d3 RT 1440p | 29.4 | 29.7 | 29.3 | 41.63 | 43.95 | no regression at 5 runs; L0 irrelevant |

No second A/B (translucency/exposure) was needed: L0 explains every real regression cell. L0 changes lighting (the legacy light path is the M0.1 lighting feature), so these are diagnoses of the cost of that feature, not a fix. [EXP]

## Verdict per regression
- **TSE cp-room (Persepolis 2_2, marker 1):** -26 to -27 % mean, 1 % low -22 %, p99 +28 %, far above the 5 % threshold. Cause: legacy lights (restored fully by L0). Largest cost.
- **TFE cp-out (Oasis, marker 2):** -12 % mean (1080p/1440p), p99 +7 to +13 %. Cause: legacy lights.
- **TFE d1 RT:** -6.1 % (1080p) / -9.3 % (1440p) mean, 1 % low and p99 flat (<2 %). Cause: legacy lights (L0 recovers 1440p to -3 %).
- **TFE cp-room RT 1440p:** -6.0 % mean, 1 % low -1.9 %: marginal, above threshold only in mean; cause legacy lights. 1080p: -2.5 %, not a regression at 5 runs.
- **TFE d1 Vulkan 1440p:** 1 % low -5.2 %, p99 +5.5 %, mean +0.7 %; run CV 4.0 % (p2) and 6.3 % (p3): inconclusive/noise [ASM], no A/B because the raster path does not use the RT light path. TFE d2 Vulkan flat.
- **TSE d3 RT 1440p:** earlier 3-run hint disappears at 5 runs (+1.0 % mean, 1 % low +3.4 %, p99 -3.3 %): measurement noise; no regression. **TSE d1 RT 1440p:** +4.9 %, not a regression.
- Uncertainty: 3 or 5 runs per cell; p2 cells ran before p3 within each hold; CV 0.4-6.3 %. Differences above ~10 % are well beyond CV; the 5-6 % ones are borderline. Process VRAM is +20 to +33 MiB in p3.

## M1 note
The legacy-light path costs 6 to 27 % FPS in light-heavy scenes (worst case TSE Persepolis). Before the Preview3 release decide: (a) accept as the price of the M0.1 lighting feature, (b) lower the default or cap the number of legacy lights per frame, or (c) optimise the path (light culling/budget). Re-measure the same cells (TSE cp-room, TFE cp-out, TFE d1) after any change.

Per-cell raw data stays local under `G:\sstre-tmp\e3\p23esults\main` (5-run) and `main-3run` (3-run); GATE-05.
