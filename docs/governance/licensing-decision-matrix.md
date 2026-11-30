# Licensing decision matrix and IP governance proposal

| Field | Value |
|---|---|
| Status | **Proposal. Nothing in this document is in force.** Every licence change, additional licence offer and contributor-agreement option below needs **explicit owner approval and legal review** before adoption (backlog GATE-06). Not legal advice. |
| Date | 2026-11-30 |
| Track | LIC, backlog POC-132 (owner directive, issue #78) |
| Binding today | [ADR-0006](../adr/0006-licensing-boundaries.md) (repository licences, DCO, copyright holder), [ADR-0008](../adr/0008-engine-patch-distribution.md), [notices policy](../policies/notices-policy.md), GATE-05 |
| Evidence | [licensing audit](licensing-audit.md), [patch provenance register](patch-provenance-register.md), [RD-007](../research/RD-007-licensing.md) |

## 1. Constraints applied to every option

1. **Strong copyleft first** for original project software, while keeping upstream compatibility and future relicensing options where the rights can be shown.
2. **Never GPLv3-only or AGPLv3-only on a GPLv2-only combined work.** The engine and everything compiled or linked into it stay compatible with `GPL-2.0-only`.
3. **No revocation.** A licence that has been granted (including the MIT grant on three published RTGL1 shader files) stays granted. Options only *add* licences.
4. **No commercial-use restriction.** Every option is a free-software or free-culture licence.
5. **No relicensing of upstream material, no history rewrite.** Upstream notices stay verbatim (ADR-0006 rule 3).
6. **Rights must be shown before they are offered.** An additional licence is offered only for material the owner demonstrably controls. Today every commit is authored by the owner's account, mostly with AI assistance; the extent of copyright in AI-assisted output is open (audit Q-L2), so an additional offer is a permission "to the extent the owner holds rights", never a warranty.

## 2. Per-component recommendation

"Today" is the binding state. "Recommended" adds an alternative offer; the material stays available under the "Today" licence in every case.

| Component | Today (SPDX) | Recommended expression | Why | Preconditions | Approval |
|---|---|---|---|---|---|
| SSTRE umbrella: scripts, CI, schemas | `GPL-3.0-only` | keep `GPL-3.0-only` | independent GPLv3 tooling; owner controls all of it | — | none (no change) |
| SSTRE umbrella: original documentation | `GPL-3.0-only` | `GPL-3.0-only OR CC-BY-SA-4.0` | CC BY-SA is the natural copyleft for prose and is one-way compatible with GPLv3, so the dual offer loses nothing | exclude quoted third-party excerpts (EULA clauses, FAQ quotes, licence texts) by `REUSE.toml` path rules or inline notes | owner + legal |
| SSTRE umbrella: `schemas/` | `GPL-3.0-only` | keep; optional `GPL-3.0-only OR CC0-1.0` only when a non-GPLv3 consumer must embed a schema file (audit F15) | interface specifications; implementing them copies nothing today | a concrete need | owner |
| SSTRE-Engine: hunks in upstream and ported files (O-up, O-port, P) | `GPL-2.0-only` | keep `GPL-2.0-only` | the hunks only exist as part of GPL-2.0-only files; an extra offer would not change what anyone can do with the file (audit Q-L8) | — | none |
| SSTRE-Engine: new SSTRE engine files (O-new: `RTGL1Loader`, `CustomInfoTuning`, SSTRE tuning data) | `GPL-2.0-only` | `GPL-2.0-or-later` | lets SSTRE reuse its own engine-side code in GPLv3 tools later, and stays compatible with the GPL-2.0-only engine | line-origin check per file ([register](patch-provenance-register.md)); no ported text; legal view on separability (Q-L8) | owner + legal |
| SSTRE-Engine: `tools/sstre_patches.py` and tests | `GPL-2.0-only` | `GPL-2.0-or-later` | standalone Python tool that contains no engine code; `-or-later` lets the umbrella reuse it | confirm no third-party code inside | owner |
| SSTRE-Engine: `docs/sstre/` | `GPL-2.0-only` | `GPL-2.0-or-later OR CC-BY-SA-4.0` | prose; same reasoning as umbrella docs | exclude upstream excerpts | owner + legal |
| SSTRE RTGL1 additions: new files | `GPL-2.0-only` (0002, 0005) / `MIT` (0008, 0010, as published) | default `GPL-2.0-or-later`; per file, add `MIT` (`GPL-2.0-or-later OR MIT`) only when EXT prepares an upstream submission to RTGL1 | RTGL1 is MIT; an MIT offer is needed for upstream acceptance, but copyleft stays the default | owner approval per contribution (upstream contribution policy §2 "licensing") | owner per file |
| SSTRE RTGL1 additions: hunks in existing MIT files | not stated (audit F4, Q-L3) | `MIT` | avoids mixed-licence files inside an MIT project and keeps every hunk upstreamable; the RTGL1 library built from the series is GPL-2.0-only as a whole anyway because of the GPL files it contains | owner decision; then state it in SSTRE-Engine `THIRD_PARTY_NOTICES.md` and the series README | owner |
| Vendored, backported, ported and generated material | upstream licences | unchanged | not ours | — | — |
| SSTRE-AssetCompiler | `GPL-3.0-only` | keep `GPL-3.0-only`; optional §14 proxy statement (below) | independent tool; must stay free of engine code (ADR-0006 rule 2) | — | owner (proxy: owner + legal) |
| Remaster-Toolkit | `GPL-3.0-only` | keep `GPL-3.0-only`; optional §14 proxy statement | independent tool; Apache-2.0 dependencies need GPLv3 | — | owner (proxy: owner + legal) |
| Future independent network services (only if written from scratch, with no engine code) | — | `AGPL-3.0-only` (or `-or-later` with proxy) | copyleft that also covers network use; compatible with GPLv3 tools through GPLv3/AGPLv3 §13 | no GPL-2.0-only code inside | owner + legal at creation |
| Dedicated server (RD-020, POC-124) | `GPL-2.0-only` (engine-derived) | keep `GPL-2.0-only`; **AGPL is not possible** | it is the engine; AGPLv3 is incompatible with GPLv2-only | — | none |
| SSTRE-Manifests | `CC0-1.0` facts / `CC-BY-SA-4.0` creative | keep | data, not code; already decided | — | none |
| Synthetic test fixtures | repository licence | `CC0-1.0` exception (notices policy §2) | fixtures should be reusable by any tool | owner approval (already listed as pending) | owner |
| Project name, logo, branding | not licensed | not licensed by any code licence; a short trademark/branding note (§5) | code licences grant no trademark rights | trademark review (RD-007 Q12) | owner + legal |

**GPLv3 §14 proxy (optional).** Instead of moving the GPLv3-only repositories to "or later", the owner can name itself as the proxy that may accept future GPL versions (GPLv3 §14). This keeps control with the owner, adds a future-version path without a contributor agreement, and is not a relicensing. It needs owner approval and legal review of the wording.

## 3. Assessment of alternative licence offers (directive item 3)

### 3.1 GPL-2.0-or-later for eligible engine-side additions

- **Allowed:** yes, for material the owner controls. GPL-2.0-or-later combines with the GPL-2.0-only engine under version 2, so the combined work is unaffected.
- **Eligible:** only new, stand-alone SSTRE files with no substantial upstream text ([register](patch-provenance-register.md) "candidate" rows): classic-vk `RTGL1Loader` (0012, 0022), `CustomInfoTuning.cpp` (0028, 0029, subject to the check noted in the register), SSTRE tuning data (0028, 0031, 0032, 0035, 0039), rtgl1 `Ktx2Reader`, its generator and tests (0002, 0005), and SSTRE-Engine `tools/`.
- **Not eligible:** ported code (P), migrated upstream data (DATA-mig), vendored, backported and generated material, and SSTRE hunks inside upstream files (they cannot be used without the GPL-2.0-only file).
- **Mechanics:** a reviewed patch that changes the SPDX line of the eligible files from `GPL-2.0-only` to `GPL-2.0-or-later` (no history rewrite; the older published versions stay `GPL-2.0-only`); `LICENSES/GPL-2.0-or-later.txt`; `REUSE.toml` and register updated.
- **Benefit:** moderate. It matters only if SSTRE wants to reuse these files in GPLv3 tools, or if a future GPL version is needed.

### 3.2 RTGL1: upstream compatibility versus copyleft

The pinned RayTracedGL1 is MIT. SSTRE's RTGL1 work is currently split: two new files `GPL-2.0-only`, three new shader files MIT, and hunks in MIT files without a stated licence. Recommendation: hunks in MIT files are MIT (a factual statement once the owner confirms it), new files default to `GPL-2.0-or-later`, and a file gets an additional MIT offer when it is submitted upstream. This keeps copyleft by default without blocking upstream contributions.

### 3.3 GPLv3 for independent tools

Already the case (AssetCompiler, Toolkit, umbrella). `-only` remains the owner's decision of 2026-11-27. Future flexibility comes from (a) the owner being the sole rights holder today, (b) the §14 proxy option, and (c) contributor terms (§4).

### 3.4 AGPLv3 for independent network services

No such service exists today. The dedicated-server work (RD-020) is engine-derived and stays `GPL-2.0-only`. If a stand-alone service is written later (for example an update-manifest service for POC-120 or a server-list service), `AGPL-3.0-only` is the recommended licence, provided it contains no GPL-2.0-only code and talks to the engine only over a network protocol.

### 3.5 CC BY-SA 4.0 for original documentation

Recommended as an additional offer (`GPL-3.0-only OR CC-BY-SA-4.0` in the umbrella; `GPL-2.0-or-later OR CC-BY-SA-4.0` in the engine docs). The docs quote short third-party excerpts that are not SSTRE's to license; they must be excluded or marked. Research dossiers that reproduce upstream code excerpts stay under their current licence.

## 4. Contributor terms (directive item 4)

### 4.1 Current state

ADR-0006 adopted the DCO and rejected a CLA for the initial phase. CONTRIBUTING requires a `Signed-off-by` trailer on every commit. In practice no commit carries one: agents are forbidden to add it (an AI cannot give the DCO certification), and there are no third-party contributions on any `main` branch (audit F8). The DCO workflow is a manual-dispatch proposal and is not required.

### 4.2 Options

| Criterion | A. DCO only (today) | B. Inbound = outbound (repository licence, GitHub ToS D.6) | C. DCO plus licence statement | D. Non-exclusive CLA with relicensing grant | E. Copyright assignment / exclusive FLA |
|---|---|---|---|---|---|
| What the contributor grants | the repository licence; certifies origin | the repository licence | the repository licence plus a fixed list of additional licences (for example `GPL-2.0-or-later` for engine-side files, `CC-BY-SA-4.0` for docs, `MIT` for RTGL1 hunks) | the repository licence plus a broad non-exclusive licence to the owner, with the right to sublicense and relicense | all rights |
| Relicensing flexibility | none beyond the licence | none | limited to the listed licences, known in advance | high | total |
| Contributor friction | low | lowest | low (a checkbox or a line in the PR template) | medium to high | high |
| Trust and community acceptance | high | high | high | medium; better with a public outbound-licence promise | low |
| Legal complexity | low | low | low to medium | medium (enforceability under Dutch law, Q-L9) | high; excluded by the directive's non-exclusive requirement |
| Fit with the directive | partly: no relicensing options | partly | **good**: copyleft by default, defined alternatives, no exclusivity | good if limited by an outbound promise | no |
| Fit with EXT (upstream work) | neutral | neutral | neutral | neutral; upstream CLAs are never signed for the owner | — |

### 4.3 Recommendation

1. **Now: option C.** Keep the DCO and add a short, public licence statement in CONTRIBUTING and the PR template: "In addition to the repository licence, I license my contribution under <list>". It is a choice the contributor makes per contribution, not a transfer.
2. **Later, only if needed: option D** with a public outbound-licence promise: contributions are always also published under the licence of the repository they were made to, any relicensing uses only free-software or free-culture licences approved by the FSF or OSI (or Creative Commons for documentation), no commercial-use restriction, and the grant is non-exclusive and irrevocable. Draft term sheet in §4.5.
3. **Never option E.**

### 4.4 Existing contributions and owner and agent commits

- Every existing commit is authored by the owner's account. No third-party contribution exists on `main`. **No retroactive consent is claimed or needed for third parties.** If a third-party contribution arrives before option C or D is adopted, it stays under the repository licence only; it can be covered later only by that contributor's explicit written opt-in, recorded per commit.
- Whether the owner should sign off agent-prepared commits himself, or whether the DCO rule in CONTRIBUTING should be scoped to external contributors, is an owner decision with a legal question behind it (Q-L1). Agents still never add `Signed-off-by`.
- AI assistance stays disclosed through `Co-Authored-By` trailers and the PR text (CONTRIBUTING, upstream contribution policy §5).
- Contributions to upstream projects (EXT) follow the upstream's terms. Any upstream DCO or CLA needs the owner's own action, recorded in the contribution register; a CLA adopted by SSTRE does not change this.

### 4.5 CLA term sheet (option D, for legal drafting; not a draft agreement)

| Term | Proposal |
|---|---|
| Parties | contributor; Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe |
| Grant | non-exclusive, worldwide, royalty-free, perpetual, irrevocable copyright licence, with the right to sublicense, in the contribution |
| Patents | patent licence limited to claims infringed by the contribution, with defensive termination (as in Apache-style CLAs) |
| Outbound promise | the owner always also publishes the contribution under the licence of the repository it was made to; relicensing only to FSF- or OSI-approved free-software licences (Creative Commons BY-SA or CC0 for documentation and data); never under a proprietary or non-commercial licence |
| Contributor keeps | copyright and the right to use the contribution in any way |
| Representations | origin and right to submit (as in the DCO); employer permission where relevant; disclosure of AI assistance |
| Scope | future contributions from the signing date only; no retroactive effect |
| Form | electronic acceptance recorded per contributor; individual and entity variants |
| Law | Dutch law (to be confirmed by counsel) |

## 5. Third-party game assets and project branding

1. No game assets, extracted or converted assets, AI derivatives of them, screenshots of restricted content, or model weights in any repository, issue, release or artefact (ADR-0006 rule 4, CONTRIBUTING).
2. Asset identifiers, paths and hashes stay local until reviewed (GATE-05). Identifiers that upstream projects already publish in their source code still need an explicit lead decision before SSTRE reproduces them (audit F11).
3. The code and data licences of SSTRE cover only SSTRE's own contributions. They grant no rights in Serious Sam content, names or marks.
4. **Project branding** (the SSTRE name and any future logo) belongs to the owner and is not licensed by GPL, CC or CC0. Proposal: a short `TRADEMARKS.md` in the umbrella stating that the name and logo may be used to refer to the project, but not to imply endorsement or for modified builds presented as official, with the existing non-affiliation disclaimer. This waits for the trademark review of the project name (RD-007 Q12).
5. No Croteam or Devolver logos, key art or official logotypes (RD-007 §7.5).

## 6. Prepared material (directive item 5)

### 6.1 SPDX header templates

New SSTRE file in a GPL-3.0-only repository:

```text
SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
SPDX-License-Identifier: GPL-3.0-only
```

New SSTRE engine file (today; `GPL-2.0-or-later` only after approval of §3.1):

```text
SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
SPDX-License-Identifier: GPL-2.0-only
```

New SSTRE file that adapts upstream code (keep the upstream notice, then add):

```text
<upstream notice, verbatim>
SPDX-FileCopyrightText: <year> <upstream holder as stated upstream>
SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
SPDX-License-Identifier: GPL-2.0-only
```

Modified upstream file (notices policy §3.2):

```text
Modifications Copyright (C) 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
```

Documentation, after approval of §3.5: `SPDX-License-Identifier: GPL-3.0-only OR CC-BY-SA-4.0`, set in `REUSE.toml` for `docs/**` with exclusions for quoted material.

### 6.2 Licence texts per repository

| Repository | Texts present | Add when |
|---|---|---|
| SSTRE | `GPL-3.0-only` | `CC-BY-SA-4.0` with §3.5 |
| SSTRE-Engine | `GPL-2.0-only`; with the compliance branch also `MIT`, `BSD-3-Clause`, `GPL-3.0-or-later`, `Bison-exception-2.2` | `GPL-2.0-or-later` with §3.1; `CC-BY-SA-4.0` for docs |
| SSTRE-AssetCompiler, Remaster-Toolkit | `GPL-3.0-only` | `CC0-1.0` with the fixture exception |
| SSTRE-Manifests | `CC0-1.0`, `CC-BY-SA-4.0` | — |

### 6.3 Licence checks in CI

| Check | State | Proposal |
|---|---|---|
| `reuse lint` | SSTRE, AssetCompiler, Manifests, Toolkit | SSTRE-Engine: added on the compliance branch |
| Patch notice check | none | extend `sstre_patches.py check`: a new file added by a patch must carry an SPDX line or a verbatim upstream notice; a patch whose commit message names a port, backport, vendored component or generator must have a `THIRD_PARTY_NOTICES.md` row |
| Dependency licence allow-list | none | AssetCompiler and Toolkit: fail on dependencies whose declared licence is not on a GPLv3-compatible allow-list (resolved from a lock file once one exists) |
| DLSS / NGX build guard | prototype in EXP-003 | wire into the engine build docs and any future build CI (RD-007 E4) |
| Signed-off-by guard | in the local pre-push GATE-05 script | unchanged |

### 6.4 Release-bundle checklist (for any future distribution)

1. `LICENSES/` with every licence that applies to shipped files, including the Bison exception and the MIT notices of RTGL1, VMA, FidelityFX and robin_hood.
2. `THIRD_PARTY_NOTICES` generated from the series and the engine's vendored components.
3. Complete corresponding source for GPL-2.0-only binaries: upstream pins, the patch series, build scripts and shader sources (GPLv2 §3), or a written offer.
4. A generated change notice listing the modified upstream files and the change dates (audit F6).
5. The non-affiliation disclaimer; no game data; no DLSS/NGX; no bundled `vulkan-1.dll` or CUDA runtime.
6. An SPDX SBOM (`reuse spdx`).

## 7. Residual risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| L1 | AI-assisted code carries weak or no copyright, so copyleft enforcement and relicensing grants over it are uncertain | high (uncertainty) | medium | legal review (Q-L2); keep human review and recorded decisions; no claims beyond "to the extent rights exist" |
| L2 | A "clean-room" component is challenged as derived from its reference implementation | low to medium | high for the KTX reader (it is what removed Apache-2.0 code from the GPLv2 runtime) | legal review (Q-L4); keep the specification inputs and the differential test record |
| L3 | Mixed licences in the RTGL1 additions confuse downstream users or block upstreaming | medium | low to medium | §3.2 decision; notices corrected on the compliance branch |
| L4 | A distributed tree or binary lacks modification notices or corresponding source | low (no distribution planned) | medium | release checklist §6.4; F6 backlog item |
| L5 | DCO rule in CONTRIBUTING not followed for any commit | certain (today) | low while there are no external contributors | owner decision (Q-L1) before accepting external contributions |
| L6 | Upstream files of undetermined provenance (TFE entities, retail-identical scripts) are reproduced in patch context | medium | medium | existing flagged-file review with 1 line of context (ADR-0008 item 4); RD-007 Q4, Q15 |
| L7 | A CLA without an outbound promise deters contributors | medium | medium | prefer option C; if D, publish the promise |
| L8 | Branding used for unofficial modified builds | low | low to medium | §5 trademark note after the name review |

## 8. Owner actions and legal review

| # | Action | Who | Blocks |
|---|---|---|---|
| A1 | Decide the licence of SSTRE hunks in RTGL1 MIT files (recommended: MIT) and the default for new RTGL1 files (§3.2) | owner | correct statement in the engine notices; RTGL1 upstream submissions |
| A2 | Decide how the DCO applies to owner-account commits prepared by agents (Q-L1) | owner, then legal | accepting external contributions |
| A3 | Approve or reject the additional offers: `GPL-2.0-or-later` for eligible engine files and `tools/` (§3.1); `CC-BY-SA-4.0` for docs (§3.5); §14 proxy (§2) | owner + legal | the corresponding header patches |
| A4 | Choose contributor terms: option C now, D later, or keep A (§4) | owner + legal | CONTRIBUTING and PR template update |
| A5 | Review the AI-provider terms that apply to the project's AI use, for output ownership and any restrictions | owner | Q-L2 |
| A6 | Commission legal review of Q-L2, Q-L4, Q-L8, Q-L9, Q-L10 and the open RD-007 items Q1 (confirmation of the KTX mitigation), Q3, Q4, Q12 | owner | any binary distribution; GATE-03 |
| A7 | Confirm the GATE-05 treatment of upstream-public identifiers reproduced in patches (audit F11) | lead, owner | — |
| A8 | Approve the `CC0-1.0` fixture exception and a `TRADEMARKS.md` after the name review | owner | — |

## 9. Roadmap (POC-132)

| Step | Content | Gate |
|---|---|---|
| 1 (done in this branch) | audit, provenance register, this decision matrix; compliance branches for SSTRE-Engine, SSTRE-Manifests, SSTRE-AssetCompiler and Remaster-Toolkit | lead review |
| 2 | owner decisions A1–A4 | owner |
| 3 | header and `REUSE.toml` patches for approved offers; CONTRIBUTING and PR template (option C) | owner approval + legal review per GATE-06 |
| 4 | CI: patch notice check, dependency allow-list, change-notice generator, release checklist in the release-engineering track (POC-121) | lead review |
| 5 | standing: register and audit refreshed on every pin bump and before any release | — |
