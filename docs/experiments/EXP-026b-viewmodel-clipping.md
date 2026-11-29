# EXP-026b: First-person weapon clipping into world geometry (owner issue #28, not accepted)

| | |
|---|---|
| Track | WPN2 |
| Stage | M0.1, research (staged testing, owner issue #26) |
| Work package | POC-96 follow-up: owner did not accept #28. Weapon clipping into walls is still visible on practically all weapons in manual play |
| Register | RDF-011 (RT weapon framing / wall clipping), proposed reopen + new entry (section 7) |
| Engine reference | SSTRE-Engine `m01/integration` @ `68e9385d` (0.1.0-preview3); RTGL1 `m01/foga-rtgl1` @ `ae157d8` |
| Status | **DRAFT. Investigation only ([DOC]/[SRC]/[ASM]). Nothing in this document is tested at runtime.** Runtime reproduction waits until track E3 releases the machine (quiet mode); section 6 is the plan |
| Date | 2026-11-29 |

Evidence labels: [DOC] documents and build files, [SRC] source with file:line, [ASM] assumption or estimate (not verified), [EXP] runtime result (none in this document).

## 1. Summary

- **Build provenance.** All 12 preview3 launchers run `m01/integration` @ `68e9385d`. That revision contains the three WPN commits as `b33ffcb4`, `69c40bcb` and `c87fe930`. Their effective cvars at startup are the compiled defaults, because no launcher script or shipped config file sets them. All 12 preview2 launchers run `sprint2/integration` @ `7eeed884`, which has none of the WPN code. [DOC]
- **Most likely tested build.** The only game session recorded in the preview3 folders is a manual session of **preview3, TSE-Classic, RT launcher**, with fullscreen 16:9 modes and levels 1_0 and 1_1. It started with no persistent symbol file, so the WPN cvars were at their defaults: viewmodel FOV mode 2, projection 1, near clip 1, depth scale 1.0, oriented normals 1. The WPN RT fixes were therefore **active** in the session the owner most likely played. [DOC]
- **Root cause hypothesis (RT).** The preview3 RT fix corrects the *framing*: the weapon is drawn with its own FOV. It provides **no layer separation**. The weapon is still ordinary geometry in the world TLAS, and the primary ray is a single closest-hit trace over world and first-person instances together. The mapping `z' = z * u / k` brings the weapon closer to the eye only by the framing factor k (1.2 for the chainsaw, 1.8 for the shotguns and colts at 16:9). Lateral offsets are unchanged and the depth scale is u = 1 by default. Up to about 0.8 m of weapon still lies in front of the eye. Any surface closer than that wins the closest-hit test: oblique walls, corners and door jambs, ledges, stairs, enemies and moving brushes. The head-on wall tests of EXP-026 (P3/P4) are close to the most favourable case, which explains why they passed. [SRC] + [ASM]
- **Raster (Vulkan / OpenGL).** The SE1 depth-range partition is intact. The weapon is drawn after the world into depth [0, 0.1] and the world into [0, 0.9], so the weapon covers everything except surfaces within about 1.1 times the world front clip. No source evidence predicts raster clipping. The repro plan still covers raster so this is not assumed. [SRC]
- **The existing fixes therefore address framing, not clipping.** Their reduction of wall intersection is a side effect of the factor k. The preview3 README line "in RT the weapon has its own projection (no clipping into walls)" overstates this. [SRC]/[DOC]
- **Proposal.** Phase 1, engine only (about 1 day): "viewmodel fit". A uniform, image-neutral scale keeps the whole RT weapon within a safe radius of the eye, inside the player's collision volume. Phase 2, RTGL1 fork plus engine (about 3 to 4 days): a first-person layer in the primary ray, with first-person geometry traced first and a matching depth path for rasterized first-person parts. That gives the raster guarantee against everything, including enemies. Both go behind cvars, defaults decided after measurement. No per-weapon data.

## 2. Build provenance [DOC]

Method: build READMEs, `release-bin-manifest.json` (engine commit, tree, SHA-256 per file), DLL hashes (recomputed for `Engine.dll`, TFE and TSE), cvar name strings in `Engine.dll` and `GetViewmodelFOV` in the entity DLLs, launcher `.cmd` files, launch scripts, shipped startup scripts, persistent symbol files and game logs in the build folders. All checks are read-only.

| | 0.1.0-preview2 | 0.1.0-preview3 |
|---|---|---|
| Engine | `sprint2/integration` @ `7eeed884` (manifest) | `m01/integration` @ `68e9385d` (manifest, README) |
| RTGL1 | `0eb4c4a` | `ae157d8` |
| Binaries = manifest | (not rehashed) | yes: `Engine.dll` TFE and TSE hashes equal the manifest; the Classic folders carry the same files |
| WPN commits | no; cvar strings absent from `Engine.dll`, `GetViewmodelFOV` absent from `EntitiesMP.dll` | yes: `b33ffcb4` (= `fb87d08f`), `69c40bcb` (= `d6deca8a`), `c87fe930` (= `552b2b6d`); all five cvar names in `Engine.dll` of TFE and TSE, `GetViewmodelFOV` in `Entities.dll` and `EntitiesMP.dll` |
| Launchers | `<game>\Bin\SeriousSam.exe +script <launch script>`; the script sets only `sam_iGfxAPI` (0 OpenGL, 1 Vulkan, 2 RT), menu, network and debug switches, and the texture profile (SSTRE folders) or `sam_iVideoSetup=1` (Classic folders) | identical apart from the version comment |
| Viewmodel cvars in shipped scripts | none | none (launch scripts, texture profile and startup scripts checked) |
| Persistent symbol file shipped | none | none |

Effective viewmodel settings at startup, per launcher:

| Build | Launchers | `gfx_iViewmodelFOVMode` | `srt_bViewmodelProjection` | `srt_bViewmodelNearClip` | `srt_fViewmodelDepthScale` | `srt_bWeaponNormalsOriented` |
|---|---|---|---|---|---|---|
| preview2 | all 12 (TFE, TSE, TFE-Classic, TSE-Classic x Vulkan / OpenGL / RT) | n/a; behaves as 0 | n/a; behaves as 0 | n/a; behaves as 0 | n/a; behaves as 1 | n/a; behaves as 0 |
| preview3 | TFE, TSE, TFE-Classic Vulkan / OpenGL / RT (never started: no log, no persistent file) | 2 (compiled) | 1 (compiled) | 1 (compiled) | 1.0 (compiled) | 1 (compiled) |
| preview3 | TSE-Classic Vulkan / OpenGL / RT | 2 | 1 | 1 | 1.0 | 1 |

Notes:
- The `srt_*` cvars act only on the RT path. On Vulkan and OpenGL only `gfx_iViewmodelFOVMode` matters.
- The folders share no persistent symbol file. Each game folder keeps its own, written when the game exits. Preview2 values cannot leak into preview3.
- TSE-Classic in preview3 has a persistent symbol file written at the end of the recorded session. It holds exactly the compiled defaults above and `sam_iGfxAPI=2`. The session log shows that the file did not exist when that session started.

Session evidence (local logs, not published in detail):
- **preview3, TSE-Classic, RT launcher**: the command line is the RT launch script. The session switched through fullscreen 16:9 modes from the menu, ending at 1920x1080 fullscreen, played 1_0 then 1_1, and tried a quicksave. The log was written after the build was assembled. This is the only game log in the preview3 folders. Conclusion: **the owner most likely tested preview3 TSE-Classic RT with the WPN fixes active**, at a 16:9 aspect. Earlier launches of the same folder would have been overwritten in the log. Copies outside the build folders cannot be seen; hence "most likely".
- **preview2, TSE-Classic, RT launcher**, 1920x1080 windowed, 1_0. This matches the original #28 report used by EXP-026.

## 3. Source review of the viewmodel path

### 3.1 Original and raster renderers (SE1, Classic-VK, SSTRE Vulkan/OpenGL)

| Step | Evidence |
|---|---|
| Call order: world first, then `CPlayer::RenderHUD` calls `RenderWeaponModel`, then the first-person chainsaw particles with the world projection | [SRC] `SamTSE/Sources/EntitiesMP/Player.es:4939` (TFE `Entities/Player.es:4271`) |
| Weapon projection: copy of the player projection, front clip `wpn_fClip[weapon]`, depth range near 0 / far 0.1, FOV `GetViewmodelFOV(wpn_fFOV)` | [SRC] `SamTSE/Sources/EntitiesMP/PlayerWeapons.es:1045-1050` (mirror model 989-1013); TFE `Entities/PlayerWeapons.es:845-847, 888-890` |
| World projection depth range [0, 0.9], background [0.9, 1] | [SRC] `SamTSE/Sources/Engine/Rendering/Render.cpp:300-301`, 389 |
| The projection's depth range is applied with `gfxDepthRange` when model rendering begins | [SRC] `Engine/Graphics/DrawPort.cpp:416`, `Engine/Models/RenderModel.cpp:87` |
| Vulkan: depth range = viewport min/max depth | [SRC] `Engine/Graphics/Gfx_wrapper_Vulkan.cpp:250-259`, `Engine/Graphics/Gfx_Vulkan.cpp:1058-1066` |
| Vulkan projection maps the near plane to NDC 0.5 and the far plane to 1 (GL-style halving), so world depth >= 0.45 for d >= front clip and weapon depth <= 0.1 | [SRC] `Engine/Graphics/Vulkan/SvkMatrix.cpp:66, 71` |
| No depth clear before the weapon; it is depth-tested against the world and against itself | [SRC] no clear between `Player.es:4939` and `EndModelRenderingView` (`PlayerWeapons.es:1092`); only `FillZBuffer` calls are at the start of world rendering (`Render.cpp:875-904`) |
| Upstream identical: Classic-VK `510d36f` (`SamTFE/Sources/EntitiesMP/PlayerWeapons.es:1041-1043`, `Render.cpp:285-286`), Croteam original (`Sources/EntitiesMP/PlayerWeapons.es:1021-1023`, `Render.cpp:276-277`), Serious-Engine-RT (`Sources/EntitiesMP/PlayerWeapons.es:1021-1023`) | [SRC] |

Consequence [SRC, arithmetic]: with the world front clip n = 0.25 m, OpenGL world depth is 0.9 * (1 - n/d). That drops below the weapon's maximum of 0.1 only for d < 1.125 n, about 0.28 m. On Vulkan it never drops below 0.45 for d >= n. The player's collision keeps static geometry farther away than that [ASM]. **Original-game expectation: the weapon never intersects world geometry or models. It is drawn over everything near the eye and only occludes itself.** SSTRE raster keeps this behaviour; the only SSTRE change in raster is the FOV (`GetViewmodelFOV`, `Engine/Engine.cpp:131-149`).

### 3.2 SSTRE RT path (preview3)

| Step | Evidence |
|---|---|
| Under RT, `BeginModelRenderingView` only records the weapon FOV and front clip, then returns | [SRC] `SamTSE/Sources/Engine/Models/RenderModel.cpp:62-73`, handed on at 501-502 |
| `RT_AddFirstPersonModel` computes `k = tan(worldFOV/2) / tan(weaponFOV/2)`, `lateralScale = u`, `depthScale = u / k` with `u = srt_fViewmodelDepthScale` (default 1), and `nearClip = wpn_fClip` | [SRC] `Engine/Raytracing/RTModels.cpp:1494-1501`; defaults `Engine/Raytracing/SSRTGlobals.h:58-62` |
| Per vertex: camera-space x and y are scaled by u, z by u/k, then clipped on the CPU against `wpn_fClip`. The image equals the weapon projection; the geometry stays real world-space geometry | [SRC] `RTModels.cpp:255-263` (design comment), 325-420 |
| The parts go to RTGL1 as `RG_GEOMETRY_VISIBILITY_TYPE_FIRST_PERSON`; rasterized (blended) weapon parts are uploaded too | [SRC] `RTModels.cpp:553, 657-667` |
| RTGL1 primary visibility: **one** `traceRayEXT` with mask world + refl/refr + first-person, closest hit wins; no priority for first-person instances | [SRC] RTGL1 `Source/Shaders/RaygenCommon.h:82-85, 190-205`; caller `RaygenPrimary.inl:260` |
| The primary hit writes the depth used by the rasterizer; rasterized geometry is depth-tested against it | [SRC] `RaygenPrimary.inl:299-300`; engine sets `RG_RASTERIZED_GEOMETRY_STATE_DEPTH_TEST` with the world projection (`Engine/Raytracing/Scene.cpp:324, 331`) |
| Rasterized geometry may carry its own view-projection and viewport (min/max depth) per upload, but SSRT passes null (world projection, depth [0, 1]) | [SRC] RTGL1 `Include/RTGL1/RTGL1.h:587-599`; `Scene.cpp:331, 371` |
| Masks: first-person geometry casts no shadows on the world, is not seen in world reflections, receives world shadows and reflects the world | [SRC] `RaygenCommon.h:87-130` |
| Primary ray minimum distance 0.001 (no near plane for traced geometry) | [SRC] RTGL1 `Source/VulkanDevice.cpp:739` (SSRT does not set it) |

**Why the weapon intersects world geometry in RT** ([SRC] mechanism, [ASM] magnitudes):
1. There is no layer: any world triangle closer to the eye than the weapon along a pixel's ray hides the weapon, and the part of the weapon behind it disappears. That is the "clipping into the wall" picture.
2. The only thing keeping the weapon in front is its distance. With u = 1 the depth shrinks by k only. EXP-026 puts weapon geometry at up to about 1 m in front of the eye. At 16:9 (k as in EXP-026) that leaves about 0.83 m for the chainsaw, 0.56 m for the shotguns and colts and 0.38 m for the knife. The lateral offsets (weapon to the right of and below the eye, about 0.1 to 0.3 m [ASM]) are not reduced at all.
3. The player's collision keeps static brushes only a radius r_c from the player's vertical axis (r_c about 0.5 m [ASM], to be measured). Head-on, the weapon tip at depth z' intersects once z' > r_c. Obliquely, with the wall normal at angle θ to the view direction, the depth of penetration along the normal is z' cos θ + x sin θ. Example: shotgun at 45°, z' = 0.56 m, x = 0.25 m, gives 0.57 m > r_c. Oblique walls, outside corners, door jambs, low walls, steps and railings at hip height are therefore worse than the head-on wall that P3/P4 tested.
4. Not bounded by player collision at all: enemies (melee range, model larger than its collision box), moving brushes (doors, lifts), small props.
5. Animation: `WeaponMovingOffset` (bob and banking, `PlayerWeapons.es:1100-1110`), firing and reload animations and chainsaw shake move the geometry forward or sideways frame by frame. Contact therefore flickers in and out during play.
6. Rasterized first-person parts (muzzle flashes, blended attachments) are depth-tested against the world's ray-traced depth. They are hidden by the same surfaces.

**Assessment.** `d6deca8a` / `69c40bcb` fixed framing, front clip and normals. EXP-026 §4.2 and §8.3 already state that a complete RT viewmodel layer needs RTGL1 support. The "no clipping at the wall" result of P3/P4 covers only head-on approaches. The owner's observation is consistent with the source and is not a build mix-up.

## 4. Proposed universal correction

No per-weapon or per-level data. All new behaviour sits behind cvars; defaults change only after the section 6 measurement shows the result is better.

### 4.1 Phase 1: RT "viewmodel fit" (engine only, SSTRE-Engine `Engine/Raytracing/RTModels.cpp`)

Idea: scale the weapon uniformly towards the eye (x, y, z by the same factor). Every vertex stays on its own camera ray, so the image does not change; this is the existing `srt_fViewmodelDepthScale` mechanism. The factor is chosen automatically, so that the whole weapon fits inside a sphere of radius `r_safe` around the eye. With `r_safe` below the player's collision radius and below the headroom above the eye, no static brush can lie inside that sphere. The weapon then cannot intersect static world geometry, whatever the angle.

- `u_eff = min(srt_fViewmodelDepthScale, r_safe / R)`, where R is the largest eye distance of the mapped weapon. R comes from the weapon's all-frames bounding box (`CModelObject::GetAllFramesBBox`, `Engine/Models/ModelObject.h:83`) mapped to camera space, taking the maximum over the main model and its attachments. One stable value per weapon, so the weapon does not pulse with its animation. The double colt and double shotgun second model uses the same u.
- Cvars (persistent user): `srt_iViewmodelFit` 0 = off (preview3 behaviour), 1 = fit; proposed dev default 0, proposed default 1 after the test. `srt_fViewmodelSafeRadius` default 0.35 m [ASM], calibrated below the measured collision radius. Debug only, not saved: `srt_bViewmodelStats` prints R, k and u_eff once per second for the repro.
- Lighting and shadows: the weapon is shaded from positions within `r_safe` of the eye, so world shadows and light on it match the player's own position. There is no light leaking from the other side of a wall. This is close to SE1's viewer-light shading of the weapon. Specular and reflection directions are unchanged, because the normals of the unmodified weapon are kept (`RTModels.cpp:346-383`). The weapon is still absent from world reflections and still casts no shadow on the world (masks unchanged).
- Known limit 1: rasterized first-person parts nearer than the world front clip (0.25 m) are clipped by the RTGL1 rasterizer, which uses the world projection. The barrel-end flares lie near R * u_eff, about `r_safe`, so `r_safe` must stay above about 0.3 m. Alternative to evaluate: upload rasterized first-person parts with the per-upload view-projection of the weapon (`RTGL1.h:595-599`). That only works if its depth stays consistent with the traced depth.
- Known limit 2: Phase 1 does not protect against enemies, moving brushes or props inside the sphere.
- Effort: about 40 to 60 lines in `RT_AddFirstPersonModel` plus cvar declarations (TFE and TSE). About 1 dev day including the targeted test. Cost: 8 bounding-box corners per weapon per frame; negligible [ASM].

### 4.2 Phase 2: RT first-person layer (RTGL1 fork + engine)

The raster guarantee, "the weapon is drawn over everything near the eye", carried over to RT:
- RTGL1 `tracePrimaryRay` (`RaygenCommon.h:190-205`) gets a mode flag. It first traces with mask `INSTANCE_MASK_FIRST_PERSON` only; on a hit that is the primary surface, otherwise it traces again with the world mask. Reflection, refraction, shadow and indirect masks stay as they are.
- Rasterized first-person parts: the primary pass also stores a first-person-only depth (far where no first-person hit). The raster pass tests first-person rasterized uploads against that depth instead of the world depth. This needs a first-person flag on `RgRasterizedGeometryUploadInfo` (API extension in the SSTRE fork, as with `RgDrawFrameFogParams`). That keeps the muzzle flash correctly behind or in front of the gun, which EXP-026 rejected "depth test off" for.
- Engine: pass the flag (`srt_bViewmodelLayer`, default 0 until measured) and mark first-person rasterized uploads.
- Trade-offs: one extra traced primary ray per pixel. The ray is restricted to the tiny first-person BLAS set, so TLAS traversal culls most instances by mask; estimate 0.1 to 0.3 ms at 1440p on the reference GPU [ASM], to be measured under the lock. Used alone, weapon parts that lie behind a wall would be *shown* but lit and shadowed from the other side of the wall. **Phase 2 is therefore meant to be combined with Phase 1**: Phase 1 keeps the shading positions next to the eye, and Phase 2 covers enemies, doors and props. Motion vectors and denoiser inputs come from the hit that is used; first-person surfaces already go through the same path.
- Effort: RTGL1 about 150 to 250 lines (uniform field, primary trace, one R32F image, raster pipeline variant, API field), engine about 30 lines. About 3 to 4 dev days plus tests. Technical, no asset references, suitable for upstream; coordinated by the lead (RTGL1 changes).

### 4.3 Raster

No change proposed: the SE1 partition already gives the expected result (section 3.1). If the runtime check (section 6) shows raster intersections after all, the first suspects are the OpenGL band d < 1.125 n and the Vulkan viewport depth being reset by a draw-port lock within the weapon pass (`Engine/Graphics/GfxLibrary.cpp:1754`). A depth clear before the weapon is **not** proposed: the first-person particles drawn after the weapon need the world depth (`Player.es:4942-4952`).

### 4.4 Rejected

- Per-weapon offsets or FOV tweaks (forbidden; do not fix angles or enemies).
- Disabling the depth test for rasterized first-person parts: translucent parts would show through the opaque weapon (EXP-026 §4.2).
- Enlarging the player collision radius: changes gameplay.
- Lowering the RT world front clip for all rasterized geometry so that pulled-in flares survive: costs depth precision for every rasterized world surface; only as a measured fallback.

## 5. Documentation corrections (for the lead)

- Preview3 README "in RT the weapon has its own projection (no clipping into walls)": the next README should say "framing fixed; RT can still show the weapon intersecting nearby geometry (#28, open)".
- EXP-026 §4.2 "removes most wall intersection" and §8.3 "With the default, P3/P4 show no clipping at the wall": these hold for the head-on case only. Superseded by this document once tested.

## 6. Runtime reproduction plan (after E3; nothing executed)

Rules: GPU lock (`gpu-lock.ps1 run -Owner WPN2 ...`), game watchdog in every run (the WPN harness `run-game.ps1` has it), network off, ledger check before each run and record after it, captures local only (`G:\sstre-tmp\wpn2\runs`).

**Harness.** A copy of the WPN harness (`G:\sstre-tmp\wpn\scripts\run-game.ps1`, `pair.ps1`, `crop.ps1`), not edited in place. It needs two additions. (a) Turning: either support extended scan codes (arrow keys) in the hold list, or bind turn actions to non-extended keys in the runtime's control file. (b) A weapon-off twin run: the same input script with `hud_bShowWeapon=0` in the extra script.

**Scenarios** (TSE `1_2 Palenque` spawn area = the P3/P4 recipe; TFE `02 Sand Canyon` with NETRICSA closed = P4d):

| Id | Scenario | Input |
|---|---|---|
| S1 | head-on wall hug (P3/P4 baseline) | W into the wall 4 s |
| S2 | oblique wall, about 30° and 60° | turn for a fixed time, then W plus strafe into the wall |
| S3 | outside corner / door jamb | strafe along a wall past an edge |
| S4 | steps, ramp, low wall or railing at hip height (SE1 has no real ladders) | walk up to it, look slightly down |
| S5 | close-up enemy (melee) | god mode, wait for contact; qualitative (not deterministic) |
| S6 | firing at the wall (recoil, reload); TSE chainsaw attack at the wall and in a corner (#31) | Fire held during S1/S2 |

**Weapons** (representative, not per-weapon tuning). TSE: chainsaw, colt, double shotgun, minigun, rocket launcher, laser, cannon. TFE: knife, double colt (mirror path), single shotgun, tommygun, rocket launcher, cannon.

**Configurations.** Classic-VK Vulkan (reference), SSTRE Vulkan, SSTRE OpenGL (S1/S2 only), SSTRE RT at preview3 defaults, and RT with `srt_fViewmodelDepthScale=0.3` (diagnostic: if the intersections disappear, the depth-only cause is confirmed). After Phase 1: RT with `srt_iViewmodelFit=1`. After Phase 2: with the layer on and off. Aspects: 1600x900 (16:9; the owner's session was 16:9) and 1720x720 (2.389, as in P3). Original textures (TSE-Classic, as the owner played).

**Staging (#26).**
- R1, diagnostic (about 8 runs, about 15 GPU minutes): TSE S1+S2+S6 with shotgun, chainsaw and rocket launcher. RT default vs depth scale 0.3, plus the Classic-VK reference and SSTRE Vulkan, all at 16:9.
- R2, after the Phase 1 dev build: R1 plus S3/S4, the TFE set, 2.389, OpenGL S1/S2 and S5 qualitative.
- R3: the full matrix only for the next preview candidate (Integration).
- Reuse: WPN P3/P4 (ledger `20261128211641-WPN-6370`, `20261128212921-WPN-7685`) as the S1 baseline for `m01/wpn` (same RT code as preview3).

**Acceptance metric.**
- For each scenario frame, M_ref is the weapon mask from the Classic-VK weapon-on/weapon-off twin: pixels whose difference exceeds the threshold, after a 3x3 morphological opening. Raster draws the complete weapon, and framing is equal across renderers (EXP-026 P2/P4), so M_ref is the weapon's full silhouette. M_test is the same mask for the configuration under test.
- **Occlusion ratio O = |M_ref \ M_test| / |M_ref|**: the share of the weapon silhouette covered by world geometry or models. In addition, the largest connected occluded region L, in pixels at 1600x900.
- Pass: O <= 0.5 % and L <= 50 px in every S1 to S4 and S6 frame of every weapon. S5 is judged by eye (no world or enemy pixels inside the silhouette).
- Pose check: outside M_ref the twin frames must agree (mean absolute difference below the noise threshold measured on a static frame), otherwise the run is invalidated. RT frames are captured after at least 1 s stationary so the denoiser settles.
- Phase 1 check without images: `srt_bViewmodelStats` must report R * u_eff <= r_safe for every weapon.
- Cost: short FPS A/B under the lock for Phase 1 and Phase 2 (RT, TSE 1_2, 16:9). Formal performance stays with E3.

## 7. Proposed register changes (for R1 / lead)

| Entry | Change |
|---|---|
| RDF-011 | Status back to **open**. Framing part fixed (`69c40bcb`), clipping part not: RT has no first-person layer; the weapon stays within about 0.4 to 0.8 m of the eye and intersects nearer geometry at oblique angles, corners, steps and enemies ([SRC], untested). Owner issue #28 not accepted |
| RDF-new | "RT first-person weapon intersects nearby world geometry and models". Campaign TFE+TSE, renderer RT, all weapons, kind engine (RT layer + RTGL1), severity S2, proposed correction §4.1 + §4.2, regression = §6 metric, owner WPN2 / POC-96 |

## 8. Coverage

| Item | Status |
|---|---|
| Build provenance preview2/preview3 (manifests, hashes, strings, launchers, scripts, persistent files, logs) | executed (read-only) |
| Source review: raster call order, projection, depth range, Vulkan/OpenGL depth mapping, upstream comparison | executed |
| Source review: SSRT first-person path, RTGL1 primary visibility, masks, rasterized first-person parts | executed |
| Collision radius, weapon extents, k per weapon at the owner's aspect | [ASM]; measured in R1 |
| Any runtime run | **deferred** (E3 quiet mode) |
