# RD-020: Dedicated server: functionality audit, modernization and compatibility

| Field | Value |
|---|---|
| Dossier | RD-020 |
| Author | Track DSRV, 2026-11-29 |
| Date | 2026-11-29 |
| Status | **Draft.** Source reading and diffing only. **Nothing in this dossier was built, started or tested in this track**: a quiet-mode GPU benchmark (track E3) held the machine, so no build, server process, client, container or download was run. Earlier runs by other tracks are cited as [EXP] with their dossier. |
| Origin | Owner [issue #64](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64), work package POC-124 ([backlog](../backlog.md)). A standing parallel track; **not** a Preview3 or M1 gate. |
| Related | [EXP-001](../experiments/EXP-001-classic-vk-build.md) (first Linux dedicated smoke), [EXP-010](../experiments/EXP-010-patch-tooling.md) (POC-32 master-server switch), [EXP-017](../experiments/EXP-017-engine-integration.md) §R4, [RD-006](./RD-006-platforms.md), [RD-008](./RD-008-testing-release.md), [RD-012](./RD-012-input-local-multiplayer.md), [RD-015](./RD-015-steam-deck-pre-hardware-testing.md) (container rules), [testing policy](../policies/testing-policy.md) |

## 1. Question and scope

1. Which dedicated-server targets exist, how are they built, started, configured, administered and deployed?
2. Can the SSTRE patch series build and run **headless** for TFE and TSE? (Source-level judgement now, tested later.)
3. Is the client/server protocol unchanged by SSTRE? Do the rendering, RT, HD-asset and UI patches add server-side dependencies?
4. What must be fixed or modernized, in what order, and which fixes can go upstream (EXT)?
5. How do we validate it locally, in stages, without exposing a listener?

Out of scope: implementing fixes, public hosting, master-server reinstatement, anti-cheat, new gameplay.

Evidence labels: **[SRC]** read in source (file:line), **[DOC]** published or repo document, **[EXP]** observed in an earlier track (cited), **[ASM]** inference or assumption. File paths below are relative to `SamTFE/Sources/` unless noted; `SamTSE/Sources/` has the same layout. Line numbers are for the Preview3 engine integration at `m01/integration` `68e9385d`.

## 2. Evidence base

| ID | Source | Revision |
|---|---|---|
| S1 | Preview3 engine integration (`m01/integration`) | `68e9385d` (375 commits) |
| S2 | Upstream Classic-VK, the base of the series | `510d36f9` (`upstream.lock.json`) |
| S3 | SSTRE-Engine `origin/main` patch series `patches/classic-vk` | `4279a0e5`, 64 patches |
| S4 | Pristine upstream clones (read-only), used only for the version-number comparison | local clones of Croteam 1.10, Classic, SE-RT |
| S5 | Prior runs: EXP-001, EXP-010 POC-32, EXP-017 R4 | see those dossiers |

S1 descends from S2, so SSTRE-versus-upstream was separated with `git diff 510d36f9 68e9385d -- <path>`, limited to the paths named below. Result: **`DedicatedServer/DedicatedServer.cpp` is byte-identical to upstream in both games** (`git diff --stat` shows only `DedicatedServer.rc`, the `winres.h` change of patch 0006). The TFE and TSE copies of `DedicatedServer.cpp` are also identical to each other (`diff` empty).

## 3. Inventory

### 3.1 Targets and source [SRC]

| Item | Where | Notes |
|---|---|---|
| Executable source | `DedicatedServer/DedicatedServer.cpp` (564 lines), `StdAfx.h/.cpp`, `.rc`, `.vcxproj` | One file. TFE and TSE identical; game differences via `FIRST_ENCOUNTER` (`DedicatedServer.cpp:36-44`: default level and game ID `serioussam` vs `serioussamse`; `StdAfx.h` includes `Entities/*` or `EntitiesMP/*`). |
| Windows build | `DedicatedServer/DedicatedServer.vcxproj`, in `SamTFE.sln` (`:86`) with `Release|x64` `ActiveCfg` and `Build.0` (`:331-332`) | Toolset v140 in the project; SSTRE builds with a newer toolset through the E1/VS-E scripts [DOC EXP-001]. Preprocessor `SE1_VULKAN;FIRST_ENCOUNTER;PLATFORM_WIN32;...` (`:275`). `SE1_RAYTRACING` is derived in `Engine/Graphics/GfxLibrary.h:57-62` (Vulkan, MSVC, x64), so the server and `Engine.dll` agree. |
| Linux build | `CMakeLists.txt:1575-1582` `option(BUILD_DEDICATED_SERVER ... TRUE)`, links the engine library and `ParseEntities`; `:1702-1709` output name `DedicatedServer` (local install) or `<game>-ded`; install rules `:1727-1813` | A FIXME above the option notes the engine is built once per game; the server links the same shared engine library. |
| Launcher | `run_server.sh` (repo root) | Zenity menu; runs `cd SamT?E/Bin; ./DedicatedServer DefaultCoop`; edits `Scripts/Dedicated/DefaultCoop/init.ini` with `nano`. Interactive only. |
| Packaging | `appimage/`, `debian/`, `flatpak/`, `man/` directories (upstream) | Not reviewed in this track [ASM: they ship the server binary where the option is on]. |

### 3.2 Dependencies [SRC]

| Platform | Build-time | Run-time | Evidence |
|---|---|---|---|
| Linux | CMake, a C++ toolchain, SDL2 (`find_package(SDL2 REQUIRED)`, `CMakeLists.txt:51`), zlib (`:60`), **Vulkan headers/loader** (`USE_SYSTEM_VULKAN` default ON, `find_package(Vulkan REQUIRED)`, `:14,83-88`), nasm for the asm paths, libvorbis/libogg | `libSDL2`, `libvulkan1`, zlib, ogg/vorbis, xxhash | `CMakeLists.txt:1510-1531`; harness package list [EXP] `G:\sstre-tmp\cvk\dockerctx` and EXP-001 §4. The Vulkan **loader** is needed at run time because the engine library links it, even though a headless server never creates a device. |
| Windows x64 | MSBuild, Windows SDK, Vulkan SDK (`vulkan-1.lib`), RTGL1 SDK headers and import lib (`$(RTGL1_SDK_PATH)`), win_flex/win_bison | `Engine.dll`, `Game.dll` (or `GameMP`), `Entities.dll`, `Shaders.dll`, ogg/vorbis/amp11 DLLs, **`vulkan-1.dll`** (static import), `RayTracedGL1.dll` is delay-loaded and is **not** loaded by the server (see §6) | `Engine/Engine.vcxproj:365-370` (Release x64: `vulkan-1.lib;RayTracedGL1.lib;delayimp.lib`, `DelayLoadDLLs` only `RayTracedGL1.dll`); the same `vulkan-1.lib` import is in upstream (`:189,246,306,365`). |

The server loads the **game library** at run time: Windows `DedicatedServer.cpp:87-113` (`LoadLibraryA` of `Game[MP].dll`, then `GAME_Create`); Linux `:54-85` (`CDynamicLoader`, `GAME_Create`). That library is the same one the client uses, so it carries console, LCD, HUD and menu-adjacent code (see §6).

### 3.3 Startup, configuration, rounds, admin, logging [SRC]

- **Invocation** `DedicatedServer <configname> [<modname>]` (`:260-267`); any other argument count prints usage and exits 0. Config directory `Scripts\Dedicated\<configname>\` (`:279`). `_bDedicatedServer = TRUE` is set at `:258`.
- **Boot order** (`SubMain` `:485-552`): `Init` (SDL timer init only on Linux `:272-276`, engine init `:290/:292`, translations `:298-316`, `con_bNoWarnings=1`, symbol declarations `:322-331`, game library + `Initialize` `:334`, version var, signal handlers `:340-347`, optional mod script) -> `Scripts\Dedicated_startup.ini` (`:498`) -> `<config>\init.ini` (`:500`) -> `RoundBegin` (`:502`) -> main loop `:505-545` -> `StopGame` + `End` (`:547-549`).
- **Cvars owned by the server** (`:322-331`): `ded_iMaxFPS` (100), `ded_strLevel`, `ded_tmTimeout` (default -1, `:34`), `ded_bRestartWhenEmpty` (TRUE), commands `Quit()`, `Restart()`, `NextMap()`, `sam_strFirstLevel`, `sam_strIntroLevel`, `sam_strGameName`. Gameplay cvars come from `init.ini` (`net_iPort`, `gam_iStartMode`, `gam_ctMaxPlayers`, `gam_bWaitAllPlayers`, `gam_iCredits`, `gam_bWeaponsStay`, `gam_iStartDifficulty`, `gam_iTimeLimit`, `gam_iFragLimit`, `gam_strSessionName`, `ser_bWaitFirstPlayer`) [SRC `Scripts/Dedicated/DefaultCoop/init.ini`, `DefaultFragmatch/init.ini`].
- **Map rotation** is script driven, not a list: `RoundBegin` (`:376-419`) looks for `<config>\<N>_begin.ini` (`:380-381`); if missing it wraps to round 1 (`:396-398`); the script sets `ded_strLevel`, then `StartGame`. `RoundEnd` (`:431-437`) runs `<N>_end.ini` and increments the round. Shipped configs: TFE `DefaultCoop`, `DefaultFragmatch`, `DefaultScorematch`, `DemoCoop` (3 rounds); TSE `DefaultCoop`, `DefaultFragmatchSE`, `DefaultScorematchSE` [SRC `Scripts/Dedicated/`]. A finished level waits `ded_tmTimeout` seconds, then starts the next round (`:510-526`). When all players leave after having been present, the server restarts the round if `ded_bRestartWhenEmpty` (`:451-473,528-539`). Until the first player joins the game is paused (`:467-473`).
- **Game start** `StartGame` (`:225-238`): provider string `"TCP/IP Server"`, no local players, `NewGame`.
- **Admin** is the stock remote console: the in-game command `Admin("...")` (`Engine/Network/Network.cpp:456-462`) sends `MSG_ADMIN_COMMAND` with `net_strAdminPassword` in clear; the server executes any shell command if the password matches (`Engine/Network/Server.cpp:1582-1612`). An empty password disables it (`:1587-1593`). A second path accepts UDP `rcmd` datagrams (§7). Kick/ban: `KickClient`, `KickByName` (`Network.cpp:753-754`), `ser_strIPMask`, `ser_strNameMask`, `ser_bInverseBanning` (`:833-835`), MOTD `ser_strMOTD`; passwords `net_strConnectPassword`, `net_strVIPPassword`, `net_strObserverPassword` (`:799-805`); slot limits `net_iMaxClients`, `net_iVIPReserve`, `net_iMaxObservers`.
- **Logging**: the log file name is `Dedicated_<config>` (`:286`); every `CPrintF` is also mirrored to stdout when `_bDedicatedServer` (`Engine/Base/Console.cpp:210-215`). Sync diagnostics: `ser_bReportSyncOK/Bad/Late/Early`, `ser_iKickOnSyncBad`, `net_bReportCRC`, `net_bReportTraffic` (`Network.cpp:782-788,809,821`). Where the file lands on disk was not verified in this track [ASM: next to the game data; EXP-001 located it with `find`].
- **Shutdown**: Ctrl+C / `SIGINT`, `SIGHUP`, `SIGQUIT`, `SIGTERM` set `_bRunning = FALSE` (`:174-179,343-347`); Windows `HandlerRoutine` does the same for Ctrl+C/Break/Close/Logoff/Shutdown (`:159-171`); the loop then calls `_pGame->StopGame()` and `End()` (`:547-549`). Level loading is interruptible: the progress hook throws "User break!" when `_bRunning` is false (`:184-192`).
- **Deployment today**: copy the game data and `Bin`, run `run_server.sh` or the binary directly. No service unit, no container, no health probe in the source. SSTRE has a local Docker smoke harness (not shipped) [EXP-001, EXP-010, EXP-017].

## 4. What SSTRE changed that touches the server (S3 against S2)

From `git diff 510d36f9 68e9385d` on the server-relevant paths and a path scan of the 64 patches (`DedicatedServer|Engine/Network|GameAgent|Entities|CMakeLists|Engine.cpp|Game.cpp|Sound|Model.cpp|Texture.cpp|Graphics.cpp`):

| Patch(es) | Change | Server relevance |
|---|---|---|
| 0006 | `winres.h` for `DedicatedServer.rc` | build only |
| **0007** | `SSTRE_MASTER_SERVER` switch (default OFF): no master DNS, no heartbeat, no internet list; LAN status queries and direct-IP unchanged | **Positive** for network safety; verified on Linux [EXP-010, EXP-017 R4]. CMake default OFF; MSVC defaults to 0 through the source fallback. |
| 0008, 0009 | `FilterBitmap` row-buffer overflow fix; `tex_iNormalSize` up to 12 and oversize log (`Graphics/Texture.cpp:201`) | Run in the server whenever textures load. 0008 is a safety fix. |
| 0011 | GAT_RT hooks ported to Classic-VK: `Model.cpp:1763-1764` (`RT_FixModelNormals` on every model load), `Network.cpp:1573` (`NotifyGameStoppedSafe_RayTracing`), `Texture.cpp` RT branches | Executes on the server (see F5, F6). |
| 0013 | RT entity hooks: `Entities/Player.es:3262-3281`, `PlayerWeapons.es:866,900`, `Common/HUD.cpp:1088` (TSE: `EntitiesMP/Player.es:3778,3789`) | **In the simulation tick** (F2). |
| 0018 | demo-finish fix in `GameMP/Game.cpp` (`StopGame`, `GameMainLoop`) | Only when a demo is playing or `dem_strPostExec` is set; no effect on a normal server. |
| 0019 | Linux: build with `SE1_RAYTRACING=0` | Linux server has no RT code path; stubs in `Engine/Graphics/Gfx_RayTracing.cpp:29-41`. |
| 0042 | UI: `con_fTextScale`, console scale | client only, extra persistent cvar in `GameMP/Game.cpp:43,1320`. |
| 0043 | viewmodel FOV | `Engine.cpp:126-148` (`GetViewmodelFOV`) called from rendering only; new cvar `gfx_iViewmodelFOVMode` (`Engine.cpp:981`). |
| 0046 | demo checkpoints in `Network.cpp:1986-2019` | guarded by `ga_bDemoPlay`; no effect on a live server. |
| rest | RT layer: `Engine/Raytracing/*` (26 files), `Graphics/Gfx_RayTracing.cpp`, `RenderModel*`, `Render.cpp`, `DrawPort*`, menu, `SeriousSam/*` | compiled into the engine library (below), executed only for GAT_RT. |

RTGL1 patches (series `patches/rtgl1`) concern the renderer library; the server does not load RTGL1 (F4).

## 5. Judgement: can the SSTRE patches build and operate headless? [SRC] / [ASM], untested at S1

| Target | Judgement | Basis |
|---|---|---|
| **Linux x64, TFE and TSE** | **Likely yes** (build, start, load levels, serve LAN). The series already builds the Linux engine with `SE1_RAYTRACING=0` (patch 0019). Headless start was observed on an earlier revision: TFE `01_Hatshepsut`, TSE `1_0_InTheLastEpisode` reached "ALL OK: Dedicated server is now running!" in Docker without GPU or sound, and later with `--network none` [EXP-001; EXP-017 R4 at `7b8d0e1f`]. Revisions since added RT, UI, fog, exposure and viewmodel commits (S1 is 40+ commits later); the server-side effect of those is argued in §6-7 but **not re-run**. | `DedicatedServer.cpp` unchanged; `Engine/Graphics/Adapter.cpp:142` returns before any display enumeration; sound is skipped on Unix (`Sound/SoundLibrary.cpp:1058-1063`). |
| **Windows x64, TFE and TSE** | **Probably builds and starts, with caveats.** The solution contains the project with an x64 Release config. The engine DLL is the RT-enabled build, but a server never initialises a graphics API (`Adapter.cpp:142`, so RTGL1 is not probed: the only callers of `RTGL1_IsAvailable` are `Adapter.cpp:77` and `Gfx_RayTracing.cpp:101`, both behind GPU adapter enumeration). Caveats: static `vulkan-1.dll` import (F3), Windows audio initialisation is not guarded by `_bDedicatedServer` the way Unix is (F7). No `DedicatedServer.exe` is present in the integration `Bin` listing (`SamTFE/Bin`), so the target has **not** been built in S1 [SRC listing]; EXP-002 records the target was dropped from an earlier SE-RT TFE build because it needed `EntitiesMP` [EXP-002 line 126], a different tree. | `Engine.vcxproj:365-370`; `SamTFE.sln:331-332`. |
| **macOS, FreeBSD, ARM** | Out of scope; the CMake option exists upstream. | `CMakeLists.txt:1640-1695` |

Unknown until run: whether the 40+ later commits keep the Linux start clean (F2 `ASSERT` behaviour in a Debug build), Windows start on a host without `vulkan-1.dll`, and the memory and CPU profile (no number exists in any dossier).

## 6. Dependency audit: does SSTRE add graphics, RT, asset or UI dependencies to the server?

| # | Finding | Evidence | Severity | Server impact |
|---|---|---|---|---|
| F1 | The RT sources (`Gfx_RayTracing.cpp`, `Raytracing/RTGL1Loader.cpp`, `Models/RTModelNormalsFix.cpp`) are in `ENGINE_SRCS` unconditionally, in both Vulkan and non-Vulkan branches. With `SE1_RAYTRACING=0` they compile to stubs. | `CMakeLists.txt:1234-1237,1418-1421`; `Gfx_RayTracing.cpp:29-41` | Info | None at run time on Linux. On Windows x64 the full RT layer is part of `Engine.dll` and `InitShellVariables_RayTracing` runs in `CGfxLibrary::Init` after the `_bDedicatedServer` early return of `InitAPIs` (`Graphics/GfxLibrary.cpp:1407-1409`), so the `srt_*` cvars are declared in the server (harmless; `Gfx_RayTracing.cpp:90-93`). |
| F2 | **RT-specific calls inside the player simulation tick**, which every machine (server and clients) runs for every player: `ApplyAction` calls `_pShell->SetINDEX("srt_bFlashlightEnable", ...)` each tick (`Entities/Player.es:3269,3280`; TSE `EntitiesMP/Player.es:3778,3789`), and under `GAT_RT` calls `CPlayerAnimator::BodyRemoveItem()` (`Player.es:3272-3275`; `PlayerAnimator.es:1403-1408`, which also calls `SyncWeapon()`). (a) On the Linux build `srt_bFlashlightEnable` is **never declared** (the stub `InitShellVariables_RayTracing` is empty), and `CShell::SetINDEX` hits `ASSERT(FALSE)` for an unknown symbol (`Base/Shell.cpp:722-731`): a no-op in Release, an assertion every tick per player in a Debug build [SRC]. (b) `BodyRemoveItem` runs only on RT clients, so entity attachment state is client-API dependent [SRC]; whether it can desynchronise a mixed RT/raster session is **unproven** [ASM]: the sync checksum covers placements, actions and player entity fields chosen by `ChecksumForSync` (`SessionState.cpp:767-811`), and attachments are not obviously in it. | as cited | **Medium (multiplayer semantics)** | Server itself is `GAT_NONE`, so (b) does not run on it; (a) is a Debug-build or log-noise issue. The open question is client-side parity (see §8 M2). |
| F3 | The Windows engine imports `vulkan-1.dll` statically, so `DedicatedServer.exe` cannot start on a host without a Vulkan loader, although it never uses Vulkan. Upstream has the same import. | `Engine.vcxproj:189,246,306,365` (only `RayTracedGL1.dll` is delay-loaded, `:370`) | Medium | Blocks GPU-less Windows hosts and Windows containers [ASM]. Linux needs `libvulkan1` at run time [EXP harness]. |
| F4 | RTGL1 is **not** loaded by the server: `RTGL1_IsAvailable` is reached only through adapter enumeration (`Adapter.cpp:77`) and `InitDriver_RayTracing` (`Gfx_RayTracing.cpp:101`), both skipped for a dedicated server. The delay-load means `RayTracedGL1.dll` need not be present beside the server. | as cited; `RTGL1Loader.cpp:38-60` | Good | Confirms no RT runtime dependency. [ASM until a start without the DLL is run.] |
| F5 | `RT_FixModelNormals(this)` runs at the end of **every** model load with no API or dedicated-server guard. It recomputes normals into the model data (vector allocations per model). | `Engine/Models/Model.cpp:1763-1764`; `RTModelNormalsFix.cpp` (no `_bDedicatedServer` or API reference found by grep) | Low-Medium | Extra load time and memory on a server that never renders; no gameplay effect [ASM: normals are not used by physics or collision]. Wasteful for 16-player servers that restart rounds. |
| F6 | The game library initialises the LCD/loading UI on the server: `CGame::InitInternal` calls `LCDInit()` (`GameMP/Game.cpp:1383`), which loads three UI textures (`GameMP/LCDDrawing.cpp:34-36`). It also loads common controls (`Game.cpp:1375-1378`). Only the persistent-symbol load/save is skipped for the server (`Game.cpp:1361-1364,1414-1417`). | as cited | Low | The server needs game data files for these (a data dependency, not a code one). If the HD layer is mounted on the server these textures could load at HD size, then be reduced by the mip logic, which is wasted memory [ASM]. |
| F7 | Audio: the Unix path returns early for a dedicated server (`SoundLibrary.cpp:1058-1063,1118-1121,1288-1294`); the Windows path does not. Windows runs `CSoundDecoder::InitPlugins()`, enumerates `waveOut` devices (`:1076-1084`) and `SndPostFunc` (`:441-452`) calls `SetFormat` when any `snd_*` cvar is set from a script. `snd_iFormat` defaults to 3 (`:86`). `SndPostFunc`'s `SetFormat` has no Windows dedicated guard (`:1287-1308`). | as cited | Low-Medium | A Windows server may open an audio device if a script touches `snd_*`; harmless but undesirable on a service account or a container without audio [ASM]. |
| F8 | `Dedicated_startup.ini` sets `tex_iNormalSize=1` etc. "to take almost no memory", but the engine clamps `tex_iNormalSize` to 5..12 (`Graphics/Texture.cpp:201`, widened to 12 by patch 0009), so the intended reduction is partly inert [SRC]. | `Scripts/Dedicated_startup.ini:3-13`; `Texture.cpp:201` | Low | Resource use: unknown until measured. |
| F9 | The SSTRE data layers do not reach the server by themselves: SSTRE adds only `SSTRE/RT/WorldTuning.txt` and `SSTRE/Menu/*.cfg` to the data tree (`SamTFE/SSTRE/`), read by RT code (`Raytracing/CustomInfoTuning.cpp:390-397`) and menus. The loader is called from RT code only (`CustomInfo.cpp:167`). HD/enhanced textures are separate asset layers (ADR-0009). | cited | Good | The server does not need SSTRE data files. Textures are excluded from the multiplayer CRC (see §7), so a server may run original data while clients use enhanced textures [SRC `Data/NoCRC.lst`]. |
| F10 | Server-visible new cvars from SSTRE: `gfx_iViewmodelFOVMode`, `con_fTextScale`, `dem_strCheckpoints`, `dem_fCheckpointHold`, `ctl_bFlashlight`, and the `srt_*` family (Windows). None is read by the server loop. | `Engine.cpp:981`; `GameMP/Game.cpp:1320`; `Network.cpp:764-766`; `Player.es:685` | Info | A `*_startup.ini` that sets a graphics cvar the server lacks (Linux `srt_*`) yields a console error, not a crash [ASM]. |

Conclusion for §6: **no SSTRE patch makes the server load RTGL1, a graphics device or HD assets**. The Windows build adds a (dormant) RT layer to `Engine.dll`; the Linux build does not.

## 7. Protocol and gameplay-sync compatibility audit

| Aspect | Finding | Evidence |
|---|---|---|
| Handshake version | `_SE_BUILD_MAJOR 10000`, `_SE_BUILD_MINOR 10`, extra `""`, **identical** in S1, S2, Croteam 1.10, Classic and Serious-Engine-RT, and in TFE and TSE. SSTRE did not change `CurrentVersion.h` (empty diff). The server rejects a client unless both numbers match. | `Engine/CurrentVersion.h:17-19`; `Network/Server.cpp:879-887`; client sends the tag and numbers at `SessionState.cpp:319`. A pre-tag client is treated as 109.1 (`Server.cpp:871-876`) and rejected. |
| Message set and sizes | `Network/NetworkMessage.h` and `Network/*` are **unchanged** by SSTRE except `Network.cpp` (demo checkpoints and the RT notification, §4). Max message 2048 B (`NetworkMessage.h:117`), UDP block 1400 B (`CPacket.h:29`), 16 computers / 16 players (`CommunicationInterface.h:39`, `Network.h:30`). | `git diff --stat` on `Engine/Network` |
| Session state | `SESSIONSTATEVERSION_CURRENT = WITHBULLETTIME (2)`; version tag in saved state (`SessionState.cpp:47-49,1752`). Unchanged. | cited |
| Data CRC | After connect the client sends `MSG_REQ_CRCLIST`, receives a file list, returns a CRC; the server disconnects with "Wrong CRC check." on mismatch (`SessionState.cpp:392-405`; `Server.cpp:1545-1568`). `Data/NoCRC.lst` excludes `*.dll *.wav *.des *.txt *.fnt *.tex *.lst *.tbn *.ogg *.mp3`. **Textures and audio are not CRC-checked; models, worlds, entity classes and anything else the level loads are.** | cited |
| Sync checksum | Every client periodically sends a sync check (`MSG_SYNCCHECK`); mismatches are logged, can pause or kick (`Server.cpp:1391-1432`; `ser_iKickOnSyncBad`). The checksum is built in `CSessionState::ChecksumForSync` (`SessionState.cpp:767-811`). | cited |
| Player controls | `CPlayerAction` and the control-state size are untouched; the flashlight is a local button bound to a shell variable (`Player.es:417,685`), not an extra action bit. The Flashlight control injection (TSE `GameMP/Controls.cpp`, commit `7eeed884`) edits only the local control profile. | `git diff` of `Player.es` |
| Master server | Off by compile-time switch (0007). | §4 |

**Compatibility judgement [SRC, untested]:**

1. SSTRE client <-> SSTRE server: handshake and message formats unchanged; expected to connect for both games.
2. SSTRE client <-> upstream Classic-VK server and vice versa: handshake numbers equal; **data CRC** must match, which holds while models/worlds/classes are unmodified. [ASM: Classic-VK's gameplay code was not diffed against Croteam 1.10 in this track, so cross-fork sync is unverified.]
3. SSTRE <-> original Croteam 1.10 or the Steam originals (Steam "Serious Sam Classic" ships the same 1.10 numbering [ASM]): the handshake numbers match; the Steam binaries differ in compiler and may differ in floating-point behaviour, which matters for lockstep sync [ASM]. Needs a run to know.
4. Mixed rendering APIs (an RT client with a raster client on one server) share the simulation; F2(b) is the only SSTRE code that makes simulation-side state API dependent.
5. **Future SSTRE content changes that break the CRC rule** and need a policy before they ship: geometry enhancement (RD-013, M3) if it replaces models or brushes; any modified `.wld`, `.mdl`, or entity class. Enhanced textures and audio do not.

## 8. Security and maintenance: hardening candidates (read-only review, no exploit attempted)

| # | Candidate | Evidence | Note |
|---|---|---|---|
| H1 | A network-facing input path: a possible memory-safety defect was found by source reading. **Details withheld** pending private disclosure to upstream (owner question 4); kept in local track records only. | (location withheld) | Highest priority hardening candidate. Upstream-applicable; reported privately to the maintainers first (EXT policy). |
| H2 | Admin password in clear, compared with `!=` (non-constant time), no throttling, no logging of source for the TCP-path failures beyond the client name; the UDP path accepts spoofable source addresses. | `Server.cpp:1582-1612`; `Network.cpp:2067` | Mitigate by default-off admin (already empty), loopback-only operation, and an allow-list or rate limit. |
| H3 | `_bRunning` is a plain `BOOL` written from signal handlers (`DedicatedServer.cpp:25,175-179`): not `volatile sig_atomic_t`; the loader hook and main loop read it. No `SIGPIPE` handling, no `SIGUSR1` reload. | cited | Cheap fix, upstream-applicable. |
| H4 | `StartGame` return value is ignored (`:410,424`), so a missing or broken level prints "ALL OK: Dedicated server is now running!" (`:415`) while `gm_bGameOn` is false; the loop then only calls `GameInactive()` at up to `ded_iMaxFPS` (`:475-479`) and never exits. Headless supervisors cannot detect the failure. | cited | Highest functional fix; upstream-applicable. |
| H5 | GameAgent LAN query responder: a small UDP request elicits a ~450 B reply [EXP-010 line 128], so an amplification/reflection vector exists if the port is reachable from untrusted networks; every query is also logged with attacker-controlled text (`GameAgent.cpp:640-660`). The GameAgent socket binds `0.0.0.0` on `net_iPort+1` regardless of `net_strLocalHost` (`GameAgent.cpp:377-381`), whereas the game port honours `net_strLocalHost` (`CommunicationInterface.cpp:359-366,402`). | cited | Containment by network namespace or firewall; a bind-address option and query rate limit are candidates. |
| H6 | Network reads are bounds-checked (`NetworkMessage.cpp:179-190` returns zeros on over-read; strings stop at the message size `:205-220`), which is good. `ASSERT(FALSE)` on over-read is Debug only. | cited | Fuzzing the receive path under sanitizers is the right follow-up (see V-matrix). |
| H7 | Shipped scripts reference `ded_tmTimeOut` (capital O) while the symbol is `ded_tmTimeout` (`Scripts/Dedicated/*/N_end.ini:1` versus `DedicatedServer.cpp:325`). [ASM: shell identifiers are case sensitive, so the announcement line would print a shell error; not run.] | cited | Trivial script fix. |
| H8 | `ded_tmTimeout` defaults to -1 (`:34`): a config that omits it restarts the next round immediately. Linux loading hook prints one line per 0.1 s to stdout (`:206-209`), which floods supervisor logs. `InitializeGame` can print a NULL `%s` when the loader error is NULL (`:79-80`). | cited | Maintenance polish. |
| H9 | Unattended-operation gaps: no structured exit codes (usage exits 0, `Init` failure returns -1), no readiness or health signal, no log rotation, no `--config-dir` or cvar override on the command line, state under the game directory. | `DedicatedServer.cpp:260-267,489-492` | See plan. |

## 9. Intentional incompatibilities (to document, not to remove)

| ID | Incompatibility | Reason |
|---|---|---|
| I1 | No master-server registration or internet server list in SSTRE builds; LAN and direct-IP only. | POC-32: no outbound contact by default (EXP-001 incident). Rebuild with `-DSSTRE_MASTER_SERVER=ON` for the upstream behaviour. |
| I2 | Mixed RT/raster sessions are allowed but the SSTRE client changes only presentation; any simulation-side difference found in F2(b) must be fixed, not accepted. | Multiplayer semantics are preserved by policy. |
| I3 | Enhanced textures differ between machines by design; they are CRC-exempt. Decided (D2, [owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64#issuecomment-7258230894)): the original gameplay and collision geometry and the integrity checks are preserved, and enhanced visual geometry (M3) goes into a separate render-only asset layer, coordinated with M3 and the AssetCompiler. The CRC and security checks are never weakened for compatibility. | RD-013, CRC rule above. |
| I4 | Splitscreen/local-multiplayer work (RD-012) and the UI changes do not alter the network layer. | scope |

## 10. Prioritized modernization plan

Value = how much it unblocks or protects (H/M/L). Effort in person-days at the §1 backlog scale. Risk = chance of regression. "EXT" = suitable for an upstream contribution (see the upstream-contributions register; pure upstream code, no SSTRE behaviour).

| Pri | ID | Fix | Value | Effort | Risk | EXT? |
|---|---|---|---|---|---|---|
| 1 | DS-1 | Check `StartGame`/`NewGame` result in `RoundBegin`/`ForceNextMap`; on failure log, print a real error and exit non-zero (H4). Add distinct exit codes (usage, init, level, signal). | H | 0.5 | Low | Yes |
| 2 | DS-2 | Input hardening for H1 (details withheld until disclosed); make `_bRunning` `volatile sig_atomic_t`, ignore `SIGPIPE` (H3); optional constant-time compare and rate limit (H2). | H | 1-2 | Low | Yes (report H1 privately first) |
| 3 | DS-3 | Headless dependency removal: guard `RT_FixModelNormals` and `LCDInit` for `_bDedicatedServer` (F5, F6); declare `srt_bFlashlightEnable` or guard the `SetINDEX` calls when RT is not compiled (F2a); extend the Unix audio guard to Windows (F7). | M | 1-2 | Low-Med | Partly: LCD/audio guards yes; the RT items are SSTRE-only |
| 4 | DS-4 | Windows: delay-load `vulkan-1.dll` (or probe) so `DedicatedServer.exe` starts without a Vulkan loader (F3); Linux: evaluate `USE_SYSTEM_VULKAN=OFF` for a dedicated-only configuration or `dlopen`. | M | 1-2 | Med | Yes for the linker change |
| 5 | DS-5 | Multiplayer parity review of SSTRE simulation-side code: remove or make state-neutral the RT-only `BodyRemoveItem` call; prove with a mixed RT/raster session (F2b). | H | 1 + run | Med | No (SSTRE) |
| 6 | DS-6 | Reproducible, network-isolated container for the Linux server (§12) plus a headless smoke script that is part of the integration gate. | H | 1-2 | Low | No |
| 7 | DS-7 | Operability: `--config-dir`, cvar override flags (`+cvar value`), `--log-level`, structured one-line readiness message, quieter loading hook, log path option, graceful drain (stop accepting, finish round or save) on `SIGTERM`. | M | 2-3 | Low-Med | Yes (opt-in flags) |
| 8 | DS-8 | Bind controls: GameAgent bind address follows `net_strLocalHost`; query reply rate limit; log truncation (H5). | M | 1 | Low | Yes |
| 9 | DS-9 | Script fixes (`ded_tmTimeOut`, default `ded_tmTimeout`, per-edition sample configs with a 3-level rotation, TSE fragmatch/scorematch names) (H7, H8). | L | 0.5 | Low | Yes |
| 10 | DS-10 | Resource policy: measure, then decide whether server texture/shadow cvars (`Dedicated_startup.ini`) need different clamps (F8); optionally skip texture loading for models on a headless server. | M | 2 + run | Med | Maybe |
| 11 | DS-11 | Fuzz the receive path (`CNetworkMessage`, GameAgent, CRC list) under ASan/UBSan in the container; regression corpus in the repository without game data. | M | 2-3 | Low | Findings upstream |
| 12 | DS-12 | CI: build both targets headless (Linux in the container; Windows x64 target) on every engine change; Windows service wrapper documentation. | M | 1-2 | Low | No |

Top five by value/effort: DS-1, DS-2, DS-3, DS-4, DS-5.

## 11. Staged local validation matrix

Owner decisions that bound this matrix ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64#issuecomment-7258230894)): D1, the server targets Windows, Linux and Docker, with all original multiplayer modes where applicable (the maps and configs in V0-V13 are therefore run on all three, and per mode, as far as each applies). D3, compatibility with original clients is a goal as long as it does not materially impede modernization (V8). D4, loopback or isolated testing only (V10 and the isolation rules below); public test servers are a later phase and need separate authorization.

Rules: [testing policy](../policies/testing-policy.md): cheapest test that answers a written question; check the run ledger first; record each run (stage `research` or `dev` until the Preview3 candidate); network isolated (loopback, a private container network with no published ports, or `--network none`); no public listener; game data mounted read-only from the local install (never in an image, never in published docs); GPU lock **not** needed for the server (no GPU), but the E3 quiet-mode rule applies to any timing run. Game watchdog (lead rule 1c) in every client harness.

| Stage | Question | Method | Pass | Notes |
|---|---|---|---|---|
| V0 | Does the server build for TFE and TSE on Linux x64 and Windows x64 at the current integration head? | Linux: container build; Windows: MSBuild target `DedicatedServer` | binaries exist, no RT symbols required (Linux), no warnings promoted | Needs a build; first run after E3. Reuse candidates: EXP-001/EXP-017 builds are older revisions (not reusable). |
| V1 | Startup and clean exit (per game) | start with `DefaultCoop`, wait for the ready line, send SIGTERM / Ctrl+C | ready line, exit code 0, no crash, no orphan port | Linux container first, then Windows. |
| V2 | Failure paths | missing level, broken `init.ini`, wrong game data | non-zero exit with a clear message (DS-1); today expected to print "ALL OK" falsely (H4) | Characterises the current behaviour before fixing. |
| V3 | Client connect, same revision | SSTRE client (raster and RT) to loopback server; both games | session joins, CRC OK, sync OK for 5 min, no `SYNCBAD` | Needs a GPU for the client: **GPU lock and quiet mode**, window watchdog. |
| V4 | Representative maps | TFE: `01_Hatshepsut` (first campaign level), `02_SandCanyon`; TSE: `1_0_InTheLastEpisode`, `1_1_Palenque`; deathmatch: one TFE and one TSE deathmatch level | level loads headless, round completes or times out, no errors in the log | Coop and deathmatch configs. Map names are allowed in docs; no per-asset tables. |
| V5 | Map change and rotation | 3-round `N_begin/N_end` config, force `NextMap()`, finish a level (`ded_tmTimeout` small) | next level loads, players kept, round counter wraps | Checks `RoundBegin` wrap and `ForceNextMap`. |
| V6 | Disconnect and reconnect | drop client, rejoin same session; rejoin after round change | rejoin works; `ded_bRestartWhenEmpty` behaviour as documented | |
| V7 | Mixed-API sync (F2b) | one RT client plus one raster client, coop, 5 min with weapon changes and flashlight | `ser_bReportSyncBad` count 0, no kick | Highest-value test for multiplayer semantics. |
| V8 | Cross-version compatibility | SSTRE client to a pristine upstream Classic-VK server and the reverse; if available a Steam-original client | document connect, CRC and sync result per pair | Needs an upstream build (container). Original-binary pair: goal confirmed by the owner (D3, Q3), on an isolated network; significant trade-offs against modernization are documented and escalated. |
| V9 | Stability and resources | 60 min soak, 4 then 16 simulated players (bot or recorded client), `ded_iMaxFPS` 100 and 30; sample CPU, RSS, handles, log size at 10 s | no growth trend, no crash, CPU and RSS recorded | Quiet mode: only after E3; this is a CPU measurement. |
| V10 | Network isolation proof | `--network none` and an internal network with no published ports; capture `ss`/strace | 0 non-loopback connects, 0 DNS, no heartbeat | Repeats the EXP-017 R4 method on the current revision. |
| V11 | Windows headless host | start `DedicatedServer.exe` without `vulkan-1.dll` and without `RayTracedGL1.dll`; check audio devices opened | starts, or the exact import failure recorded (F3, F4, F7) | In a throw-away VM or sandbox. |
| V12 | Hardening | fuzz the network receive paths and GameAgent queries with ASan | no overflow after DS-2; H1 confirmed or refuted before DS-2 | Container only, loopback. |
| V13 | Graceful shutdown under load | SIGTERM with clients connected, during level load, and during a round change | clean exit within a time limit, client sees a disconnect message | |

Coverage statement for this track: **executed: none; reused: none (earlier runs are at other revisions); deferred: V0-V13; skipped: none.** Candidate reuse per the ledger: re-check `runs.jsonl` for a dedicated-server run at the same revision, config and code path before each stage; none was found at S1 (a search of the ledger for the dedicated-server runs returned nothing).

## 12. Optional reproducible container (plan, not built)

- Base: the pinned Ubuntu image already used by the Linux build harness (digest-pinned, as in EXP-001), plus run-time libraries only (`libsdl2-2.0-0`, `libvorbisfile3`, `libogg0`, `libvulkan1`, `zlib1g`, `libxxhash0`); a separate build stage for the compile with the build package list; multi-stage so the final image carries no compiler.
- No game data in the image or the repository. The data is a read-only bind mount of the owner's local install; the server config directory is a second mount.
- Run flags: `--network none` for isolated start tests; for client tests an **internal** Docker network (`docker network create --internal`) with **no `-p` mappings**, the client reaching the server over the internal network or the host loopback through a proxy that binds `127.0.0.1` only. Never `--network host`, never a published port, never a master-server cvar other than the compiled-off default.
- Hardening flags: `--read-only` root with a tmpfs for logs and saves, `--cap-drop ALL`, `--security-opt no-new-privileges`, `--pids-limit`, `--memory` and `--cpus` caps (these also give V9 its resource limits), non-root user.
- Reproducibility: pin the base digest, record `dpkg -l`, build from a `git archive` of a named revision, compare output hashes across two builds (the EXP-001 S9 method).
- Cost: image build is a download and a build, so it waits for the benchmark and for the usual docker authorisation (owner decision 2026-11-29: RD-015 `docker build` authorised with no internet exposure).

## 13. Owner questions (decided)

All five questions were answered on 2026-11-29 16:36 CET ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64#issuecomment-7258230894)):

1. **Scope of "supported"**: **decided (D1).** Windows, Linux and Docker, with all original multiplayer modes where applicable. DS-12 (CI) and DS-7 (operability) are therefore required.
2. **Geometry and the CRC rule (I3)**: **decided (D2).** The original gameplay and collision geometry and the integrity checks are preserved. Enhanced visual geometry lives in a separate render-only asset layer, coordinated with M3 and the AssetCompiler. The CRC and security checks are never weakened for compatibility.
3. **Original-binary compatibility**: **decided (D3).** Aim for compatibility with original clients as long as it does not materially impede modernization. Significant trade-offs are documented and escalated.
4. **Upstream security reporting**: **decided by the owner; handled under a private coordinated-disclosure procedure.**
5. **Public hosting**: **decided (D4).** Loopback or isolated testing is confirmed. Public test servers are a later phase and need separate authorization (including the master-server question).

## 14. Limits of this dossier

Source reading only; no build, start, client or container run. Line numbers refer to `68e9385d` and may drift. Windows build state and the memory/CPU profile are unknown. The Classic-VK versus original-Croteam gameplay-code difference was not diffed. Packaging files (`appimage`, `debian`, `flatpak`) were not reviewed. No game asset paths, file hashes or texture names are recorded here (GATE-05); level names and engine source identifiers are used only.
