# EXP-020b: Auto-exposure floor and the 1024-light cap (M0.1 RD-016 follow-up)

Track LIGHT2, 2026-11-28. Follows EXP-020. Engine branch `m01/light` (commits `b4e84ddd` exposure, `b10a3258` light cap). Not pushed.
Labels: [SRC] source, [EXP] measured. One run per cell, not quiet mode, indicative. Start views at 1600x900, mean RGB.

## Task 1: auto-exposure floor (`tonemapping_min_log_luminance`, default -4)

The floor was hard-coded to -4 in the per-level reset, so the cvar alone did not stick [SRC]. The floor can be changed per run through the `[defaults]` key of the local tuning overlay; the commit adds `srt_fExposureFloor` (per-level default, still -4). Max stays 0 (normal auto exposure).

| Start view | Raster | RT -4 | RT -3 | RT -2 |
|---|---|---|---|---|
| TSE 1_2 cave | 17/23/16 | 57/74/59 | 41/54/43 | 28/38/30 |
| TSE 3_1 Gothic Castle | 94/92/89 | 93/92/103 | 74/72/81 | 60/58/66 |
| TFE 03 hall | 32/37/45 | 78/86/107 | 74/63/79 | 86/45/57 (red cast) |
| TFE 09 Sewers (dark) | 4/27/14 | 69/70/16 | 50/51/5 | 35/37/5 |
| TSE 1_3 outdoor (RDF-013) | 100/102/76 | 150/133/88 | 135/120/78 | 118/104/68 |

-4 values are reused from EXP-020 (p1/p2) except 1_3 (new). TFE 03 and 09 were captured after the RDF-019 weapon quarantine; their -4 reference had the synthetic weapon in frame.

Reading:
- -2 is clearly closer to raster on the 1_2 cave, TFE 09 and 1_3 (RDF-013: sunlit 1_3 drops from +50 % to +18 % luminance).
- On TSE 3_1 the -4 value already matches raster; -3 and -2 make it 20 % and 36 % darker than raster, so a higher floor is worse there.
- On TFE 03 the higher floors show a strong red/purple cast in RT (visible in the captures; -2 worst). Cause not investigated (tonemapper colour behaviour at a higher floor); it is a visible regression.
- Dark areas: higher floors keep dark scenes darker (sewers, cave), none go black.

**Decision:** default unchanged (-4), because -3 and -2 make TSE 3_1 and TFE 03 worse. The floor is not the right single knob; RDF-013 needs the sun/sky calibration from EXP-020 as well. A per-level floor would be a per-level setting, which the method rules discourage, so none was added.

## Task 2: 1024-light cap (`srt_iLightSphMaxCount`)

[SRC] Legacy lights are the last lights submitted (`RT_AddPotentialLightSources` -> `Scene::AddLight`), so the cap cut them first come, first served and silently. On TSE 1_3: 1021 legacy lights offered, room for 904 after original/dynamic lights, 117 dropped.

Changes:
- Over budget, legacy lights are ranked per frame by `luminance * f^2 / (d^2 + f^2)` (f = falloff distance, d = distance to the camera) and the top ones kept; the original order is kept among survivors. Cost is one pass plus `nth_element`, only when over budget. `srt_bLegacyLightPriority` (default 1; 0 = old behaviour).
- Logs once per level: "light budget exceeded" with offered/room/dropped counts, and "light budget reached" from `Scene::AddLight` if any other light is dropped.
- Sector-visible first: not done. SSTRE passes no sector IDs to RTGL1 and per-light visibility is not cheap (open item 3 of EXP-020).

FPS, 1_3 start view, HUD FPS in three captures per run (no 1_3 demo ships; a recorded demo ended after 5 s, so static-view runs were used), two runs per side:

| Config | Run 1 | Run 2 |
|---|---|---|
| first come (0) | 24.6 / 23.9 / 25.4 | 24.7 / 25.2 / 24.9 |
| priority (1) | 25.7 / 24.9 / 25.2 | 24.0 / 25.4 / 22.4 |

No measurable difference (about 24.9 vs 24.6, noise about 1 FPS); mean RGB identical within 0.5. RT on 1_3 runs at about 25 FPS at this view with about 1000 lights; this is a perf observation for RD-014 / M1, not a result of this change.

## Coverage
executed: floors -2/-3 on 5 views, 1_3 at -4, 1_3 raster, 1_3 FPS A/B (p7, p10); reused: -4 and raster values from EXP-020 (ledger 20261128192120-LIGHT-7604/-4604); skipped: OpenGL/Vulkan raster paths (no change); deferred: demo-based FPS on a 1_3 recording.
