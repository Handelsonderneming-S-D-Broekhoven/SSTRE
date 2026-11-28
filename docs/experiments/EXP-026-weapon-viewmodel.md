# EXP-026: First-person weapon viewmodel rendering and framing (POC-96, POC-97)

| | |
|---|---|
| Track | WPN |
| Stage | M0.1, research/dev (staged testing, owner issue #26) |
| Work packages | POC-96 viewmodel rendering and framing (owner issue #28); POC-97 TSE chainsaw targeted verification (owner issue #31) |
| Register | RDF-011 (RT weapon framing), RDF-016 (ultrawide aspect windows), proposals RDF-new below |
| Engine branch | SSTRE-Engine `m01/wpn` from `sprint2/integration` @ `7eeed884` |
| Commits | `fb87d08f` viewmodel FOV per aspect (all renderers); `d6deca8a` RT viewmodel projection; `552b2b6d` RT weapon normal orientation |
| Date | 2026-11-28 |

## 1. Summary

- **The owner's #28 symptoms (TSE-Classic, RT, 1920x1080 windowed) are RT-only.** SSTRE OpenGL and Vulkan draw the weapon exactly as Classic-VK does. They use the SE1 viewmodel convention: the weapon's own FOV (`wpn_fFOV`), its own front clip (`wpn_fClip`) and the depth range [0, 0.1]. Under RT the weapon was world-space geometry traced with the world camera. The projection it was handed was garbage and never used, there was no front clip and no layer separation. The weapon was drawn 1.2 to 4.9 times too small, which exposed arm ends and stocks, and it was cut off by walls. [SRC] confirmed by [EXP].
- **Aspect windows (RDF-016).** Outside the five aspect windows of `SetAdjusters()` (for example 3440x1440), the weapon FOV adjuster keeps a stale value in all renderers. At 2.39:1 that makes the weapon 1.7 times too large and cropped. [SRC] confirmed by [EXP].
- **TSE chainsaw (#31).** The chainsaw bar renders solid black in RT. The flat normals that RTGL1 generates for weapons from the triangle winding face away on surfaces that SE1 draws from their back side, because no back-side pass exists under RT. The cause is confirmed by A/B ([EXP]); the back-side mechanism is inferred from the source ([SRC]/[ASM]). The blade is also cut off by walls (shared #28 cause). Asset replacement is ruled out for TSE-Classic.
- **Fixes:** three small engine commits, each behind a cvar with a preview2 setting: `fb87d08f`, `d6deca8a`, `552b2b6d`. Measured cost: none within noise (RT 105.0 vs 106.3 FPS, 98.7 vs 98.8; raster unchanged).
- **Open:** the world FOV and HUD half of RDF-016 (UI1 / lead). RT mirror over-application on reflective models ([SRC], FXT). Full matrix at Preview3.

## 2. How the original renders the weapon [SRC]

`CPlayer::RenderHUD` calls `CPlayerWeapons::RenderWeaponModel` after the world has been drawn. The weapon gets its own projection, a copy of the player projection with three changes:

| Parameter | World | Weapon |
|---|---|---|
| FOV (horizontal) | `plr_fFOV * _fPlayerFOVAdjuster` (90 * 1.15 at 16:9) | `wpn_fFOV[weapon] * _fWeaponFOVAdjuster` (23..73.5 deg, authored for 4:3) |
| Front clip | `plr_fFrontClipDistance` (0.25 m) | `wpn_fClip[weapon]` (0.1 m) |
| Depth range | [0, 0.9] (sky [0.9, 1]) | [0, 0.1] |
| Placement | viewer | `wpn_fX/Y/Z/H/P/B` relative to `en_plViewpoint`, plus `WeaponMovingOffset` |

The depth range is the viewmodel layer of SE1. Weapon depth always falls inside [0, 0.1], while world depth only reaches 0.1 within about 1.1 times the world front clip (about 0.28 m). The weapon is therefore drawn over all world geometry that the player's collision box allows near the camera, yet it still depth-tests against itself. No depth clear and no extra pass are needed. Double colt and double shotgun draw a second model (mirrored colt, loading hand) with the same projection.

`wpn_fFOV` is far narrower than the world FOV. The weapon models are built for that narrow projection, and geometry such as arm ends and stocks lies outside it or nearer than `wpn_fClip`.

## 3. Renderer comparison [SRC]

| Aspect | Classic-VK raster (reference) | SSTRE OpenGL / Vulkan | SSTRE RT (preview2) |
|---|---|---|---|
| Viewmodel FOV | own (`wpn_fFOV * adjuster`) | same code as Classic-VK (diff: only an RT guard) | **not used**: world camera FOV |
| Front clip | `wpn_fClip` | same | **none** (RTGL1 primary ray t_min 0.001; `primaryRayMinDist` never set) |
| Depth separation | depth range [0, 0.1] (`gfxDepthRange`; Vulkan: viewport min/max depth) | same | **none**: weapon is world-space geometry in the TLAS, mask `INSTANCE_MASK_FIRST_PERSON` |
| Shadows / reflections | n/a (raster) | n/a | RTGL1 masks: first-person geometry receives world shadows, casts none on the world, is not seen in world reflections |
| Aspect handling | `SetAdjusters()` table, 5 exact windows | same | same values, but unused (see FOV) |

RT details:
- `BeginModelRenderingView()` returns at once under RT. `SetupModelRendering()` hands the weapon to SSRT with `CFirstPersonModelInfo.fovH = ((CPerspectiveProjection3D &)_aprProjection).FOVR()`. That casts the `CAnyProjection3D` wrapper itself (not the projection it holds), and `_aprProjection` is never set up under RT, so the value is garbage. `fovH` is never read. The same code is in upstream Serious-Engine-RT, so the defect is inherited.
- `RT_AddFirstPersonModel()` multiplies the weapon's view-relative placement by the world camera transform and uploads the parts with visibility `FIRST_PERSON`. The weapon is then traced with the world projection.
- The scale error per weapon is `k = tan(worldFOV/2) / tan(weaponFOV/2)`. At 16:9 (world 103.5 deg) k is 1.2 for the chainsaw, 1.8 for the shotguns and colts, 2.6 for the knife, and 4.9 for the sniper rifle (the sniper rifle is hidden while zoomed). The weapon looks k times smaller, so geometry that the narrow projection crops (arm ends, stocks, model edges) comes into view. That is the "zoomed out" symptom.
- With no depth separation, the weapon (up to about 1 m in front of the eye) intersects walls that the player can stand closer to. That is the wall-clipping symptom. There is no viewmodel layer in RT, which is the "layer separation missing" symptom.

Aspect windows [SRC] (RDF-016): `SetAdjusters()` in `SeriousSam.cpp` sets `_fWeaponFOVAdjuster` and `_fPlayerFOVAdjuster` only for aspect 1.32-1.34, 1.20-1.26, 1.76-1.78, 1.50-1.70 and 2.32-2.34. 3440x1440 (2.389) and 2560x1080 (2.370) match none, so the values stay at the engine default (1.0) or at the previous resolution's value. At 3440x1440 from a fresh start, the weapon is drawn with its 4:3 horizontal FOV across a 2.39:1 screen. Its vertical extent becomes 25.6 deg instead of 44.3 deg (shotgun), so it is 1.7 times too large and cropped. That affects all three renderers.

## 4. Fixes

### 4.1 `fb87d08f` viewmodel FOV per aspect (all renderers)

`GetViewmodelFOV(fFOV4x3, fAspect)` in the engine, used by `RenderWeaponModel` in TFE `Entities` and TSE `EntitiesMP`. The cvar `gfx_iViewmodelFOVMode` (persistent) selects the mode:
- `0`: Classic-VK, `wpn_fFOV * _fWeaponFOVAdjuster`.
- `1`: analytic Hor+, `2 atan(tan(f/2) * aspect * 3/4)`. It keeps the vertical extent of the 4:3 framing that `wpn_fFOV` is authored for, at every aspect.
- `2` (default): the table inside its five windows, Hor+ outside them. This changes nothing at the listed aspects and fixes unlisted ones (ultrawide, 16:10 variants outside 1.50-1.70, and so on).

At 16:9 the table and Hor+ differ by less than 1% for 57 deg and by 2-5% at the ends of the range (23 and 73.5 deg). The table remains the default inside its windows so that framing at common resolutions does not change. The world FOV half of `SetAdjusters()` (player FOV, HUD values) belongs to UI1 (`m01/ui1`, table split) and is not touched here; see Â§8.

### 4.2 `d6deca8a` RT viewmodel projection

RTGL1 has one camera, so the separate weapon projection is emulated in camera space, per vertex and exactly:
1. **Projection.** `BeginModelRenderingView()` now records the weapon projection under RT (FOV, front clip). `RT_AddFirstPersonModel()` gets both values and the world FOV from the scene. Each camera-space vertex is mapped to `(x, y, z / k)`. That point lies on the same camera ray, so the world camera shows the weapon exactly as the weapon projection would. The weapon also moves k times closer to the eye, which removes most wall intersection.
2. **Front clip.** Triangles are clipped on the CPU against the weapon front clip (`wpn_fClip`, original view space, Sutherland-Hodgman with interpolated UV and normals). This matches the raster near-plane clipping that hides arm ends.
3. **Normals.** RTGL1 transforms normals by `mat3(model)` with no inverse transpose, and for weapons generates face normals (`srt_bWeaponUseOriginalNormals = 0`). The fix passes world-space normals of the *unmodified* weapon. It reproduces RTGL1's face-normal generation on the CPU, including the inverted-normal sign. The shading, specular and reflection directions of the weapon therefore do not change; only its distance from lights differs (now near the eye, as with raster's viewer light).
4. **Optional pull.** `srt_fViewmodelDepthScale` (default 1) adds a uniform scale towards the camera. The image is unchanged, wall intersection drops further, but RTGL1-rasterized parts (additive and translucent attachments such as muzzle flares) are clipped by the world near plane (0.25 m) when pulled closer. The default is therefore 1.

Cvars: `srt_bViewmodelProjection` (default 1; 0 = preview2 behaviour), `srt_bViewmodelNearClip` (default 1), `srt_fViewmodelDepthScale` (default 1, range 0.05-1). Unchanged: RTGL1 visibility masks (shadows, reflections), the first-person muzzle light (camera-based, `RT_FindMuzzleFlashPositionForFirstPerson`), particles (FXP), animation and placement code, gameplay (projectile spawn positions use `wpn_fFOV` independently), third person, world models. Motion vectors: RTGL1 drops previous-frame data when the vertex count of a part changes (`GeomInfoManager`), so clipping cannot read stale data.

Rejected:
- Stretching x,y by k instead of compressing z gives the same image but makes the weapon k times larger in world space, which worsens wall clipping.
- A squash in the instance transform alone would skew RTGL1's normals (about 16 deg at k = 1.8).
- Disabling depth test for rasterized first-person parts would show translucent parts through the opaque weapon.

## 5. Experiments [EXP]

Harness: VS-E `run-game.ps1` copy (window capture, watchdog, focus and socket checks). WPN additions: scan-code key holds (walk and strafe into a wall), taps on the weapon-group keys, and a held left mouse button for Fire. Runs use TSE `1_2_Palenque` with original textures (the owner's TSE-Classic configuration), `cht_bGiveAll`, windowed 1600x900 (16:9) or 1720x720 (2.389, the same aspect as 3440x1440). Fix A/B uses one binary with cvars. Every run: watchdog ok, focus held, 0 TCP/UDP sockets. Captures and crops are local (`G:\sstre-tmp\wpn\runs`, `cmp`).

| Run | Question | Result |
|---|---|---|
| P1 | first probe | inconclusive: the runtime lacked the integration RT tuning data (1_2 cave unlit); synced, rerun as P2 |
| P2 | 16:9, RT fix off/on, VK, GL, Classic-VK | Classic-VK VK = SSTRE VK = SSTRE GL (same frame, same framing). RT fix off: double shotgun about 1.8 times too small, bare forearm and arm end visible. RT fix on: framing matches raster. Chainsaw (k = 1.2): small difference only |
| P3 | 2.389 at a wall, RT and VK, preview2 settings vs fixes | VK mode 0 (preview2): shotgun oversized, mostly off-screen right. VK mode 2: Hor+ framing. RT preview2: small weapon, arm exposed. RT fixes: same framing as VK mode 2, drawn in front of the wall. FPS VK 143.7 / 143.7, RT 105.0 / 106.3 |
| P3 | chainsaw at the wall during the attack, RT bar black: material or normals? | `srt_fModelReflectiveMetallicDefault=0`: bar still black (not the mirror material). `srt_bWeaponUseOriginalNormals=1`: bar textured, as in Classic-VK. Normals are the cause |
| P4 | chainsaw at the wall, preview2 settings vs all three fixes | preview2: black bar, blade cut off by the wall. Fixes: textured bar, complete blade in front of the wall. FPS 98.7 / 98.8 and 96.7 / 96.5 |
| P4 | TSE weapon cycle at the wall, RT vs VK (fixes on) | double colts (mirror path), shotgun, minigun, rocket launcher, laser: same size and position as VK, no clipping |
| P4b-d | TFE weapon cycle, RT vs VK (fixes on) | `01_Hatshepsut` (intro sequence) and the first `02_SandCanyon` run (NETRICSA open) were invalidated by the harness. `02_SandCanyon` with NETRICSA closed: double colts, shotgun, minigun, rocket launcher have the same size and position in RT as in VK. RT weapons look darker and more metallic (material and lighting, not framing) |

Cost: the RT path moves the weapon's vertices (a few thousand per frame) through one 3x3 transform on the CPU, clips them, and orients the normals. No render pass and no depth handling were added. The measured FPS deltas are within run-to-run noise. Raster cost: one `atan`/`tan` per weapon draw.

## 6. POC-97: TSE chainsaw

Owner report: unspecified graphical glitches on the TSE chainsaw. Smallest comparison: Classic-VK reference against SSTRE RT, then RT variants. It covers idle and attack (Fire held), camera movement (walking, strafing), the lit cave corridor, and close to a wall.

Reused evidence: FXP session C `C-tse-saw-*` (TSE chainsaw, VK vs RT, original textures; ledger FXP session C). It shows the RT bar dark at open-field distance as well, not only at the wall.

| Check | Result |
|---|---|
| Asset replacement | TSE-Classic (the owner's configuration) has no chainsaw weapon replacement. The enhanced runtime replaces chainsaw textures (local list); this was not tested here, because the defect is reproduced with original textures [EXP] |
| Geometry, animation, attachments | identical in raster (Classic-VK = SSTRE VK = SSTRE GL); chainsaw shaking (`m_fChainsawShakeDX/DY`) is applied before the RT hand-off, as in raster [SRC] |
| First-person projection | the chainsaw is affected by the #28 RT causes: k = 1.2 at 16:9, so framing is only slightly off, but there is no layer separation, so the blade is cut off by walls during the attack [EXP] |
| Normals (**root cause**) | `srt_bWeaponUseOriginalNormals = 0` (default) withholds the weapon's normals. RTGL1 then generates face normals from the winding (`GEOM_INST_FLAG_GENERATE_NORMALS`). Under RT only the front side of model surfaces is uploaded (`RT_RenderOneSide(..., TRUE)` is disabled), so a face that SE1 shows from its back side gets a normal facing away from the viewer and renders black. Chainsaw bar black with generated normals, correct with authored normals [SRC+EXP] |
| RT reflections and material | metallic 0 does not change the black bar [EXP]. Separate finding: `isReflective` is taken from the mip-level union `mmpi_ulLayerFlags & SRF_REFLECTIONS`, and SE1's reflection strength (`md_colReflections * ms_colReflections`) is not used. Every batched surface of a part with any reflective surface becomes a near-perfect mirror (metallic 1, roughness 0.0001) [SRC]. That is a material-classification matter for FXT; see §8 |
| Particles | first-person chainsaw particles missing in RT = RDF-005 (FXP), not handled here; visible in the Classic-VK attack frame, absent in RT |

Fix `552b2b6d`: the first-person CPU path (§4.2) generates the same flat normals as RTGL1, but flips each face normal to the side of its authored vertex normals (`srt_bWeaponNormalsOriented`, default 1). This keeps the flat look that upstream chose for weapons. It is universal, applies to all weapons, and is cheap. Verified on the chainsaw (P4). The other weapons in the P4 cycle look unchanged.

## 7. Coverage (staged testing, #26)

| Item | Status |
|---|---|
| Source investigation: RenderWeaponModel, projection, depth range, `SetAdjusters`, SSRT first-person path, RTGL1 masks, normals, rasterized parts, motion vectors | executed |
| TSE 16:9: RT on/off, VK, GL, Classic-VK (P2) | executed |
| TSE 2.389 (1720x720 = 3440x1440 aspect): RT and VK, on/off (P3) | executed |
| TSE close to a wall: shotgun, chainsaw attack, weapon cycle (P3, P4) | executed |
| TSE chainsaw A/B: material, normals, fix (P3, P4) | executed; FXP session C chainsaw captures reused |
| TFE `02_SandCanyon` 16:9 RT vs VK (P4d) | executed (wall and ultrawide on TFE deferred: same code as TSE) |
| OpenGL at 2.389 | skipped: the same `GetViewmodelFOV` code path as VK; GL = VK at 16:9 (P2) |
| Enhanced textures (slice) chainsaw | skipped: the defect reproduces with original textures |
| Third person, reflections of the player in mirrors | skipped (code paths untouched: only `SSRT_FIRSTPERSON_ENTITY_START_ID` parts change) |
| Sniper (k = 4.9) | skipped: the weapon is hidden while zoomed, unzoomed covered by the same formula |
| Full matrix (all weapons, TFE + TSE, 3 renderers, 16:9/16:10/21:9/2.39, enhanced textures), Linux build | deferred to Preview3 integration |
| Invalidated / inconclusive | P1 inconclusive (stale runtime tuning data); TFE P4 (ESC opened the game menu), P4b (intro), P4c (NETRICSA) invalidated |

## 8. Open items and follow-ups

1. **RDF-016 world half (lead / UI1).** `_fPlayerFOVAdjuster` and the HUD adjusters still use the exact aspect windows, so at 2.389 the world stays vert-minus (90 deg across the width). The weapon now frames correctly at any aspect, independent of the world FOV. Proposal for the game table of UI1's split (`m01/ui1@9cafcd29`): the same "table in window, Hor+ outside" rule (`2 atan(tan(45 deg) * aspect * 3/4)` = 112.3 deg at 2.389). Not edited here, to avoid two branches changing `SetAdjusters()`.
2. **Reflective model material (FXT).** Classify `isReflective` per surface (flush on an `SRF_REFLECTIONS` change, as on a translucency change), and scale metallic by SE1's reflection strength. [SRC] only; no visible defect isolated in this work.
3. **Optional stronger wall separation in RT.** `srt_fViewmodelDepthScale < 1` pulls the weapon closer at no image change, but RTGL1 rasterizes additive and translucent first-person parts with the world projection, whose near plane (0.25 m) would clip them. A complete viewmodel layer in RT would need RTGL1 support: trace first-person geometry first in the primary ray, or give rasterized first-person geometry its own projection and depth. That is an RTGL1 change for the lead. With the default, P3/P4 show no clipping at the wall.
4. **Upstream.** Both RT defects (`fovH` unused, generated weapon normals) are in Serious-Engine-RT; the patches are technical and suitable for upstream.
5. Linux build of the three commits (CPU-heavy) runs at integration.

## 9. Proposed defect-register entries

### RDF-new: TSE chainsaw bar black in RT (generated weapon normals face away)

| Field | Value |
|---|---|
| ID | RDF-new |
| Reported | 2026-11-28, owner issue #31 (manual play), reproduced by WPN P3/P4 |
| Reproduction | TSE `1_2_Palenque`, give all, chainsaw, idle or attack, any distance; RT, original textures; preview2 / `sprint2/integration` @ `7eeed884` (local ids `p3-saw-*`, `p4-saw-*`) |
| Campaign | TSE (TFE: any weapon with the same surface setup; not seen in P4b) |
| Renderer | RT; textures original (enhanced not needed) |
| Affected class | first-person weapon models (`RMF_WEAPON`, visibility `FIRST_PERSON`) with surfaces seen from their back side |
| Kind | engine (RT layer) |
| Severity | S2: a conspicuous, permanent error on a core weapon in normal play |
| Suspected root cause | reflective mirror material [ASM], ruled out by [EXP] |
| Confirmed root cause | [SRC+EXP] `srt_bWeaponUseOriginalNormals = 0` makes RTGL1 generate face normals from the winding; under RT only front sides are uploaded (`RT_RenderOneSide` back-side pass disabled), so faces seen from their back are shaded from behind; with authored normals the bar is correct |
| Proposed universal correction | orient the generated flat normals with the authored vertex normals (`552b2b6d`, `srt_bWeaponNormalsOriented`, default 1) |
| Regression test | TSE 1_2, chainsaw at the wall during the attack, RT vs Classic-VK: bar textured (local `p4-saw-def`) |
| Performance implications | none measurable (98.7 vs 98.8 FPS) |
| Owner track / POC | WPN, POC-97 |
| Status | fix-in-progress (2026-11-28) |
| Links | EXP-026; `m01/wpn` `552b2b6d` |

### Updates for existing entries

| Entry | Field updates |
|---|---|
| RDF-011 (RT weapon framing) | Confirmed root cause [SRC+EXP]: RT traces the weapon with the world camera; `CFirstPersonModelInfo.fovH` is read from an unset `_aprProjection` and never used; no front clip (`wpn_fClip`) and no depth separation, so the weapon is k = 1.2-4.9 times too small (arm ends and stocks visible) and cut off by walls. Correction: `d6deca8a` (camera-space projection emulation, CPU front clip, unmodified normals; `srt_bViewmodelProjection`, default 1). Regression: P2/P3/P4 frames RT vs VK. Cost: none measurable. Status: fix-in-progress. Scope: also covers "wall clipping" and "layer separation" from #28 |
| RDF-016 (ultrawide aspect) | Weapon half fixed for all renderers by `fb87d08f` (`gfx_iViewmodelFOVMode`, default 2 = table in its windows, Hor+ outside). World FOV and HUD half remains with UI1 / lead (§8 item 1). Status: weapon part fix-in-progress |
