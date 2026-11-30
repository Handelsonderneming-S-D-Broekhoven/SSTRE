# SSTRE Contributor Licence Agreement: DRAFT

| Field | Value |
|---|---|
| Status | **DRAFT. Not adopted. Do not sign or ask anyone to sign.** Prepared under owner decision A4 (2026-11-30, issue #78) for **owner and legal review**. Adoption needs the owner's explicit approval after legal review (backlog GATE-06). Until it is adopted, external contributions are accepted under the DCO and the licence of the repository they are made to. |
| Date | 2026-11-30 |
| Track | LIC, backlog POC-132 |
| Related | [decision matrix](licensing-decision-matrix.md) §0, §4; [licensing audit](licensing-audit.md) Q-L2, Q-L9; RD-007 Q31, Q37; [upstream contribution policy](../policies/upstream-contributions.md) |

This text was written by an AI agent from the owner's decision and the term sheet in the decision matrix §4.5. It is not legal advice. Square brackets mark items that counsel or the owner must complete or confirm. Review notes for counsel follow the agreement (§ "Notes for review").

---

## Individual Contributor Licence Agreement (non-exclusive)

**Between** you, the person submitting a Contribution ("**You**"), **and** Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe, [legal form, registered address, Chamber of Commerce number] ("**the Project Owner**"), the maintainer of the SSTRE project.

Thank you for contributing. This agreement says what permission You give the Project Owner for Your Contributions. **You keep the copyright in Your Contributions.** You only grant a licence. The licence is not exclusive: You may still use, license and publish Your Contributions in any way You like.

### 1. Definitions

1. **"Contribution"**: any work of authorship (code, documentation, data, images or other material) that You intentionally submit to a Project Repository for inclusion, after the date You accept this agreement, including later changes to it that You submit. Material You mark in writing as "not a Contribution" is excluded.
2. **"Project Repository"**: the repositories of the SSTRE project listed in Annex A, and any repository the Project Owner adds to that list by publishing an updated Annex A.
3. **"Repository Licence"**: the licence under which the Project Repository, or the directory of it, that a Contribution is made to is published when You submit the Contribution, as stated in its `LICENSE`, `REUSE.toml` or file headers (for example `GPL-3.0-only`, `GPL-2.0-only`, `CC-BY-SA-4.0` or `CC0-1.0`).
4. **"Third-Party Material"**: anything in a Contribution that You did not create yourself, including material produced with the help of tools such as AI systems to the extent You did not author it.

### 2. Copyright licence

1. You grant the Project Owner a **worldwide, non-exclusive, royalty-free, perpetual and irrevocable** licence (except as stated in section 8) to reproduce, modify, prepare derivative works of, publicly display, publicly perform, distribute and otherwise make available Your Contributions and such derivative works.
2. The licence includes the right to **sublicense** and to **license Your Contributions to others under any terms**, including the Repository Licence, other free and open-source licences, and **commercial licences**, subject only to the commitment in section 5.
3. The licence covers all present and future rights in Your Contributions under copyright and related rights, including database rights, to the extent You hold them.

### 3. Patent licence

1. You grant the Project Owner, and everyone who receives the Project from it, a worldwide, non-exclusive, royalty-free, perpetual and irrevocable (except as stated here) patent licence to make, have made, use, sell, offer to sell, import and otherwise transfer Your Contributions, alone or combined with the Project as it was when You submitted them.
2. The licence covers only patent claims You can license that are necessarily infringed by Your Contribution alone or by its combination with the Project.
3. If anyone starts patent litigation alleging that a Contribution or the Project infringes a patent, the patent licences granted to that person under this section for that Contribution end on the date the litigation starts.

### 4. What You keep

1. You keep **all copyright and other rights** in Your Contributions. Nothing in this agreement assigns or transfers ownership.
2. You may use Your Contributions for any purpose, including licensing them to others on any terms.
3. The Project Owner is not obliged to use or publish any Contribution.

### 5. The Project Owner's public copyleft commitment

1. Every Contribution that the Project Owner distributes publicly as part of the Project will **also** be made available to the public under its Repository Licence, or under a later version of that licence where the Repository Licence allows it, for as long as the Project Owner distributes it.
2. The Project Owner will not publish the Project, or a version of it that contains Your Contribution, **only** under terms that are non-free, non-commercial or otherwise more restrictive than the Repository Licence.
3. Any other licence the Project Owner grants under section 2.2, including a commercial licence, is **in addition to** the public licence and does not reduce anyone's rights under the public licence.
4. Rights that anyone has already received under the Repository Licence or another public licence are never withdrawn.
5. [Counsel: decide whether this commitment should be enforceable by You, by recipients of the Project, or both, and whether it survives a transfer of the Project.]

### 6. Your representations

You confirm that:

1. each Contribution is Your original creation, or You have the right to submit it under this agreement;
2. if Your employer or a client has rights in Your Contributions, You have its permission to make them under this agreement, or it has signed the entity version of this agreement;
3. You identify any Third-Party Material in the Contribution (in the pull request or in the files), with its source and licence, and You submit it only if its licence allows inclusion under the Repository Licence;
4. You disclose substantial use of AI systems in preparing a Contribution, as the SSTRE contributing guide asks, and You have reviewed that output and take responsibility for submitting it;
5. You will tell the Project Owner if any of these statements stop being accurate.

The Developer Certificate of Origin (DCO 1.1) sign-off, where a repository asks for it, continues to apply in addition to this agreement.

### 7. No warranty

Apart from section 6, You provide Your Contributions "as is", without warranties or conditions of any kind, to the extent the law allows.

### 8. Duration and moral rights

1. This agreement applies to Contributions You submit from the date You accept it. **It does not apply to anything You submitted earlier**, unless You list those earlier submissions in writing.
2. You may end this agreement for future Contributions by written notice. The licences already granted for earlier Contributions stay in force.
3. [Counsel: moral rights under Dutch law (Auteurswet art. 25). Proposed: You agree not to invoke Your moral rights against modifications that are usual in software and documentation development, to the extent the law allows such an agreement; attribution in the project history and notices is kept.]

### 9. Law and disputes

This agreement is governed by Dutch law. [Counsel: competent court and whether to exclude conflict-of-law rules; consumer-protection limits for individual contributors.]

### 10. Acceptance

You accept this agreement by [the signing mechanism chosen by the Project Owner, for example an electronic signature recorded per GitHub account with name, e-mail, date and agreement version]. The Project Owner keeps a record of each acceptance.

### Annex A: Project Repositories

SSTRE, SSTRE-Engine, SSTRE-AssetCompiler, SSTRE-Manifests and Remaster-Toolkit, as published by the Project Owner.

### Entity version (outline)

Same terms, signed by an organisation for the Contributions of employees and contractors it designates in a schedule. The organisation makes the representations in section 6 and can update the schedule. [Counsel to draft.]

---

## Notes for review (not part of the agreement)

1. **Commercial licensing (decision A4).** Section 2.2 gives the Project Owner the right to license Contributions on any terms, including commercial ones. Section 5 keeps every distributed Contribution publicly available under its copyleft Repository Licence. Check that the combination is clear, fair and enforceable, and how it is presented to contributors (risk L7 in the decision matrix).
2. **Limits in SSTRE-Engine.** A CLA licenses only the Contribution itself. Upstream engine code (Croteam and fork authors, `GPL-2.0-only`), code ported from Serious-Engine-RT and vendored code cannot be relicensed through this agreement. A commercial licence of an engine Contribution is therefore of limited practical use without the upstream code.
3. **Upstream contributions (EXT).** This agreement does not cover SSTRE patches submitted to upstream projects. Those follow the upstream's terms, and any upstream DCO or CLA needs the owner's personal action (upstream contribution policy §2).
4. **AI-assisted Contributions.** The extent of copyright in AI-assisted material is open (Q-L2, RD-007 Q31). For planning, the owner assumes that the needed AI output-use rights are available (decision A5); this is not a verified conclusion. Section 6.4 asks for disclosure and does not depend on the answer.
5. **Existing contributions.** Every existing commit is authored by the owner's account; no third-party contributions exist on any `main` branch. Nothing is applied retroactively. A third-party contribution accepted before adoption stays under the Repository Licence only, unless its author opts in in writing.
6. **Relation to the DCO.** Under decision A2 the DCO sign-off is required from external contributors and not added for commits that agents prepare under the owner's account. Decide whether the DCO stays required next to the CLA or the CLA replaces it.
7. **Items to complete.** Legal form and registration data of the Project Owner (§ parties), signing mechanism (§10), moral rights (§8.3), courts (§9), enforceability of the commitment (§5.5), entity version.
8. **Comparison.** Compare with the Apache Software Foundation ICLA, the Harmony agreements (non-exclusive variants with an outbound-licence option) and the FSFE Fiduciary Licence Agreement (which uses an exclusive licence and is not wanted here).
