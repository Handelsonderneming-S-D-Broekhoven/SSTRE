# EXP-030: Stage M3 preparation: POC-94 survey protocol and geometry hook-point review (draft)

| | |
|---|---|
| Track | GEO (preparation; stage M3 is **not** started) |
| Stage | research, desk work only (staged testing, owner issue #26) |
| Work packages | POC-94 survey protocol; input to POC-54, POC-55, POC-56 (a, b) and POC-103 |
| Owner issues | #22 (geometry before PBR), #35 (animation interpolation) |
| Dossier | addendum to [RD-013](../research/RD-013-geometry-enhancement.md) §1.1, §7, §7.1 |
| Status | **Draft.** Owner questions Q1-Q9 are decided ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22#issuecomment-7258231679)), see §4.2. Nothing was built, run or captured. Source read in the SSTRE-Engine integration worktree, HEAD `68e9385d`; RD-013 G1 cites Serious-Engine-RT `0e7f223` |
| Date | 2026-11-29 |

Evidence labels as in the [README](./README.md). The number EXP-030 is provisional (EXP-029 is taken); the lead may renumber.

## 1. POC-94 gameplay-capture survey protocol

### 1.1 Goal and what is ranked

Rank visibly angular geometry in representative gameplay of both campaigns and classify every finding on two axes (RD-013 §7 item 4, backlog POC-94).

| Axis | Values | Meaning |
|---|---|---|
| Kind | **facet** (shading) | angularity comes from flat per-polygon shading; the silhouette is acceptable. Fixable by POC-54/55 |
| | **silhouette** | the outline or the surface itself is coarse (polygon count). Needs POC-56 |
| | **both** | coarse silhouette and flat shading (typical for curved ground and columns) |
| Class | **world brush** | brush polygons of sectors and brush entities: ground, rock, cave walls, and curved architecture (columns, arches, domes) as a sub-class |
| | **model** | character, enemy, prop (items, decoration) as sub-classes |

Why the kinds separate [SRC]: brush polygons all get the plane normal in RT (§2.1), so on brushes every facet is a shading choice, and a silhouette defect only where the dihedral angle between neighbours is large. Model meshes carry authored per-vertex normals (§2.3), so their visible angularity is mostly silhouette [ASM A5, verified by this survey].

Ranking metric: **visibility score** = screen share x time on screen [ASM, per backlog POC-94], defined in §1.4.

### 1.2 Scene selection (both campaigns)

Candidate pool: the existing R1 scene and survey lists (`G:\sstre-tmp\r1\harness\scenes.csv`, `survey-tfe.csv`, `survey-tse.csv`, `survey-tse2.csv`; local, read-only) and existing demos. Target: at least 6 scenes per campaign (RD-013 §7 item 4 [ASM]); plan 8 per campaign to allow 2 rejects.

Rules, in order:

1. **Surface-type coverage** per campaign: at least 2 outdoor scenes with natural ground or rock, 2 interiors with curved architecture, 2 scenes with close enemies, 1 with props and pickups, 1 with the first-person weapon.
2. **Level coverage**: no level more than twice; one scene each from an early, middle and late level. Starting pool by level name: First Encounter: Tomb of Ramses, Valley of the Kings, Oasis, Sewers, Metropolis, Karnak, Great Pyramid; Second Encounter: Palenque, Teotihuacan, Ziggurrat, Persepolis, Tower of Babylon, Gothic Castle, Land of the Damned, Corridor of Death.
3. **Gameplay-typical camera**: player height, forward view, as reached by the deterministic marker checkpoints. Reject scenes that differ only by lighting.
4. **Enemy scenes**: marker checkpoints are frozen and may show no enemy [ASM]. Use a demo where an enemy fills at least 10 % of the view; otherwise record the gap. Q3 is decided (G3): new short demos or scripted encounters are authorized, outside benchmark exclusivity.
5. The final list is kept locally with notes; the public report has level names and class counts only (GATE-05).

### 1.3 Capture method (existing harnesses; CPU-only analysis first)

**Step A, reuse (CPU only).** Check the ledger `G:\sstre-tmp\ledger\runs.jsonl` and `G:\sstre-tmp\r1\runs\` for existing captures of candidate scenes (preview2 and M0.1 builds). Score those directly. This is the POC-94 path in the backlog (CPU-only analysis of existing captures).

**Step B, gap fill (needs the GPU lock; later; never during a benchmark campaign).** Use the R1 comparison harness read-only (copy its arguments, do not edit it):

```
& G:\sstre-tmp\r1\harness\r1-compare.ps1 -Game <tfe|tse> -Level <level> -Marker <n> `
   -Configs rt-orig,vk-orig -ShotAt 24 -Tag geo94-<scene> -Owner GEO -Stage research `
   -Question "POC-94 survey capture" -Reuse
```

| Capture | Config / debug mode | Purpose |
|---|---|---|
| beauty | `rt-orig` (shows the flat-normal facets) and `vk-orig` (original lightmap look) | what the owner sees; facet versus original look |
| wireframe | `-DebugMode wire` (sets `wld_bShowTriangles` and `mdl_bShowTriangles`, harness line 157) on `vk-orig` | polygon density and silhouette tessellation |
| models off | `-DebugMode nomodels` | isolates world brushes from models |
| reference | `cvk` | confirms the angularity is original, not a port defect |

Original textures (`-orig`) are used on purpose, since enhanced textures would hide or add detail. One shot time per scene suffices (checkpoints are frozen). `-Reuse` copies existing passes instead of rerunning. The harness records every run in the ledger. All captures stay local; no screenshot is published.

**Step C, enemy and weapon views** (Q3 decided yes, G3): `-Demo <dem> -FreezeAt <t>` at moments where the enemy fills at least 10 % of the view; never combine `-Demo` with `-Esc` (harness rule).

### 1.4 Scoring rubric

One row per finding (one visually distinct angular object or surface in one scene). Two scorers (GEO and the lead); differences above 1 point are resolved together on the wireframe capture.

| Field | Scale | How |
|---|---|---|
| Scene id, level, game | text | local list |
| Class, sub-class | per §1.1 | |
| Kind | facet / silhouette / both | wireframe shows coarse outline polygons: includes silhouette; fine outline but shading bands follow polygon borders: facet |
| Screen share S | 0..4 | under 1 %, 5 %, 15 %, 30 %, above; from a mask drawn on the beauty capture |
| Time on screen T | 0..4 | share of the typical traversal of the scene in which the finding is in view: under 10 %, 25 %, 50 %, 75 %, above [ASM, estimated from the demo or neighbouring markers] |
| Visibility V | 0..16 | S x T |
| Angularity A | 0..3 | 0 smooth, 1 slight banding, 2 clearly polygonal, 3 jarring; judged at 1080p |
| Fixability note | text | facet: expected cure POC-54/55; silhouette: POC-56a/b; risks (portal, hard edge, animation) |
| Priority P | V x A | ranking key; ties broken by class diversity (RD-013 §7 item 3 needs at least 3 top-ranked scenes per campaign) |

Outputs:

1. `G:\sstre-tmp\geo\survey\scores.csv`: all findings (local; per-asset names allowed only here).
2. `G:\sstre-tmp\geo\survey\top10-<campaign>.csv`: ranked top 10 per campaign, feeding POC-54..56 and the choice of at least 3 scenes per campaign for RD-013 §7 item 3.
3. `G:\sstre-tmp\geo\survey\contact-<campaign>.png`: local contact sheets, beauty beside wireframe.
4. A public summary (a section here or a successor EXP): scene count, counts per class and kind, level names, shape of the ranking. No asset names, paths, hashes or images.
5. Ledger entries for every capture run (reused or executed).

Pass criteria are RD-013 §7 item 4. Effort estimate: about 0.5 day per campaign for step A and scoring; step B adds about 3 captures of roughly 45 s each per scene [ASM, from the survey harness comment] under one lock hold.

## 2. Static source review (read-only, no build)

Paths are relative to `SamTFE/Sources/Engine/` of the integration worktree; `SamTSE` has the same code and line numbers for the cited regions of `RTBrushes.cpp` and `RTModels.cpp`. [SRC] unless marked.

### 2.1 World brushes: per-vertex normals and smoothing

- **Normals are the plane normal.** `Raytracing/RTBrushes.cpp:586-598` (`RT_ProcessNormals`) writes `bpo_pbplPlane->bpl_plRelative.vector` into every vertex of every polygon. Called per polygon at `:1078`, only when `!onlyTexCoords`. No smoothing exists today.
- **No smoothing groups in the data.** `BPOF_*` (`Brushes/Brush.h:330-358`) has no crease or smoothing flag. `BPOF_DARKCORNERS` (`:345`, "here was gouraud") and `BPOF_NOPLANEDIFFUSION` (`:347`) belong to the lightmap path [ASM: irrelevant to RT normals; verify]. Groups must therefore be derived: dihedral angle, material, sector, flags.
- **Adjacency is available.** Polygons keep `bpo_apbvxTriangleVertices` (`Brush.h:435`, `CBrushVertex *` pointers) and `bpo_aiTriangleElements` (`:436`), filled in `Brushes/BrushTriangularize.cpp:938-970`. The RT layer copies positions at `RTBrushes.cpp:573-583` and re-bases indices at `:738-750`. Shared corners can be found by pointer identity [ASM: sharing across sectors must be checked; position-hash welding is the fallback].
- **Batching and upload.** Polygons are collected per entity, sorted by batching key and flushed as one geometry per key (`RTBrushes.cpp:780-823` entry struct and sort, `:996-1105` batching loop, `:341-490` flush). Normals go out at `Raytracing/SceneBrushes.cpp:128` (`stInfo.pNormalData = brush.normals`) into RTGL1 static or static-movable geometry. The normal array is parallel to the vertex array, so a smoothing pass can run after polygon collection and before the flush without changing indices, UVs, batching key or sector order.
- **Determinism.** The comment above `RT_PolygonBatchEntry` (`RTBrushes.cpp:~764-779`) requires the grouped order to be identical between the upload pass and the tex-coord and rasterized update passes (`RT_UpdateBrushTexCoords`, `:492`). Those passes skip `RT_ProcessNormals` (`:1076-1079`). A smoothing pass must be a pure function of polygon data, so normals are stable between passes.
- **Budgets.** `SceneBrushes.cpp:36-41`, `:62-82` (`FitsIntoStaticBudget`): 4096 geometries (1024 reserved for dynamic), 1,048,576 static vertices, 3,145,728 static indices; parts beyond that are dropped with a console message. Smoothing adds no vertices; subdivision does (risk R2).

Hooks for brush smoothing (ranked):

| # | Hook | Pros | Cons |
|---|---|---|---|
| H1 | pre-pass over the polygon batch entries in `RT_AddBatchedPolygons` (`RTBrushes.cpp:996`), replacing the call at `:1078` by a lookup into smoothed normals | runtime, setting-controlled (off reproduces preview2), no data files, UVs and indices untouched | load-time CPU; needs a vertex-welding table per brush entity; must survive the `onlyTexCoords` passes |
| H2 | offline normal table from the AssetCompiler keyed by (brush part, polygon, corner), read by the RT layer | deterministic, no load cost, curated overrides | new derived-data path and key stability; derived data is game-derived (ADR-0002: local only) |
| H3 | inside RTGL1 | none | RTGL1 sees one geometry's triangles, no sector or material semantics; rejected |

Recommendation [ASM]: H1 for POC-54, written as a pure function so it can later be exported as an H2 table.

### 2.2 World brushes: what must not change

| Semantic | Where it lives | Consequence for the hook |
|---|---|---|
| Collision | engine `CBrushPolygon` / `CBrushSector` data (RD-013 A2) | the RT arrays are file-static (`RTBrushes.cpp:51-52`); smoothing and render-only copies never touch brush structures [ASM: verify no physics code reads them] |
| UVs | `RT_ProcessTexCoords` `RTBrushes.cpp:648-736`; scroll updates `:492-514` | smoothing leaves UVs alone; subdivision interpolates UVs and keeps layer and scroll handling and part indices |
| Sector, portal, visibility | traversal in `Raytracing/RTModelCulling.cpp` (`RT_AddActiveSector` `:199`), portal, mirror and warp flags in the batching key | a refined mesh is emitted per original polygon, inherits flags and key, never merges across sectors, never refines portal, mirror or water polygons |
| Hard edges | not stored | crease angle plus "different material, sector or flags = hard" (RD-013 A1) |
| Raster path | lightmaps, original renderers | out of scope (RD-013 U2); refinement exists only in the RT upload |

### 2.3 Models: normals, frames, interpolation

- **Storage.** `CModelData::md_FrameVertices8/16` (`Models/ModelData.h:82-83`) hold per-frame, per-vertex records with a packed normal: 8-bit uses `mfv_NormIndex` into the 256-entry `avGouraudNormals` (`Models/Normals.h:22-23`), 16-bit uses `mfv_ubNormH/P`. Normals are authored, per frame, and quantized.
- **Unpack and lerp.** `UnpackFrame` (`Models/RenderModel_View.cpp:1087`; 8-bit non-lerp normal path `:1470-1490`, lerp branches follow) reads two frames and lerps vertices and normals by `rm_fRatio`. The RT layer calls it with `bNeedNormals = true` (`Raytracing/RTModels.cpp:1050-1059`) and copies mip vertices to surface vertices including the `RMF_INVERTED` flip (`:~1071-1100`).
- **Where frame interpolation (#35) happens.**
  (a) `CAnimObject::GetFrame(iFrame0, iFrame1, fRatio)` (`Base/Anim.cpp:1064-1115`): `fFrameNow = (tmNow - start) / oa_SecsPerFrame`, `iFrame0` and `iFrame1` from `ClipFrame(fFrameNow)` and `ClipFrame(fFrameNow+1)`, `fRatio` the fractional part. `tmNow` includes `GetLerpFactor()*TickQuantum`, so rendering interpolates sub-tick. The blend is **linear between authored frames** with the animation's own frame period.
  (b) Blending between animations exists only as `AOF_SMOOTHCHANGE` (`Anim.cpp:900-914`): the new animation starts after the current one ends and the last frame blends into the first (`:1100-1112`). There is no mid-animation pose blend.
  (c) The RT copy is `RT_SetupModelRendering` (`RTModels.cpp:791-815`, `mo.GetFrame` at `:797`); the raster copy is `Models/RenderModel.cpp:162, 519`. Attachment reference vertices are lerped separately (`RTModels.cpp:721-736`).
- **Implications for #35** [SRC/ASM]. Visible stepping can come from: authored low frame rates with linear lerp; 8-bit position and normal quantization jitter; paused frames with `fRatio = 0` (`Anim.cpp:1079-1086`); frame-rate coupling via the sub-tick factor; no blend at animation changes. Smoother interpolation (for example Catmull-Rom over `i0-1..i1+1`, or normal slerp) is a change inside `GetFrame` consumers or `UnpackFrame`. It stays visual-only if game logic never reads the ratio triple: logic uses `FrameInTime` / `GetFrame()` (`Anim.cpp:1049-1052`) and animation lengths [ASM: verify no game code reads the triple; hitboxes use frame bounding boxes, `Models/Model.cpp:2069`, not the interpolated mesh].
- **A normal-recompute hook already exists but is disabled.** `Models/RTModelNormalsFix.cpp:71-130` (`RT_FixModelNormals`) rebuilds per-vertex normals from triangles for every frame and recompresses them. It is called after load at `Models/Model.cpp:1763-1764` and starts with an unconditional `return;` (`RTModelNormalsFix.cpp:75`), so authored normals are used. It is the natural template for a configurable version. As written it sums area-weighted face normals over the main mip per vertex index, so it smooths across UV seams (acceptable, UVs are per surface vertex) and across hard edges (no crease rule).
- **Per-texture override.** `IsCalcNormalsForced` (`Raytracing/CustomInfo.cpp:897`, applied at `RTModels.cpp:604-617`) drops authored normals so that RTGL1 generates flat ones; weapons invert the default (`srt_bWeaponUseOriginalNormals`, EXP-026). Any model smoothing must respect it.
- **LOD.** Mip choice is `RT_GetMipFactor` (`RTModels.cpp:675-684`, `srt_fModelLODMul/Add`) and `GetMipModel` (`:839`). Each `ModelMipInfo` (`ModelData.h:60-70`) has its own element list and maps `mmpi_auwMipToMdl` and `mmpi_auwSrfToMip` into the shared `md_FrameVertices`. New vertices appended to the shared array are usable by any mip that lists them.
- **UVs.** Carried per surface vertex (`ms_iSrfVx0`, `ms_ctSrfVx`), not per model vertex.

Hooks for model smoothing and subdivision:

| # | Hook | Notes |
|---|---|---|
| M1 | body of `RT_FixModelNormals` (existing, disabled), run once at load (`Model.cpp:1763`) | normals only, same vertex count; 8-bit models limited to the 256-direction table; edits shared data, so it would also affect raster renderers unless gated or run on an RT-private copy (R4, R5) |
| M2 | offline refinement by the AssetCompiler into a derived model variant, loaded by the RT layer only | keeps raster and logic untouched; needs a derived-asset load path and a fallback to the original |
| M3 | runtime refinement in `RT_RenderModelData` after `UnpackFrame` (per frame) | simplest for POC-56b spikes and #35 prototypes; per-frame CPU and BLAS refit cost; not for production |

Constraints on model refinement:

- Original vertices keep their indices (append new ones after `md_VerticesCt`): attachment centre, front and up vertices are referenced by index (`Models/Model_internal.h:289`, used at `RTModels.cpp:~707-740`).
- New vertices need positions for **all** `md_FramesCt` frames, computed with a frame-independent stencil (topology and rest-pose creases only), so interpolation stays crack-free and frames do not morph differently.
- Each mip keeps its own element list; the mip choice function is unchanged; a refined mip 0 must not pop when switching, or lower mips are refined less.
- New triangles inherit the parent's `MappingSurface` (material).
- Bounding boxes used for culling and gameplay are untouched; refined vertices must not exceed the original frame box [ASM].

### 2.4 RT upload (shared)

Brushes: `SceneBrushes.cpp:110-140` (static or static-movable). Models: `Raytracing/Scene.cpp:272-303` (`RG_GEOMETRY_TYPE_DYNAMIC`, `pNormalData = model.normals`; null normals make RTGL1 derive flat ones; `RG_GEOMETRY_UPLOAD_GENERATE_INVERTED_NORMALS_BIT` for inverted models). Dynamic geometry is re-uploaded every frame, so refined models multiply upload and BLAS refit cost per visible enemy. RTGL1 consumes per-vertex normals and tangents (RD-013 G2): smoothing needs no API change; terminator correction (POC-55) stays in RTGL1.

## 3. Hook-point summary

| Need | Brushes | Models |
|---|---|---|
| Normal smoothing (POC-54) | H1: pre-pass before the flush (`RTBrushes.cpp:996-1080`, call site `:1078`) | M1: `RT_FixModelNormals` (`Model.cpp:1763`, disabled at `RTModelNormalsFix.cpp:75`) |
| Subdivision (POC-56a/b) | refined triangles per original polygon inside the same batch (RT layer or offline table); flags and key inherited; movable brushes excluded first | M2 offline derived model; M3 for spikes; append-only vertices, all frames |
| Interpolation (POC-103) | n/a (moving brushes use transforms) | `CAnimObject::GetFrame` (`Anim.cpp:1064`), `UnpackFrame` (`RenderModel_View.cpp:1087`), RT copy `RTModels.cpp:791-815`, attachments `:721-736` |
| Unchanged by construction | collision, sector/portal/visibility, UVs, batching key, LOD choice, animation timing and logic frame (`Anim.cpp:1049-1052`) | |

## 4. Risks and open questions for the owner

### 4.1 Risks

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R1 | No smoothing groups in the data: automatic creases can round intentional edges or miss facets | medium | angle plus material, sector and flag rules; curated overrides last (owner prefers general rules, #22 item 5) |
| R2 | Static budget (1,048,576 vertices, 3,145,728 indices, 4096 geometries) is shared by all brush parts; subdivision can exceed it on large levels and RTGL1 silently drops geometry | high on large levels | per-level budget check; cap refinement by remaining budget; fall back to the original mesh |
| R3 | Dynamic model geometry is re-uploaded every frame; refined enemies raise upload and BLAS refit cost with enemy count | medium | refine only top-ranked classes; LOD keeps distant enemies coarse; measure with POC-53 |
| R4 | 8-bit models only have 256 normal directions; smoothed normals may band | low-medium | 16-bit path or side array |
| R5 | `RT_FixModelNormals` edits shared model data and would change raster renderers | medium | RT-private copy or RT-only flag |
| R6 | Model subdivision across frames: frame-dependent weights cause cracks or shimmer; 8-bit positions limit precision of new vertices | medium | append-only vertices, one stencil for all frames; validate all frames of all animations |
| R7 | Smooth render mesh versus flat collision: shadow and contact differences (feet float or sink, bullets hit air) | high for brushes | normals-only first; limit vertex movement; gameplay demos 5/5 (RD-013 §7) |
| R8 | Interpolation changes (#35) leaking into gameplay timing | high | change render-side consumers only; keep `FrameInTime` and animation lengths; verify no game code reads the ratio triple |
| R9 | Survey bias: frozen marker checkpoints may show no enemies | medium | demo checkpoints (§1.3 step C) |
| R10 | Derived meshes are game-derived data | medium | local-only outputs (ADR-0002); only recipes and parameters public |
| R11 | Movable brush entities use static-movable geometry and the `onlyTexCoords` passes | low-medium | exclude from refinement in the first version; smooth only within a part |
| R12 | Terrain is not in the brush RT path (RD-013 G5) | low | record as out of scope if found |

### 4.2 Owner questions and decisions

All nine questions were decided on 2026-11-29 16:36 CET ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22#issuecomment-7258231679)); Q9 is a lead decision.

| Q | Question | Decision |
|---|---|---|
| Q1 | Default for smoothing (POC-54/55) | **G1:** validated normal smoothing is **on by default**, with an explicit user toggle that restores the original rendering. |
| Q2 | Raster renderers | **G2:** RT first; raster later where feasible, with the original mesh as fallback. |
| Q3 | Enemy scenes: new short demos or scripted encounters | **G3:** authorized, outside benchmark exclusivity. |
| Q4 | Curved architecture | **G4:** refine both natural geometry and curved architecture, preserving intentionally sharp edges and the authored character. |
| Q5 | Subdivision budget | **G5:** a dynamic, proportionate triangle, VRAM and BLAS budget derived from M1 evidence. The costs are measured and the original-mesh fallback is kept (risk R2). |
| Q6 | Delivery form of refined models | **G6:** locally generated derived replacement models via the AssetCompiler are approved; proprietary derived assets are never distributed (ADR-0002). |
| Q7 | #35 expectations | **G7:** animation interpolation is evaluated with both perceptual and measured criteria, first-person weapons first. Gameplay timing, collision and networking are preserved. |
| Q8 | LOD shading | **G8:** minor shading differences across LODs are acceptable, but there must be no visible popping. |
| Q9 | Numbering and home of survey results | **Lead decision:** the survey results go in this document (EXP-030). |

Coordination note (dedicated server, [issue #64](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64), RD-020 D2): render-only geometry must not change server-side collision or the CRC and integrity checks. Refined meshes live in a separate render-only asset layer.

## 5. Readiness and later GPU needs

- **Ready now (CPU only)**: scene pool, reuse of existing captures, scoring and ranking, hook decisions, risk list.
- **Needs the GPU lock later**: gap-fill captures (§1.3 steps B and C, outside benchmark campaigns); any prototype of H1 or M1 (build and run); the POC-54..56 validation matrix (demo replays 5/5, load time, frame time, BLAS/TLAS size) and the M1 baseline (POC-53).
- **Not done here**: no build, run or capture; GitHub not read.
