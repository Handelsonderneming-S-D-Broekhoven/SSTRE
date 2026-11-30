# Plan: reproducible builds and release provenance (POC-135)

| Field | Value |
|---|---|
| Status | **Draft plan.** Planning only; no build or determinism run was made for this document. |
| Origin | Owner [issue #83](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/83), 2026-11-30 |
| Timing | Planning now. Implementation in stage M1. **Not a Preview4.1 blocker** and not a new release gate. |
| Coordination | LIC (POC-132; the licensing audit is on its own branch and not yet merged here), [RD-015](../research/RD-015-steam-deck-pre-hardware-testing.md) (container build), [dependency inventory](../supply-chain/dependency-inventory.md) (POC-126), POC-121 (release criteria) |
| Related | [RD-004](../research/RD-004-reproducibility.md) (asset-build determinism), [notices policy](../policies/notices-policy.md), [ADR-0008](../adr/0008-engine-patch-distribution.md), schemas `build-provenance`, `build-manifest`, `engine-upstream-lock` in `schemas/` |

Asset distribution stays **not authorized**. This plan covers the engine, tools and packaging metadata only; no game asset, hash or path appears in any published provenance record.

## 1. Goal

Anyone with the public sources, the pinned inputs and the documented environment can rebuild the engine binaries and can check, from published records, what a given preview or release was built from. Where bit-for-bit identity is not achievable, the differences are known, listed and explained.

## 2. What is pinned

| Input | Today | Plan |
|---|---|---|
| Upstream sources | `upstream.lock.json` in SSTRE-Engine pins classic-vk, serious-engine-rt and RTGL1 to full commit ids with SWHIDs; patches are applied from `patches/<series>` | keep as the single source of truth; the build refuses a mismatch between the lock file and the checked-out revision |
| SSTRE-Engine revision | a commit on `main` | release builds come from an annotated tag; the tag commit is recorded |
| Compiler and linker | whatever the build machine has | exact versions (MSVC toolset and Windows SDK for Windows; compiler and glibc base for Linux) recorded and, for Linux, fixed by a pinned container image |
| Build tools and libraries | Vulkan SDK and shader toolchain, WinFlexBison, zstd, CMake, Ninja | exact versions in a toolchain manifest, covered by the monthly check in the dependency inventory |
| Container (Linux, RD-015) | `docker build` authorized with no internet exposure | base image pinned by digest; package versions pinned or taken from a dated snapshot; no network at build time after the dependency fetch step |
| CI actions | pinned by commit | unchanged (Dependabot) |

Changes to any pin go through review. Dependabot and upstream intake ([upstream-intake.md](upstream-intake.md)) never change a pin without it.

## 3. Recorded build metadata

Each preview or release build writes a manifest next to the artefacts. The existing `build-provenance` schema is the starting point; extend it rather than adding a second format. It records:

- SSTRE and SSTRE-Engine commits and tag, the lock-file digest, the patch series list and count;
- toolchain and tool versions, container image digest, build host class (no host names, user names or local paths);
- build time as `SOURCE_DATE_EPOCH` of the tagged commit, not the wall clock;
- build options, preset and configuration names;
- per-artefact SHA-256 checksums of the distributable engine files, and the checksum of the manifest itself;
- identifiers of the SBOM (section 4) and the notices bundle (section 5).

The manifest contains no asset paths or asset hashes (GATE-05). Where a preview folder also holds the owner's game data, the manifest covers only SSTRE-built files.

## 4. SBOM

- Generate an SPDX SBOM per release from the REUSE metadata plus the pinned lock file and toolchain manifest.
- The LIC audit (finding F2) reports that the REUSE metadata attributes every patch to the SSTRE holder and omits third-party holders and licences found inside the patch files. Before an SBOM is published, the patch-level attribution from LIC (per-patch origin analysis, upstream holders) is merged into it, so that SBOM and notices agree.
- Python tool dependencies are listed with the licences from package metadata; native dependencies (RTGL1, zstd, audio libraries, Vulkan headers) come from the dependency inventory.
- CI checks the SBOM for validity only. It is not a legal clearance.

## 5. Licence texts and notices in packages

A distributable package (not the current owner-internal previews, which are not distributed) must contain: `LICENSES/` with the texts for every licence in the SBOM; `THIRD_PARTY_NOTICES.md` as corrected by LIC; the corresponding-source information the GPL requires (public repositories, tag, patch series and lock file, plus a written offer if required); and the build manifest. The packaging script gets a verification step, like the savegame folder check of POC-130, that fails the build if any of these is missing. Whether and how a bundle may be distributed stays gated by the licensing decision (RD-007, POC-132) and by the owner.

## 6. Bit-for-bit assessment

All expectations are [ASM] until measured.

| Area | Expectation | Known obstacles |
|---|---|---|
| Linux engine in the pinned container | achievable | embedded timestamps (`__DATE__`, `__TIME__`), absolute paths in debug info (use `-ffile-prefix-map`), archive member order and mtimes, parallel link order |
| Windows engine with MSVC | partial | PE timestamp and debug-directory id (mitigate with `/Brepro`), PDB paths, linker incremental state, `__DATE__` and `__TIME__`; the toolset must be identical |
| Generated shaders (SPIR-V) | likely identical with the same toolchain | compiler version drift; tools that embed paths |
| Generated sources (Bison, Flex) | identical with the same tool version | version drift; line directives with absolute paths |
| Packaging (zip or installer) | achievable with sorted entries, fixed mtimes and fixed compression settings | installer tools that embed timestamps |
| Asset outputs (AI-assisted) | **not promised** | GPU, driver and library variation, see RD-004; recorded by recipe and seed, not by bit identity |

Method (M1): build the same tag twice in clean environments, once on the same host class and once on another; compare file by file with a tool that explains differences (for example diffoscope); record every difference. A difference is an **exception** only when it has a cause, a reason it cannot be removed and a note that it does not affect function. The result is a table in the release notes and an experiment report. Signatures applied after the build are outside the comparison; the unsigned input is compared.

Exceptions are expected first for the Windows binaries.

## 7. Work breakdown

| Step | When | Output |
|---|---|---|
| 1. Plan reviewed with LIC and the RD-015 container work | now | agreed scope, no open conflict on SBOM and notices |
| 2. Toolchain manifest and extended provenance schema | early M1 | schema change with examples, checked by `validate_repo.py` |
| 3. Pinned Linux build image, deterministic flags | M1 | container recipe; two-build comparison report |
| 4. Windows reproducibility measurement | M1 | table of differences and mitigations |
| 5. SBOM and notices generation, package verification step | M1, before the POC-121 criteria are agreed | CI-checked artefacts, packaging check |
| 6. Release checklist entry | with POC-121 | provenance and checksum items in the criteria; not a separate gate unless the owner decides so |

## 8. Open questions

1. Tag signing: is a signing key available and who holds it (owner decision; identity rules apply)?
2. Is a Windows reproducibility target required for the public stable release, or only the Linux build?
3. Where are checksums and manifests published, given that binary distribution is not yet authorized?
