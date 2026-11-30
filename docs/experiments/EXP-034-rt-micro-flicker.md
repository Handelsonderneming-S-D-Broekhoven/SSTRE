# EXP-034: RT micro-flicker in interiors, and a deterministic input test hook (RDF-025, M0.1 LIGHT6)

Status: research result 2026-11-30 (complete for this stage). Follow-up of EXP-033 (static camera). Owner decision DEC-20261130-01.

## Question
The owner sees very small, brief brightness flickers in TSE interiors, possibly also elsewhere. No level or
movement trigger is known. Where do frame-to-frame brightness changes come from? Candidates are the weapon
animation, lighting and shadows, exposure, temporal reconstruction and the capture itself. EXP-033 could not
measure motion because scripted controls never reach the player.

## Test hook (engine `m01/testhook`) [SRC]
- `GameMP/TestHook.{h,cpp}` for TFE and TSE, plus call sites in `GameMP/Game.cpp`, all inside
  `#ifdef SSTRE_TEST_HOOKS`. The define is set only by the test build flag: MSBuild `/p:SstreTestHooks=true`
  (an `ItemDefinitionGroup` in the Game project) or CMake `-DSSTRE_TEST_HOOKS=ON` (default OFF). Without the flag,
  the hook code, its cvars and its strings are absent from the binary.
- Runtime switch `tst_bInputHook` (default 0, not persistent). `tst_strInputScript` and `tst_strInputLog` are paths
  relative to the game root: no drive, no `..`, no leading separator.
- Input is a local JSON-lines script, read and fully validated before anything is applied. Operations:
  `wait`, `turn` (yaw/pitch deg/s), `move` (forward/strafe/up as a fraction of the normal speed),
  `button` (whitelist: fire, reload, use, walk, weapon_next, weapon_prev, jump, crouch), `mark`, `pause`
  (local pause, real seconds) and `stop`. Unknown keys and out-of-range values abort the script.
- The script runs on the game clock. Rotation enters as axis input after `CGame::GameHandleTimer` has restored the
  per-player control state, so the player accumulates it the way it accumulates mouse look. At every tick the
  injected total equals the integral of the scripted rate. While a script runs, real axes and button actions of the
  local player are ignored, so the owner's input cannot interfere.
- Output is a local JSON-lines log: `start`, `cmd`, `mark`, `error` and `done` lines, each with game time, wall
  clock, player position and heading. Changing it needs only a rebuilt Game DLL; Engine.dll is not touched.
- No sockets, no listener, no network, no new permissions. A future MCP adapter would only have to write the script
  and read the log; the contract is described in REG's notes. MCP is not implemented.
- Commits: 58847ad1 (hook), 2c999cdf (the log also reports the view heading; see Validation).

## Method [EXP]
- Runtime 0.1.0-preview4 RT (engine `m01/preview4` 78e93eb2, RTGL1 `ae157d8`). For hook runs only the Game DLL
  is replaced by a test-flag build of `m01/testhook`. 1600x900 windowed with the shipped launcher defaults
  (VSync 1, bloom 1, exposure mode 2, no upscaler), RTX 4070. Persisted cvars are reset before every run.
- Frame sampling: the client area is copied with BitBlt at about 55-70 captures/s. For each capture the sampler
  computes linear luma of the frame (HUD and probe column masked), of a 4x4 grid, and of the weapon-free upper
  half. It also records a subsample hash, so a capture of a frame that was already captured is recognised as a
  duplicate. Optionally it reads the EXP-033 exposure probe.
- Metrics, computed on distinct frames only, per script segment (marks from the hook log): frame-to-frame
  log2 step (p95/p99/max); a high-pass against a +-3-frame rolling median; micro-flicker events (a frame deviating
  by more than 0.01/0.02/0.05 EV that returns within 1-2 frames) per second, with their amplitude and the number
  of grid cells deviating with them (global versus local); and exposure from the probe.
- Probe validity: in the first batch the probe's black reference read 30-42 instead of 0 whenever a torch with
  bloom passed behind the probe column, and those frames decoded as false exposure swings of up to 3.5 EV. Such
  samples are now rejected.
- Motion script (41 s): 5 s still, 20 deg/s turn right for 6 s, 3 s hold, 20 deg/s turn left for 6 s, 3 s hold,
  strafe right then left at 0.2 speed (2 s each), 3 s hold, 4 s fire, 4 s hold. Cases: TSE 2_1 Ziggurrat m3
  (torch-lit interior); TFE 03 Tomb of Ramses m8 (interior); TFE 06 Oasis m2 (exterior). Each with the weapon shown
  and hidden. TSE 2_1 additionally with fixed exposure (mode 1), with the barrier fix (EXP-033), with FSR 2 quality
  (the only switchable temporal upscaler; DLSS is not available in this build) and with a 10 s pause.

## Validation of the hook [EXP]
- Deterministic replay: two runs of the motion script on TSE 2_1 logged identical marks. Positions were exact to
  4 decimals and headings agreed within 0.0002 deg at all 11 marks.
- Hook off is not a regression: the static TSE 2_1 case gives the same metrics with the shipped Game DLL, with the
  release-config DLL of the branch and with the hook DLL with `tst_bInputHook=0`. Frame step p95 was
  0.003-0.004 EV in all three, with no events. Pause, fire and the end-of-script release of all controls work.
  A script with an unknown key is rejected with an `error` line before anything is applied.
- Release exclusion: the Release|x64 Game DLLs built without the flag at 2c999cdf contain none of the hook cvar
  names, log keys or marker strings, and their compile command has no `SSTRE_TEST_HOOKS`. They have exactly the
  size of the shipped Preview4 DLLs. The flag build contains all of them. The local evidence file lists the checks.
- The body heading logged in the first batch was about half the commanded turn. In `Player.es` ApplyAction a
  standing player turns its viewpoint, heading included, and the heading moves into the body only while it
  translates. The command was applied in full; the log showed only the body part [SRC]. Disabling input prescan
  changed nothing, so the turn itself is correct. Since 2c999cdf the log also reports `view_h` (body plus viewpoint
  heading). In the game, a 45 deg/s turn for 2 s logs `view_h` 89.9999 deg from 180 (exactly 90 deg) while the body
  heading shows 45 deg.

## Results [EXP]
Weapon-free upper half, distinct frames; steps are log2 luma per frame.
| Scene / segment | Step p95 | Events >= 0.01 / >= 0.05 EV per s | Exposure (probe) |
|---|---|---|---|
| TSE 2_1 still / holds | 0.001-0.005 | 0 / 0 | +2 EV clamp, p2p 0.000 |
| TSE 2_1 turning (5 runs) | 0.020-0.021 (content) | 0-0.34 / 0-0.17, not repeated between replays | clamp, p2p 0.000 |
| TFE 03 still | 0.001 | 0 / 0 | clamp |
| TFE 03 turning | 0.021-0.025 (content) | 0 / 0 | clamp, p2p 0.000 |
| TFE 03 first 0.5 s after motion stops | 0.012-0.015 | 0 / 0 | clamp, p2p 0.000 |
| TSE 1_2 m2 / 3_1 m2 holds (3 runs) | 0.008-0.014 (settle) | 0 / 0 | clamp, p2p 0.000 |
| TSE 1_2 m2 / 3_1 m2 turning | 0.012-0.019 (content) | 0-1.36 / 0-0.17 | clamp, p2p <= 0.049 |
| TFE 06 exterior, all segments | <= 0.006 | 0 / 0 | EV 1.89, p2p <= 0.025 |
| Fire (all scenes, weapon shown or hidden) | up to 2.5 EV | muzzle flash | unchanged |

1. **No exposure flicker.** In both interiors the exposure stays at the +2 EV clamp through turning, strafing and
   firing. In the exterior it moves by at most 0.025 EV while turning. The EXP-033 conclusion carries over to
   motion, and the barrier fix changes nothing measurable (TSE 2_1, fix variant).
2. **Temporal reconstruction settle, a reproducible "breathing" after movement.** After any motion stops, the
   weapon-free image of a dim interior settles darker within about 1.5-2 s, and the per-frame jitter decays with it,
   from 0.010-0.017 to 0.0001-0.0013 EV rms per frame. Measured as the mean of the first 0.4 s of a hold minus the mean
   2.4-2.9 s later, over all three holds per run:
   - TSE 1_2 m2: +0.64 to +0.91 EV.
   - TSE 3_1 m2: +0.49 to +0.58 EV (two replays agree within 0.02 EV).
   - TFE 03 m8: +0.50 to +0.56 EV. The same view right after strafing back is 0.5 EV brighter than its converged value.
   - TSE 2_1 m3: +0.09 to +0.18 EV in every variant (two replays, weapon hidden, mode 1, barrier fix, FSR).
   - TFE 06 m2, sunlit exterior: -0.003 to +0.002 EV, i.e. none.
   The effect is identical with the weapon hidden, with FSR on, with the barrier fix and with fixed exposure (the probe
   stays constant). It comes from the image before exposure: RTGL1's A-SVGF temporal accumulation, whose diffuse
   history grows up to 256 frames and is reset by the antilag gradients when the view changes
   (`CmSVGFTemporalAccumulation.comp`) [SRC]. With a short history the image is noisier and biased brighter in
   these dim, legacy-light-lit interiors. Which lighting term carries the bias (direct many-light sampling or
   indirect) is not isolated.
3. **Brief events are rare and not reproducible.** Single-frame deviations of 0.01-0.08 EV occur 0-0.34 times per
   second while turning in TSE 2_1, and up to 1.36 per second in TSE 3_1 (rarely above 0.05 EV). Identical replays do not
   show them at the same moment. They involve 4-10 of the
   16 grid cells, so they are spatially broad. They do not occur when still or holding, nor in TFE 03 or TFE 06.
   They are compatible with denoiser noise on disocclusion; capture timing is excluded (see 4).
4. **Capture artifacts excluded.** Duplicate captures of one presented frame reproduce every region value exactly
   (maximum difference 0 in all runs). During a 10 s pause the image is stable (step p95 0.004 EV, no events).
5. **The weapon is not a cause apart from firing.** Hiding the weapon changes neither the settle nor the events.
   The whole-frame idle sway reported in EXP-033 is excluded by the weapon-free region.

## Not covered / invalid
- TSE 1_2 and 3_1 runs from the level start (no marker) were invalid: game time never advanced (the hook timeline
  stayed at 0.3 s for 44 s), because the start of those levels holds the game in the NETRICSA screen. This also happens
  with the shipped Game DLL and with the hook compiled in but off, so it is not a hook defect. Both levels were measured
  from player marker 2 instead.
- One NVIDIA GPU. The capture rate is below the presentation rate in TFE (about 70 captures/s), so single-frame
  events can be missed there.

## Proposal
- No Preview4.1 code change: no exposure, barrier or viewmodel fix is indicated by the measurements.
- If the owner's flicker is the post-motion breathing, it belongs to the denoiser's temporal behaviour. A follow-up
  in RTGL1 would test history-length/antilag tuning or a bias check of the sampling at short history, measured with
  the hook (TSE 1_2 m2 and TFE 03 m8 are the clearest repros). That is a renderer-quality item, not a regression.
- Owner question: does the flicker show while moving or right after stopping (fits finding 2), or also with the
  camera completely still (no evidence for that)?
- Keep the test hook on `m01/testhook` as a development tool. REG can reuse the script and log contract.
