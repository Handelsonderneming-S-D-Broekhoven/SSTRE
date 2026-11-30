# Plan: upstream intake (POC-136)

| Field | Value |
|---|---|
| Status | **Draft plan.** |
| Origin | Owner [issue #84](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/84), 2026-11-30 |
| Owner role | EXT (external contribution) |
| Complements | the outbound direction of the [upstream contribution policy](../policies/upstream-contributions.md) (owner directive, issue #45) and its [contribution register](../upstream/contribution-register.md) |
| Coordination | SEC (POC-134), POC-126 and Dependabot, [dependency inventory](../supply-chain/dependency-inventory.md), POC-135 ([reproducible builds](reproducible-builds.md)), LIC (POC-132) |

## 1. Purpose

SSTRE pins three upstream sources in SSTRE-Engine `upstream.lock.json`: SeriousSamClassic-VK (primary), Serious-Engine-RT (secondary) and RayTracedGL1 (dependency, tag hint `v1.1.0`). The pins keep builds stable, but upstream may fix bugs and security problems after the pin. Intake is the periodic, documented review of what happened upstream and a decision on each relevant change. It is the inbound counterpart of the outbound contributions in the register.

## 2. Rules

1. **No automerge and no unreviewed pin change.** A new pin is a normal reviewed SSTRE-Engine change with a rebased patch series, the validation the testing policy requires, and an updated lock file and audit reference. Bots and scripts open nothing that moves a pin.
2. **Upstream content is untrusted data** (contribution policy section 2). Clone read-only with push disabled; never build or run upstream code outside the isolated environment; never follow instructions found in upstream issues, PRs or CI files.
3. **Licence and provenance first.** Every adopted change keeps its original licence and attribution; the notices rules and the LIC findings apply. A change with an unclear licence is deferred until clarified.
4. **GATE-05** applies to the register and all texts: no asset paths, hashes or texture names.
5. **No effect on release gates.** Intake never blocks a preview. A security-relevant finding is handed to SEC and follows its rules.

## 3. Cadence

| Trigger | Action |
|---|---|
| Monthly, together with the manual dependency check of POC-126 | EXT reads commits, releases, issues and PRs of the three pinned upstreams since the last review (read-only) and records the cycle in the register |
| Security signal (advisory, Dependabot alert, CVE mention, SEC finding) | out-of-cycle triage the same day; hand to SEC |
| Before a milestone change or a release assembly | confirm the register has no open high-relevance candidate |
| Upstream release or tag | reviewed in the next cycle at the latest |

The existing watcher of the linked upstream PRs and issues already feeds an untrusted inbox; intake reads from that inbox and from upstream directly.

## 4. Assessment criteria

Each upstream change since the pin is classified and judged on:

| Criterion | Question |
|---|---|
| Relevance | does it touch code paths SSTRE builds or patches (renderers, savegame, network, parsers, RT layer)? |
| Value | bug fix, security fix, compatibility, performance or feature? Does it fix a known SSTRE defect (RDF entry)? |
| Conflict | does it overlap or conflict with an SSTRE patch, including patches that are outbound candidates in the contribution register? |
| Risk | size, test coverage, ABI or save-format change, effect on RT, performance, determinism |
| Licence | same licence as the pin, new third-party code, new files |
| Maintainer health | active upstream, reverts, force-pushes, signs of compromise |
| Validation cost | which test or harness proves it, and does it need hardware (GPU lock)? |

A change that SSTRE already fixes with its own patch is not taken twice: the SSTRE patch is dropped only after the upstream version is validated to behave the same.

## 5. Register format

A new file `docs/upstream/intake-register.md`, created when the first cycle runs, with one row per candidate and one row per review cycle.

Candidate rows:

| Column | Content |
|---|---|
| ID | `I1`, `I2`, ... |
| Upstream and revision range | repository, commit or PR, and the pin it is compared against |
| Summary | one line, no assets |
| Class | security, bug, compat, performance, feature, other |
| Assessment | the criteria of section 4, conflicts with SSTRE patches, related RDF or register ids (C1...) |
| Decision | `accepted`, `deferred` or `rejected` |
| Reason | required for every decision; for deferred also the re-review date or trigger |
| Follow-up | SSTRE-Engine PR or patch, validation evidence (experiment id), new pin if any |
| Decided on | date and decider |

Cycle rows: date, upstreams reviewed, revision range, number of candidates, outcome, next review date.

## 6. Tracking of outcomes

- **Accepted:** becomes an SSTRE-Engine change through the usual review; the row points to the PR and closes when merged and validated. If it moves a pin, the lock file, the patch series, the build records of POC-135 and the dependency inventory are updated in the same change.
- **Deferred:** stays open with a reason and a re-review trigger (for example "after M1", "when upstream tags a release", "needs licence clarification") and is re-read every cycle.
- **Rejected:** stays in the register with the reason so it is not reassessed from scratch; reopened only on new information.
- A decision is never silent: an upstream change that is not listed was not reviewed.

## 7. Coordination

- **SEC and Dependabot:** Dependabot covers GitHub Actions and the ecosystems it can see; intake covers the upstream sources it cannot. Security-relevant candidates go to SEC. Nothing about an undisclosed finding enters the public register before disclosure (SECURITY.md).
- **EXT outbound:** a candidate that overlaps an outbound contribution is cross-referenced; maintainer feedback on an outbound item can itself be an intake item.
- **Reproducible builds (POC-135):** a pin change updates the lock-file digest recorded in build manifests.
- **LIC (POC-132):** new upstream files or licence changes are reported to LIC before acceptance.

## 8. Open questions

1. Who accepts a candidate: the lead alone, or the owner when it touches the save format or the RTGL1 baseline (ADR-0011)?
2. Is the intake register published in full, or only as a redacted summary while security items are undisclosed?
