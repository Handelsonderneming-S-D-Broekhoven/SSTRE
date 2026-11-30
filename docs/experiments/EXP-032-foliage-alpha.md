# EXP-032: Foliage and cut-out planes (RDF-028): asset pipeline vs RT alpha test (draft)

| | |
|---|---|
| Track | FOL |
| Stage | research (staged testing, owner issue #26) |
| Work package | POC-129 (RDF-028) |
| Links | RDF-028, POC-123 (mixed atlases), EXP-023 (A3 effect-safe recipes), EXP-021 (FXT translucency) |
| Status | **Final (research).** Static audit and runtime A/B done (§4). No engine, RTGL1 or toolkit code changed |
| Date | 2026-11-30 |

Evidence labels as in the [README](./README.md). Per-texture tables, captures and crops are local only (GATE-05); this report names level names, classes and engine identifiers only.

## 1. Question

The owner reports that foliage and similar cut-out geometry (palms, plants, vines, grates) looks wrong in 0.1.0-preview4. Is the cause the texture enhancement pipeline, the RT alpha-test path, or both?

## 2. Scope

- All albedo textures with an alpha channel in the Preview4 slices (First Encounter level 01, Second Encounter levels 1_0 and 1_1): 14 + 53 textures. Of these, 12 are vegetation and 26 are cut-out world (brush) textures. The rest are character skins, props and effects with alpha.
- Three variants per texture: the Classic source, the shipped raster texture (SE1 v4 file with mip 0 only; the engine builds the mip chain at load), and the shipped RT override (BC7, KTX2 with a pre-generated mip chain).

## 3. Static analysis

### 3.1 Asset pipeline [EXP]

Script `fol_audit.py` (local). All values are medians over the vegetation and cut-out-world subsets.

| Check | Classic | SSTRE (raster / RT) | Verdict |
|---|---|---|---|
| Source alpha kind | smooth (anti-aliased edges), not 1-bit | smooth | no class change (the engine's 1-bit `TEX_TRANSPARENT` path is not involved on either side) |
| Coverage at alpha 0.5, mip 0 | reference | difference <= 0.002 | preserved |
| Coverage at alpha 0.5, mips 1-4 (raster: engine box chain; RT: Compressonator chain) | reference | within 0.01 per level | preserved. Alpha-coverage loss in mips is **not** the cause: these textures have broad leaf masses, not thin blades |
| BC7 alpha error vs raster texture | n/a | MAE 0.001-0.007 | negligible |
| RGB under alpha 0 next to the edge | **black** on all cut-out world textures and some model foliage (dark fringe in Classic) | close to the edge colour (the enhancement fills it) | SSTRE has **fewer** dark fringes |
| Straight-alpha mip bleed (edge RGB of a box mip vs an alpha-weighted mip) | 0.01-0.04 | raster 0.001-0.03 | SSTRE lower |
| Alpha transition band, in source texels | 1.6-2.8 (vegetation), about 4.3 (world) | +0.5-0.9 (vegetation), +0.1-0.4 (world) | slightly softer edge. No effect on an alpha-0.5 test; small effect under the RT rule (§3.2) |
| Colour ringing at leaf edges (A3 halo fraction, EXP-023 audit) | reference | 7-23 % of texels outside the source footprint range | **asset-side**: an over-sharpened look on leaves in every renderer |

Mixed atlases and effect-safe processing: none of the vegetation or cut-out-world textures is an effect by usage (A3 `usage` metadata). The A3 effect recipes and the POC-123 mixed-atlas rule did not apply to them and do not change them.

### 3.2 Rendering [SRC]

| Path | Alpha test | Mip used for the test | Colour at the edge |
|---|---|---|---|
| OpenGL raster | `glAlphaFunc(GL_GEQUAL, 0.5)` (`Gfx_OpenGL.cpp`) | hardware LOD | same sample |
| Vulkan raster | `TexturedAlpha.frag`: `a < 0.5` discards; alpha = product of layers x vertex colour | hardware LOD, LOD bias 0 | same sample |
| RT (RTGL1) any-hit | `RtAlphaTest.rahit`: a hit is ignored if `avg(rgb) * a + a < 0.5`, first layer only, times the material colour | `texture()` with an implicit LOD in a ray-tracing stage samples the **base level** (GLSL: implicit derivatives exist only in fragment shaders) | The primary hit colour uses a gradient or ray-cone LOD (`HitInfo.inl`), i.e. a **different, coarser** mip. The first layer is forced opaque in the combiner |

Engine classification (`RTModels.cpp`, `RTBrushes.cpp`): `STT_TRANSPARENT` model surfaces and `BPOF_TRANSPARENT` brush polygons are `RG_GEOMETRY_PASS_THROUGH_TYPE_ALPHA_TESTED`. `BPOF_TRANSLUCENT` brushes are also ray traced as alpha-tested unless FXT's `srt_iTranslucentBrushMode` rasterizes their additive or partial-alpha layers. Back faces get a flipped normal; nothing models light passing through thin leaves.

Consequences:

1. **Threshold mismatch.** The RT rule depends on colour. A bright texel survives down to alpha 0.25; a black one needs 0.5. Bright leaves grow by about 0.3 texels per edge texel compared with raster (coverage +0.4 to +3.5 points per texture, the same on Classic and SSTRE). Black-filled Classic cut-outs are unaffected, because there rgb = 0.
2. **Visibility and colour come from different mips.** The visibility mask is the full-resolution cut-out, unfiltered at distance; the colour is a blurred mip. A CPU model of 16 sub-pixel jitters per pixel (`fol_anyhit_sim.py`) gives the per-pixel flicker p(1-p):

   | Texels per pixel | Any-hit, base level | Any-hit, LOD-matched mip | Raster rule, LOD-matched |
   |---|---|---|---|
   | 1 | 0.004-0.013 | 0.004-0.012 | 0.004-0.012 |
   | 4 | 0.015-0.049 | 0.010-0.019 | 0.009-0.021 |
   | 8 | 0.026-0.064 | 0.013-0.039 | 0.014-0.033 |

   At 4-8 texels per pixel the base-level test is 1.6-3.5 times less stable on vegetation (about 1.0-1.4 times on the grid-like world cut-outs). That shows up as sparkle and noisy, jagged foliage silhouettes that the temporal upscaler and denoiser cannot settle. The 2x SSTRE textures raise this only slightly (+0-20 %), because both texture sets are already under-sampled at those distances. This is a **renderer** defect that SSTRE textures make a little worse.
3. **Leaf-card shading.** Ray-traced lighting on single planes without transmission makes the undersides of canopies and the vines very dark. The raster paths use SE's per-model lighting, which is the same on both sides. This is a renderer effect (material model).

## 4. Runtime A/B

Setup [EXP]: preview4 binaries and shaders, level 1_1 (Second Encounter, marker 1, vegetation view) and level 01 (First Encounter, marker 1, temple view); SSTRE textures (enh) vs Classic textures (orig) x RT vs Vulkan raster; 2 frames each, cvars reset before every run (`reset-cvars.ps1`), GPU lock, watchdog. Local sheets: `G:\sstre-tmpol\sheetsol-{tse,tfe}-m1-p4{enh,orig}-api{2,1}.png` (api 2 = RT, api 1 = Vulkan). One frame per configuration, so the numbers are indicative, not statistical.

Measured on the 1_1 vegetation view (frame area without HUD, luma-normalised):

| Comparison | Mean abs difference | Reading |
|---|---|---|
| Vulkan: SSTRE vs Classic textures | 0.05 | textures alone change foliage little |
| RT: SSTRE vs Classic textures | 0.17 | |
| Classic textures: RT vs Vulkan | 0.50 | renderer dominates |
| SSTRE textures: RT vs Vulkan | 0.58 | |

Pixels darker than 30/255: Vulkan 11-12 % (both texture sets); RT 50 % (Classic) and 56 % (SSTRE). Edge energy: RT 0.137-0.138 for both texture sets vs Vulkan 0.088 (SSTRE) and 0.103 (Classic). By eye: the dark canopy undersides, ragged leaf silhouettes and dark vines appear with **Classic textures under RT as well**; SSTRE textures add a slightly more painterly, sharpened leaf look in both renderers. The First Encounter temple view contains almost no foliage and shows no cut-out difference. The RT frame is also darker overall (lighting model), which inflates the dark fraction; the sheets show the dark leaf cards are the same structures.

## 5. Classification

| Symptom | Cause | Evidence |
|---|---|---|
| Dark undersides, dark vines, ragged canopy silhouette (main) | **RT renderer**: any-hit at base mip with colour-weighted threshold, single-plane leaf cards without transmission | present with Classic textures under RT (§4), absent in Vulkan on both texture sets; source analysis and jitter model (§3.2) |
| Painterly or over-sharpened leaf colour (secondary) | **Asset**: SR colour ringing at leaf edges (halo fraction 7-23 %) | A3 audit; small Vulkan enh-vs-orig difference (0.05) |
| Lost or thinned cut-out, black fringes, mip alpha loss | **Not a cause**: coverage, mips and BC7 alpha preserved, fewer dark fringes than Classic | §3.1 |

Main cause confirmed (RT renderer); secondary cause confirmed (asset ringing, minor). The A/B is single-frame, so the frequency of sparkle in motion is supported by the model, not measured.

## 6. Proposed universal fixes

All fixes are universal (by geometry pass type or texture class, never per texture) and sit behind an explicit setting, with the default unchanged until an A/B shows the change is better.

| ID | Layer | Change | Cost | Risk | When |
|---|---|---|---|---|---|
| F1 | RTGL1 any-hit | Test alpha at a **footprint-matched LOD**, not at the base level: `textureLod` with an LOD from hit distance x the pixel spread angle x the triangle texel density (UV area over world area, computable from the triangle in the any-hit shader; RTGL1 already has ray-cone helpers in `RayCone.h`). Apply it to the primary and reflection rays only; shadow and indirect rays may keep the base level or use a coarser LOD. Switch: a new `RgDrawFrame` parameter, set from an engine cvar | 1-2 dev days + one A/B. A few ALU per any-hit invocation; the expected frame cost is under 1 % (formal measurement by E3) | medium: shadow and visibility parity across ray types; RTGL1 change coordinated by the lead | Preview5 / M1 |
| F2 | RTGL1 any-hit | Optional **raster-parity threshold** `a >= 0.5` instead of `a*(1+avg(rgb)) >= 0.5` for alpha-tested geometry. The colour-weighted rule only made sense for black-keyed translucent brushes, which FXT's `srt_iTranslucentBrushMode` now rasterizes. Switch-controlled, global | under 0.5 day + one A/B | low: bright cut-outs get thinner by about 0.3 texels and match raster | Preview4.1 candidate if the lead accepts an RTGL1 shader change; otherwise Preview5 |
| F3 | Toolkit (vegetation and cut-out classes) | Footprint-clamped (anti-ringing) colour within N texels of the alpha edge, reusing A3's alpha-aware resample and clamp. Alpha stays conventional (it is already correct). Pack rebuild for the slice levels | 1-2 days incl. pack rebuild and QA (halo fraction target under 2 %) | low; slightly softer leaf detail | Preview5 (asset pack) |
| F4 | Packager, RT KTX2 | Generate RT mips with A3's coverage-preserving, alpha-weighted chain instead of Compressonator's straight-alpha box chain, then encode each level | 0.5-1 day | low; the measured gain is small today (coverage is already preserved) | later, hygiene |
| F5 | RT material | Two-sided or thin-surface lighting for alpha-tested vegetation (transmission term or a normal facing the light) | several days; this is material-model work | medium-high | M2 (PBR or material stage) |

Rejected: per-texture alpha-test overrides (`alpha_test` lists) for foliage; raising the threshold globally (thins all cut-outs); mip bias on primary albedo (does not fix visibility).

## 7. RDF-028 update (proposal)

RDF-028: status **confirmed, renderer-side primary, asset-side secondary**. Owner: RT (any-hit rule and leaf-card lighting); A3 for the ringing clamp. Fix proposals F1-F5 (§6); F2 and F3 await an owner decision and are **not implemented**. Status: Draft -> Triaged.
