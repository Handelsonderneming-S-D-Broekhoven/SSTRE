# Dependency inventory (supply chain)

Track SCM (POC-126), state of 2026-11-29, extended by track SEC (POC-134) on 2026-11-30 to all five repositories (`SSTRE`, `SSTRE-Engine`, `SSTRE-AssetCompiler`, `SSTRE-Manifests`, `Remaster-Toolkit`). Policy: `docs/policies/security-maintenance.md`. No game asset paths or hashes are listed here. Re-check monthly (see "Monitoring").

## 1. Covered by Dependabot

`SSTRE` and `SSTRE-Engine` have `.github/dependabot.yml` on `main`; `SSTRE-AssetCompiler`, `SSTRE-Manifests` and `Remaster-Toolkit` get it from the POC-134 branches (`sec/dependabot`). Ecosystem `github-actions` in all five, weekly (Monday), at most 3 open PRs, commit prefix `chore(deps)`, minor and patch updates grouped, major updates ungrouped (one PR each). `SSTRE-AssetCompiler` and `Remaster-Toolkit` also have the `pip` ecosystem for their `pyproject.toml` (the Toolkit uses `increase-if-necessary` because its dependencies are `>=` floors). Dependabot alerts and security updates are enabled; PRs are never auto-merged.

| Dependency | Repo | Source | Pin | Dependabot |
|---|---|---|---|---|
| `actions/checkout` | SSTRE (3 uses), SSTRE-Engine (5 uses) | GitHub Actions | commit `3d3c42e5...` (v7.0.1) | yes, github-actions |
| `actions/setup-python` | SSTRE (2), SSTRE-Engine (3) | GitHub Actions | commit `6d4fd22b...` (v7.1.0) | yes, github-actions |
| `actions/checkout`, `actions/setup-python` | SSTRE-AssetCompiler, SSTRE-Manifests, Remaster-Toolkit | GitHub Actions | same commits | yes, with the POC-134 branches |
| `github/codeql-action` (init, analyze) | all five, with the POC-134 CodeQL branches | GitHub Actions | commit `6f2ac81f...` (v4.39.0) | yes, github-actions |
| `numpy`, `pillow` (extra `image`, `test`) | SSTRE-AssetCompiler `pyproject.toml` | PyPI, exact pins | `numpy==2.2.6`, `pillow==12.3.0` | yes, pip (mirror the pins in the workflow when they change) |
| `jsonschema` (extra `test`) | SSTRE-AssetCompiler | PyPI, floor | `>=4.18` | yes, pip |
| `numpy`, `Pillow` (core) | Remaster-Toolkit `pyproject.toml` | PyPI, floors | `>=1.24`, `>=10` | yes, pip |
| `pytest`, `jsonschema` (extra `test`) | Remaster-Toolkit | PyPI, floors | `>=7`, `>=4.18` | yes, pip |
| `torch`, `spandrel`, `safetensors` (extra `sr`); `diffusers`, `transformers`, `accelerate` (extra `diffusion`); `lpips`, `DISTS_pytorch` (extra `metrics`) | Remaster-Toolkit, optional GPU extras, never installed by CI | PyPI, floors | see `pyproject.toml` | yes, pip. Updates of these are reviewed with a GPU bench, and model files load only weights-only or as safetensors |

## 2. Python packages installed inline by CI (no manifest)

Installed by `pip install` steps in workflows (SSTRE `docs-and-schemas.yml`; `sstre-checks.yml` in the other four repositories). Where there is no requirements file or pyproject, the `pip` ecosystem cannot see them. Pinned exactly in the workflows. Test-job pins in `SSTRE-AssetCompiler` and `Remaster-Toolkit` (`numpy==2.2.6`, `Pillow`/`pillow==12.3.0`, `pytest==8.4.2`) duplicate manifest pins and must change together with them.

| Package | Pin | Dependabot | Monitoring |
|---|---|---|---|
| `jsonschema` | 4.26.0 | no | monthly manual check |
| `reuse` | 5.0.2 | no | monthly manual check |
| `pytest` (AssetCompiler, Toolkit CI) | 8.4.2 | no | monthly manual check |
| Python runtime (setup-python) | 3.12 | no | monthly manual check |

Runner image `ubuntu-24.04` is pinned by label (not covered; check when GitHub announces image changes).

If a `requirements*.txt` is ever added for these, add a `pip` ecosystem entry.

## 3. Not present (no manifest, so no ecosystem configured)

No Dockerfile, `package.json`, `requirements*.txt`, `.gitmodules`, `vcpkg.json` or CMake FetchContent/ExternalProject in any of the five repos at `origin/main`; `pyproject.toml` exists only in `SSTRE-AssetCompiler` and `Remaster-Toolkit`. Dependabot has no CMake/FetchContent ecosystem (only `vcpkg`, which is not used).

## 4. Upstream pins (`SSTRE-Engine/upstream.lock.json`, schema in SSTRE `schemas/`)

Not supported by Dependabot (a custom JSON lock of git commits). Applied as patch series.

| Name | Role | Repository | Pinned commit | License |
|---|---|---|---|---|
| classic-vk | primary | tx00100xt/SeriousSamClassic-VK | `510d36f9...` (branch hint main) | GPL-2.0-only |
| serious-engine-rt | secondary | sultim-t/Serious-Engine-RT | `0e7f223c...` | GPL-2.0-only |
| rtgl1 | dependency | sultim-t/RayTracedGL1 | `b1eb3d8c...` (tag hint v1.1.0) | MIT |

## 5. Vendored and toolchain native dependencies (documented in `SSTRE-Engine` `THIRD_PARTY_NOTICES.md` and `docs/sstre/build-*.md`)

| Item | Version | Where | Dependabot | Monitoring |
|---|---|---|---|---|
| Zstandard single-file decompressor (RTGL1 patch 0003) | 1.5.7 | `patches/rtgl1` | no | monthly: zstd release notes and CVEs |
| RTGL1 | v1.1.0 (+1 local shader fix) | `upstream.lock.json` | no | monthly: upstream commits, ADR-0011 |
| Vulkan SDK (glslc/shaderc, glslang) | 1.4.363.0 (shaderc v2026.4) | build host, build docs | no | monthly: LunarG release notes |
| WinFlexBison (bison 3.8.2, flex 2.6.4) | 2.5.25 | build host | no | monthly |
| Ninja | 1.13.2 | build host | no | monthly |
| Linux build packages (SDL2 2.0.20, libvulkan 1.3.204.1, libvorbis 1.3.7, zlib 1.2.11, gcc 11.4.0, cmake 3.22.1) | as listed | Ubuntu 22.04 packages | no | distro security notices |

## Monitoring of unsupported dependencies

Backlog item POC-126 carries a monthly manual task: for each row in sections 2, 4 and 5, check upstream releases, security advisories published for the project, and license changes; record the result in `G:\sstre-tmp\status\SCM.md` and open a public issue or backlog row if action is needed. Security-relevant findings are handled by the lead through the confidential channel, not in public issues.
