# RD-019: POC-88 MSDF fonts, design note

| Field | Value |
|---|---|
| Status | **Draft** (design only; no build, no GPU run, no measurement). Written 2026-11-29 by track MSDF while a quiet-mode benchmark held the machine |
| Feeds | Backlog POC-88 (MSDF font track, owner [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)), proposed ADR-0017; roadmap UI-4 (sharpness clause moved here) |
| Extends | [RD-018](RD-018-menu-ui-modernization.md) section 5.1 and EXP-024 "POC-88a" (P1..P8 problem list); this note adds file:line evidence for the Preview3 integration engine, per-backend integration points, generator options, test plan and effort |
| Engine read | SSTRE-Engine Preview3 integration (Classic-VK + RT fork), `SamTSE/Sources` (TFE uses the same code path). Paths below are relative to `Sources/`. Evidence labels: [SRC] source read, [DOC] documents, [ASM] assumption, [VERIFY] from general knowledge, must be checked before use |

## 1. Current pipeline [SRC]

1. **Font object.** `CFontData` (`Engine/Graphics/Font.h:49-58`) holds the cell size `fd_pixCharWidth/Height`, spacings, `fd_bFixedWidth`, a texture and a 256-entry table of `CFontCharData` (`Font.h:34-37`): `fcd_pixXOffset/YOffset` (glyph position in atlas pixels) and `fcd_pixStart/End` (ink span, drives the advance). One byte per character: no Unicode, no kerning table.
2. **Layout.** `CDrawPort::GetTextWidth` (`Engine/Graphics/DrawPort.cpp:1399-1448`) sums `(End-Start)*scale>>16 + charSpacing` per character in 16.16 fixed point. `PutText` (`DrawPort.cpp:1451`) uses the same integer arithmetic (`1465-1470`, `1590-1600`); proportional fonts advance by `pixAdvancer`, fixed-width fonts centre the ink in the cell. The alignment variants `PutTextC/CXY/R` (`1703-1722`) call `GetTextWidth`. Everything is in integer pixels of the draw port, so glyph positions snap to pixels.
3. **Scale.** `SetFont` resets `dp_fTextScaling` and `dp_fTextAspect` (`1385-1396`). Menu code sets the scale from the window size (`SeriousSam/MenuPrinting.cpp:282-301`; `SetTextScaling(1.25*W/640*dp_fWideAdjustment*0.7)` at `:342`). Console scale is `ConsoleTextScale` (`GameMP/Console.cpp:44-48`, cvar `con_fTextScale`, auto = integer floor(H/720)); menu fixed-pixel scale is `sam_fUIScale` (`MenuPrinting.cpp:25`); layout switch `sam_iUILayout` (`MenuPrinting.cpp:22`, canvas at `:32-50`).
4. **UV generation.** `fCorrectionU/V = 1/GetPixWidth()` and `1/GetPixHeight()` (`DrawPort.cpp:1485-1486`), `fU0 = pixCharX*fCorrectionU` (`1613-1614`): UVs are atlas pixel offsets divided by the loaded texture size, with a cell-sized quad (`1609-1612`). An atlas of any other resolution (including a plain upscaled one) samples the wrong glyphs (EXP-024 P3).
5. **Effects inside PutText.** Inline codes `^c`, `^a`, `^f`, `^b`, `^i`, `^r`, `^o` (`1496-1570`; also skipped in `GetTextWidth`, `1419-1433`): colour, alpha, flashing (`sin(iFlash*tmFrame)`), bold = a second quad shifted by 10 % of the cell (`1645-1658`), italic = 20 % top-edge shear (`1636-1642`). Text mode -1/0/+1 gates parsing (`dp_iTextMode`). There is **no outline or drop shadow in the engine**: a caller that wants a shadow draws the text twice [ASM, to be confirmed per caller].
6. **State and submission.** `PutText` fills the shared `_avtxCommon/_atexCommon/_acolCommon` arrays, sets blend `SRC_ALPHA, INV_SRC_ALPHA` and no depth (`1479-1483`), `GFX_REPEAT` wrap (`1474`), then calls `gfxFlushQuads()` (`Engine/Graphics/Gfx_wrapper.cpp:688`). The wrapper dispatches per backend through function pointers (`Gfx_wrapper.cpp:841` OpenGL, `:944` Vulkan, `:994` RT).
7. **Backends.** OpenGL: fixed function, `GL_MODULATE` tex env (`Gfx_wrapper_OpenGL.cpp:973-990`), no shader. Vulkan: `Engine/Graphics/Vulkan/`, two fragment modules `Textured.frag` and `TexturedAlpha.frag` (`Vulkan/SvkShaders.cpp:23-45`), four sampler bindings, push-constant colour scale, alpha-test threshold 0.5. RT: the RT branch of `PutText` builds a `CHudElementInfo` from the same arrays (`DrawPort.cpp:1664-1678`) and calls `SSRT::ProcessHudElement` (`Engine/Raytracing/SSRT.cpp:547`), which uploads rasterised geometry with `RG_RASTERIZED_GEOMETRY_STATE_BLEND_ENABLE`, SRC_ALPHA/ONE_MINUS_SRC_ALPHA and render type SWAPCHAIN (`SSRT.cpp:568-590`). RTGL1 draws it with its single rasteriser fragment shader (`Source/Shaders/RsRasterizer.frag:43`: colour * vertex colour * texture sample; optional alpha-test discard `:49`; pipeline variants keyed in `Source/RasterizerPipelines.cpp:28,56-108`).
8. **Callers.** About 20 files read `fd_pixCharHeight` and related metrics (EXP-024 P6): console line pitch (`Console.cpp:166`), menu cursor offsets, HUD, computer, credits. The metric API must stay.
9. **Generation tool.** `CFontData::Make` (`Font.cpp:135-195`) builds the table from a texture grid, tools only (EXP-024 P7). Font cell sizes and textures are game data and stay local.

[SRC] The font texture is a normal `CTextureData` that goes through the texture stock and the same sampler as any UI texture: bilinear magnification, so a bitmap font is blurry above its native size (RD-018 H3 [ASM]).

## 2. Design

### 2.1 Principle: change rasterisation, not layout

`CFontData` stays the single font object, with an optional `CFontMSDF *fd_pmsdf` (atlas texture; per glyph: plane bounds and atlas rect in float; distance range; optional kerning pairs; font design size). The generator expresses each glyph in the **legacy cell coordinate system** (start/end/advance equal to the bitmap font), so `GetTextWidth`, advances and callers do not change and layout parity holds by construction. Only quad geometry and UVs change (EXP-024 recommended the same).

### 2.2 Engine change, one place

In `PutText` (around `DrawPort.cpp:1485` and `1608-1622`): if `dp_FontData->fd_pmsdf` is set and the cvar allows it, take UVs from the glyph table instead of `pixCharX*fCorrectionU`, enlarge the quad by the SDF margin (plane bounds extend beyond the cell by half the distance range) and mark the batch with a font material flag. The bold and italic quads (`1636-1658`) keep working on the enlarged quad. Flash, alpha and colour need no change (vertex colour).

Sub-pixel placement: keep the integer `pixAdvancer` (parity with bitmap layout, UI-5 tolerance). Float placement is a later option behind a second cvar, since it changes text width by up to 1 px per glyph.

### 2.3 Per-backend integration

| Backend | Where | Change | Tier |
|---|---|---|---|
| OpenGL (fixed function) | `Gfx_wrapper_OpenGL.cpp` | No shaders in this path. Tier 1: single-channel SDF in alpha with `glAlphaFunc` (crisp, aliased edges, no MSDF corner quality), or keep bitmap. Tier 2 (optional): GL 2.0 program behind an extension check. Recommendation: OpenGL stays on bitmap or tier 1; no shader path added to the legacy GL backend in POC-88 | 1 |
| Vulkan (Classic-VK) | `Vulkan/Shaders/` (new `Msdf.frag`, compiled by `GenerateSpirv.bat` into `Compiled/*Spv.h`), `SvkShaders.cpp:23-45` (module), `SvkPipelines.cpp` (pipeline variant) | New fragment shader: `sd = median(r,g,b)`, `pxRange = range * pixel size from fwidth(uv)`, `alpha = clamp(sd*pxRange + 0.5, 0, 1)`, multiplied with vertex colour; one sampler binding. Pipeline variant chosen by the font flag on the batch | 2 |
| RT (RTGL1 rasterised 2D) | `Engine/Raytracing/SSRT.cpp:547-590` (`CHudElementInfo` gets a flag and range), RTGL1 `RsRasterizer.frag` and `RasterizerPipelines.cpp` (new state bit or specialization), `RTGL1.h:504-508` (new `RG_RASTERIZED_GEOMETRY_STATE_MSDF`) | RTGL1 change is lead-coordinated, generic, technical, may go upstream (no asset references). Alternative without an RTGL1 change: draw text through a Vulkan 2D path in RT mode, only if the existing UI compositing allows (EXP-017/018 check needed). Preferred: the RTGL1 shader variant, because it keeps HUD ordering and the swapchain render type | 2 |
| Direct3D | `Gfx_wrapper_Direct3D.cpp` | Out of scope (not a supported PC backend in Preview3) [ASM] | none |

Common to all: the screen-space range is computed from UV derivatives, so one shader is correct at every UI scale and under `dp_fTextScaling`; no resolution-dependent constants. The atlas is single-level with linear filtering and `CLAMP_TO_EDGE` (the font path sets `GFX_REPEAT` at `DrawPort.cpp:1474`; the MSDF batch must override it). Atlas padding must be at least the distance range (RD-018 ASM metric).

### 2.4 Fallback behind a cvar

- `gfx_iMsdfFonts` (persistent user, default 0 in Preview3; flipped only with owner approval): 0 = bitmap, 1 = MSDF where a sidecar exists, 2 = force MSDF (debug).
- Per font: sidecar missing, atlas load failure, shader module failure (Vulkan/RT) or wrong version gives `fd_pmsdf = NULL`, and the bitmap path runs unchanged. Per string: a glyph without an MSDF entry makes the whole string fall back (bitmap and MSDF atlases cannot be mixed in one batch).
- The sidecar lives in the opt-in asset layer (ADR-0009), found next to the font by name; it is not part of the base game files.

### 2.5 Offline generation (A3, Remaster-Toolkit / AssetCompiler)

| Option | Licence [VERIFY] | Notes |
|---|---|---|
| msdfgen (Chlumsky) | MIT | reference implementation; CLI and library; takes SVG or TTF/OTF outlines; should be deterministic for identical inputs and flags (prove with a double-run byte compare) |
| msdf-atlas-gen (Chlumsky) | MIT | atlas packing plus JSON metrics (with kerning through FreeType); fastest route to a metrics file; check bundled dependencies (FreeType under FTL or GPL, tinyxml2, artery-font-format) |
| FreeType | FTL (BSD-like) or GPLv2 | needed only for TTF/OTF input; use the FTL option; check with RD-007 |
| resvg, lyon, skia-pathops | MPL-2.0/MIT/Apache-2 | alternatives for SVG outline handling if msdfgen's SVG support is too limited |
| Own generator | ours | not recommended: stable corner colouring is non-trivial |

**Decided ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21#issuecomment-7258231329)):** the default is option (b), local vectorisation of the user's legally owned original bitmap fonts. The original typography is preserved. Derived outlines and atlases stay local and are never distributed. The OFL look-alike (c) is not pursued as the default.

The outline source is the real blocker, not the tool. [ASM] The retail fonts are bitmap atlases and no vector originals are known (EXP-024). Options in order: (a) any legally usable original vector source (none known); (b) **local reconstruction**: vectorise glyphs from the owned atlas on the user's machine, outputs never published (RD-007, ADR-0006, GATE-05); (c) a licensed look-alike font (for example an OFL one) as an opt-in alternative style; **not pursued as the default** (owner decision 2026-11-29 16:36 CET), because it changes the visible typography (RD-018 Q6). For (b), vectorising small bitmap glyphs gives blocky outlines; MSDF then reproduces the bitmap shape sharply but cannot invent detail, so a smoothing step is needed and must pass the "no altered letters" glyph QA (POC-86). Any vectoriser such as potrace is GPL [VERIFY], so use it only as an external local tool.

Output format (versioned sidecar, canonical key order): atlas image (RGB8 or RGBA8, through the existing texture path), distance range in px, em/cell scale, per glyph {codepoint, advance, start/end in cell units, plane bounds, atlas rect}, optional kerning pairs (empty in parity mode), and a source/recipe hash header for the provenance chain (ADR-0003 style). Determinism: glyph order by codepoint, fixed packer ordering, fixed float formatting, pinned tool version. CI builds a **synthetic fixture** font (generated, or an OFL font) twice and compares bytes.

Character sets: legacy 8-bit code page first (parity). Unicode is a second step: the table would be keyed by codepoint, but `CTString` is 8-bit, so UTF-8 decoding in `PutText`/`GetTextWidth`, text input and localisation all change; defer (RD-018 Q6a).

## 3. Risks

| # | Risk | Mitigation |
|---|---|---|
| R1 | Kerning and metrics parity: the bitmap font has no kerning and integer advances; another advance model changes line widths, `PutTextC/R` centring and hit boxes (UI-5) | parity mode (2.1); metrics test: `GetTextWidth` identical bitmap vs MSDF for all menu strings; kerning only behind a separate cvar |
| R2 | Look: reconstructed outlines differ from the pixel font (smoothed stairs, thin strokes); owner criterion "original typography recognisable" | A/B review at 6 resolutions; bitmap fallback; owner acceptance of the smoothing level |
| R3 | Effects: bold (second shifted quad), italic shear, flashing alpha, colour codes; shadows are caller double-draws; MSDF could offer a real outline later | keep quad-level effects; make sure bold does not thicken the edge twice; shadow stays a double draw |
| R4 | Small text: MSDF degrades below about 12-16 px em (corner artefacts, weak thin strokes); console text is 9 px at 800p (EXP-024) | MSDF only above a size threshold (per-draw screen-size test), otherwise bitmap; cvar `gfx_fMsdfMinPx`; console may stay bitmap at low resolution |
| R5 | Atlas bleeding and clipping: the enlarged quad may overlap neighbours or clip at draw-port edges (early-outs use cell bounds, `DrawPort.cpp:1503`) | padding >= range; clip tests use enlarged bounds; automated clip metric (RD-018) |
| R6 | RT: `ProcessHudElement` rewrites texture wrap on the shared `CTextureData` (`SSRT.cpp:556-560`); the RTGL1 shader change needs a shader rebuild and an extra pipeline variant | lead-coordinated RTGL1 patch; the MSDF atlas is not shared with other UI users |
| R7 | Colour space and filtering: the atlas must be sampled linearly (not sRGB-decoded), without mips or compression | mark as a data texture; flat-field check |
| R8 | Console and HUD use other draw ports with their own `SetTextScaling` (POC-109 HUD scaling) | the range comes from UV derivatives, independent of draw port; test all entry points |
| R9 | Licensing: reconstructed glyphs derive from game data; publishing atlases or metrics from them is forbidden (GATE-05) | nothing derivative in repos or CI; synthetic fixtures only; local data under `G:\sstre-tmp` |
| R10 | Linux, Steam Deck, console ports | plain GLSL 4.00-level shader, no platform dependency; Deck runtime validation when hardware exists |
| R11 | Performance: extra fragment ALU on text; expected negligible (RD-018 H5 [ASM]) | measure outside benchmark campaigns |

## 4. Test plan

GPU validation is **deferred until after the benchmark campaign** (quiet mode, GPU lock, game watchdog, ledger check before each run, per the testing policy: cheapest test that answers the question first).

**CPU only (no GPU, after the benchmark window):**
- generator unit tests with a synthetic fixture font; byte-identical double build; sidecar schema test; padding >= range test (CI);
- a CPU reference renderer (same median and smoothstep in a script) that renders sample strings at the six resolutions to images from the sidecar only, giving the sharpness metric before engine code exists;
- layout parity: `GetTextWidth` and per-glyph advances from the sidecar vs the bitmap table for the full supported character set (0 differences in parity mode).

**With GPU (deferred):**
1. **Resolutions:** the six UI resolutions of POC-87 (including 1280x800, an ultrawide and 3840x2160), UI scales 1.0, 1.5, 2.0 [ASM].
2. **Glyph sharpness metric:** on text boxes from the layout dump (`sam_iUIDebugLayout 2`), 10-90 % edge width in px and local contrast, bitmap vs MSDF. Pass if the MSDF edge width stays <= 1.5 px at all six resolutions while the bitmap edge width grows with scale (H3). This also covers the former UI-4 clause (>= 1 font texel per screen pixel or a distance-field path).
3. **A/B vs bitmap:** the same checkpoints (main menu, options, console, HUD, computer) with `gfx_iMsdfFonts` 0 and 1; pixel diff restricted to text boxes; text bounding boxes within 1 px of the layout dump; 0 missing glyphs, 0 clipped glyph quads, no neighbour sampling.
4. **Backends:** Vulkan, RT, OpenGL (tier 1 or bitmap), TFE and TSE; Linux build compiles; Steam Deck when hardware exists.
5. **Fallback:** missing or corrupt sidecar and cvar 0 give output identical to Preview3 (local screenshot hash compare, not published).
6. **Cost:** A/B frame time at 2560x1440 menu and HUD (H5: below 0.1 ms), outside campaigns, with spread.
7. **Reproducibility:** two atlas builds give identical bytes; recorded in the EXP report and the ledger.

## 5. Recommended approach and effort

Recommendation: parity-mode MSDF through the existing `PutText` path and UI compositing; optional `CFontMSDF` sidecar on `CFontData`; one shared shader formula; Vulkan fragment variant first; RT through a generic RTGL1 raster shader variant (lead-coordinated); OpenGL stays on bitmap (or SDF-alpha tier 1); bitmap fallback behind `gfx_iMsdfFonts`; msdf-atlas-gen (MIT) as the offline generator; outlines locally reconstructed from the user's owned bitmap fonts (owner decision 2026-11-29 16:36 CET; the OFL look-alike is not the default). Unicode and kerning are follow-ups.

| Step | Track | pd |
|---|---|---|
| Source and licence memo, outline decision | A3 + lead | 1 |
| Generator wrapper, sidecar format, determinism and synthetic CI fixtures | A3 | 2 |
| `CFontMSDF` loader, `PutText` branch, cvar, layout-parity tests | UI1 | 2 |
| Vulkan shader and pipeline variant | UI1 | 1 |
| RT: `CHudElementInfo` flag, RTGL1 variant | UI1 + lead | 1.5 |
| OpenGL tier 1 or decision | UI1 | 0.5 |
| Sharpness harness, A/B, EXP report, six resolutions, 3 backends x 2 games (GPU) | UI1 + E3 | 2 |

Total about 10 pd, inside the backlog range of 6-12, dominated by the outline source question and GPU validation rather than by the shader.

## 6. Open questions for the lead and owner

1. Outline source: **decided** ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21#issuecomment-7258231329)): option b, local vectorisation of the owned original bitmap fonts, original typography preserved, derived outlines and atlases local and never distributed; the OFL look-alike (c) is not the default.
2. RTGL1 shader variant accepted as a generic upstreamable change, or a Vulkan 2D text path in RT mode?
3. OpenGL: bitmap only, or SDF-alpha tier 1?
4. Minimum size below which bitmap is kept (R4); does the console stay bitmap?
5. Default of `gfx_iMsdfFonts` after validation (owner approval, ADR-0009 opt-in).
