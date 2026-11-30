# Licensing decision matrix and IP governance proposal

| Field | Value |
|---|---|
| Status | **Owner policy decisions A1–A8 of 2026-11-30 recorded (§0).** They are policy decisions and planning approvals. **No existing file has changed licence yet**: every header or licence change and the adoption of the CLA still need legal review first (backlog GATE-06), and all release gates stay in force. Not legal advice. |
| Date | 2026-11-30 |
| Track | LIC, backlog POC-132 (owner directive, issue #78) |
| Binding today | [ADR-0006](../adr/0006-licensing-boundaries.md) (repository licences, DCO, copyright holder), [ADR-0008](../adr/0008-engine-patch-distribution.md), [notices policy](../policies/notices-policy.md), GATE-05 |
| Evidence | [licensing audit](licensing-audit.md), [patch provenance register](patch-provenance-register.md), [RD-007](../research/RD-007-licensing.md) |

## 0. Owner decisions of 2026-11-30 (issue #78)

Relayed by the lead. These are policy decisions and planning approvals. Substantive relicensing, the additional licence offers in file headers and the adoption of the CLA still wait for legal review (GATE-06). Existing release gates (ADR-0006 rule 6, GATE-03, GATE-05) are unchanged.

| # | Decision (summary of the owner's text) | Effect in this document | Still open |
|---|---|---|---|
| A1 | Approved: `MIT` for SSTRE changes to existing MIT RTGL1 files; `GPL-2.0-or-later` for eligible new, independent, original RTGL1 files, with `MIT` offered on upstream contribution where appropriate | §2, §3.2 adopted as policy | the statement in SSTRE-Engine `THIRD_PARTY_NOTICES.md` and the header changes (GATE-06) |
| A2 | Scope the DCO requirement to external contributors. Do not fabricate human sign-offs for agent commits; preserve provenance | §4.4; CONTRIBUTING change on branches `lic/dco-scope` in all five repositories | a legal view on Q-L1 stays useful but does not block |
| A3 | Approved as proposed: `GPL-2.0-or-later` for eligible new standalone engine files and tools; `CC-BY-SA-4.0` alongside the GPL for original docs; a GPLv3 §14 proxy **proposal** for the GPLv3-only repositories; `AGPL-3.0` only for eligible future independent network services; preserve upstream compatibility | §2, §3 adopted as policy | header and `REUSE.toml` patches and the proxy wording, all after GATE-06 legal review |
| A4 | Prepare a non-exclusive CLA now that grants sufficient relicensing and commercial-licensing rights, while contributors keep ownership and contributions stay publicly available under copyleft. No copyright assignment. The draft goes to owner and legal review before adoption | §4.3, §4.5; [CLA draft](cla-draft.md) (**DRAFT, not adopted**) | owner and legal review of the draft; adoption and signing mechanism |
| A5 | For planning, assume that the AI output-use rights the project needs are available. Recorded as an **owner assumption**, not as a verified conclusion on copyright or exclusivity | §1 item 6, §7 L1 | verification and legal review (Q-L2, RD-007 Q31) remain open |
| A7 | Proceed on the working assumption that patch 0029 is eligible for relicensing if it contains no original textures and no upstream code; verify the actual contents; escalate protected expression or unresolved upstream obligations | verified in the [register §8](patch-provenance-register.md#8-a7-verification-classic-vk-0029-and-0028): only `CustomInfoTuning.cpp` qualifies. The `CustomInfo.cpp` hunks keep upstream code and comments, and the tuning tables carry upstream-curated identifier lists, so they stay `GPL-2.0-only` | escalated to the lead: retained upstream expression; GATE-05 treatment of the identifier lists |
| A8 | Approved: `CC0-1.0` exception for eligible original test fixtures; a separate trademark policy after the project-name review | §2, §5 | `REUSE.toml` fixture entries when fixtures are added; the trademark policy waits for RD-007 Q12 |

A6 (commissioning the legal review) was not part of the decision and remains a manual owner action (§8).

Follow-up owner decisions on the escalations (issue #78, decision queue DEC-20261130-02 and -03):

| ID | Decision (summary of the owner's text) | Effect |
|---|---|---|
| DEC-20261130-02 | Option A approved: the upstream-derived tuning tables and the upstream expression in patches 0028 and 0029 stay `GPL-2.0-only` with appropriate upstream attribution. Only eligible original additions, including `CustomInfoTuning.cpp` subject to provenance verification, remain candidates for additional licence offers after GATE-06 | register §8 closed for 0028/0029; §3.1 eligibility list unchanged |
| DEC-20261130-03 | Option A approved: GATE-05 is clarified to permit functionally necessary identifiers copied verbatim from public upstream source, subject to the upstream licence and attribution requirements. Paths and hashes extracted from local game installations remain forbidden. No permission to distribute proprietary game assets is granted | §5 item 2; the GATE-05 wording is changed on its own branch (`lic/gate05-clarify`) |

Neither decision authorises substantive relicensing. The existing legal and release gates stay in force.

## 1. Constraints applied to every option

1. **Strong copyleft first** for original project software, while keeping upstream compatibility and future relicensing options where the rights can be shown.
2. **Never GPLv3-only or AGPLv3-only on a GPLv2-only combined work.** The engine and everything compiled or linked into it stay compatible with `GPL-2.0-only`.
3. **No revocation.** A licence that has been granted (including the MIT grant on three published RTGL1 shader files) stays granted. Options only *add* licences.
4. **No commercial-use restriction.** Every option is a free-software or free-culture licence.
5. **No relicensing of upstream material, no history rewrite.** Upstream notices stay verbatim (ADR-0006 rule 3).
6. **Rights must be shown before they are offered.** (Owner assumption A5, for planning only: the needed AI output-use rights are available. This is not a verified conclusion.) An additional licence is offered only for material the owner demonstrably controls. Today every commit is authored by the owner's account, mostly with AI assistance; the extent of copyright in AI-assisted output is open (audit Q-L2), so an additional offer is a permission "to the extent the owner holds rights", never a warranty.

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
- **Eligible:** only new, stand-alone SSTRE files with no substantial upstream text ([register](patch-provenance-register.md) "candidate" rows): classic-vk `RTGL1Loader` (0012, 0022), `CustomInfoTuning.cpp` (0028, 0029, subject to the check noted in the register), SSTRE tuning data (0031, 0032, 0035, 0039; not the migrated tables in 0028 and 0029, see register §8), rtgl1 `Ktx2Reader`, its generator and tests (0002, 0005), and SSTRE-Engine `tools/`.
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

The original recommendation was option C now and option D only if needed. **Owner decision A4 (2026-11-30) selects option D now:** a non-exclusive CLA that grants relicensing and commercial-licensing rights, while contributors keep ownership and every contribution stays publicly available under the copyleft licence of its repository. The [CLA draft](cla-draft.md) is prepared for owner and legal review and is **not adopted** (GATE-06). Until adoption, external contributions are accepted under the DCO and the repository licence only (inbound = outbound). Option E (assignment) is excluded.

To weigh in the review: a commercial-licensing right lets the owner also license contributions on non-copyleft terms. The public copyleft promise keeps them free for everyone, but some contributors see such asymmetric CLAs as a reason not to contribute (risk L7). In SSTRE-Engine the right covers only the contribution itself; the combined engine contains third-party GPL-2.0-only code that no CLA can relicense.

### 4.4 Existing contributions and owner and agent commits

- Every existing commit is authored by the owner's account. No third-party contribution exists on `main`. **No retroactive consent is claimed or needed for third parties.** If a third-party contribution arrives before option C or D is adopted, it stays under the repository licence only; it can be covered later only by that contributor's explicit written opt-in, recorded per commit.
- **Owner decision A2:** the DCO requirement applies to external contributors. Commits that agents prepare under the owner's account carry no `Signed-off-by`, and no sign-off is added on anyone's behalf. Their provenance is recorded by the author field, the `Co-Authored-By` trailers and the PR text. The CONTRIBUTING files are updated on branches `lic/dco-scope`.
- AI assistance stays disclosed through `Co-Authored-By` trailers and the PR text (CONTRIBUTING, upstream contribution policy §5).
- Contributions to upstream projects (EXT) follow the upstream's terms. Any upstream DCO or CLA needs the owner's own action, recorded in the contribution register; a CLA adopted by SSTRE does not change this.

### 4.5 CLA term sheet (option D; implemented in the [CLA draft](cla-draft.md))

| Term | Proposal |
|---|---|
| Parties | contributor; Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe |
| Grant | non-exclusive, worldwide, royalty-free, perpetual, irrevocable copyright licence, with the right to sublicense, in the contribution |
| Patents | patent licence limited to claims infringed by the contribution, with defensive termination (as in Apache-style CLAs) |
| Outbound promise | the owner keeps every contribution it distributes publicly available under the licence of the repository it was made to (or a later version that licence permits); public releases are never under a non-commercial or otherwise non-free licence. Per decision A4 the owner may **additionally** license contributions to others on any terms, including commercial terms |
| Contributor keeps | copyright and the right to use the contribution in any way |
| Representations | origin and right to submit (as in the DCO); employer permission where relevant; disclosure of AI assistance |
| Scope | future contributions from the signing date only; no retroactive effect |
| Form | electronic acceptance recorded per contributor; individual and entity variants |
| Law | Dutch law (to be confirmed by counsel) |

## 5. Third-party game assets and project branding

1. No game assets, extracted or converted assets, AI derivatives of them, screenshots of restricted content, or model weights in any repository, issue, release or artefact (ADR-0006 rule 4, CONTRIBUTING).
2. Asset identifiers, paths and hashes taken from local game installations stay local (GATE-05). Per owner decision DEC-20261130-03, identifiers that are **functionally necessary** and copied **verbatim from public upstream source code** may appear in published patches, subject to the upstream licence and attribution (audit F11). This grants no permission to distribute game assets.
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
| L7 | A CLA with commercial-licensing rights deters contributors | medium | medium | publish the copyleft-availability promise (CLA draft §5); non-exclusive grant; contributors keep ownership; counsel reviews the wording |
| L8 | Branding used for unofficial modified builds | low | low to medium | §5 trademark note after the name review |

## 8. Owner actions and legal review

| # | Action | State (2026-11-30) | Remaining |
|---|---|---|---|
| A1 | RTGL1: MIT for changes to MIT files; GPL-2.0-or-later default for new files, MIT on upstream contribution | **decided** (§0) | header and notices changes after GATE-06 legal review |
| A2 | DCO for agent commits | **decided**: the DCO applies to external contributors | merge the `lic/dco-scope` branches |
| A3 | Additional licence offers and §14 proxy | **approved as policy** | legal review of separability (Q-L8) and of the proxy wording; then header and `REUSE.toml` patches |
| A4 | Contributor terms | **decided**: non-exclusive CLA (option D) | owner and legal review of the [CLA draft](cla-draft.md); signing mechanism; adoption decision |
| A5 | AI-provider terms | **owner assumption** for planning | verification of the applicable terms and legal review (Q-L2) |
| A6 | Commission legal review of Q-L2, Q-L4, Q-L8, Q-L9, Q-L10 and RD-007 Q1 (KTX mitigation), Q3, Q4, Q12 | **open (manual owner action)** | GATE-06 depends on it; so does any binary distribution (GATE-03) |
| A7 | Patch 0029 eligibility | **verified and decided** (register §8; DEC-20261130-02, -03): only `CustomInfoTuning.cpp` qualifies; the tables and upstream expression stay `GPL-2.0-only` with attribution; their identifiers are permitted under the clarified GATE-05 | provenance verification of `CustomInfoTuning.cpp` before any offer (after GATE-06) |
| A8 | Fixture CC0 exception; trademark policy | **approved** | trademark policy after the project-name review (RD-007 Q12) |

## 9. Roadmap (POC-132)

| Step | Content | Gate |
|---|---|---|
| 1 (done) | audit, provenance register, decision matrix; compliance branches for SSTRE-Engine, SSTRE-Manifests, SSTRE-AssetCompiler and Remaster-Toolkit | lead review |
| 2 (done 2026-11-30) | owner decisions A1–A8 recorded; A7 verification; CLA draft; DCO scoping branches | owner |
| 3 | legal review of the CLA draft, Q-L2, Q-L4, Q-L8 and the proxy wording (owner action A6) | GATE-06 |
| 4 | after the review: SPDX and `REUSE.toml` patches for the approved offers (GPL-2.0-or-later files, docs `OR CC-BY-SA-4.0`, the RTGL1 MIT statement); CLA adoption and signing mechanism; CONTRIBUTING and PR template | owner approval + GATE-06 |
| 5 | CI: patch notice check, dependency allow-list, change-notice generator; release checklist in POC-121 | lead review |
| 6 | standing: register and audit refreshed on every pin bump and before any release | — |
