# Research roadmap

The first deliverable for public review should be a small set of traceable comparisons. Expand only after a reader can reproduce the links and see what the system missed. The sizes below are proposed starting points.

## 0 · Working pilot

- [x] Run the same scanner on Spanish and English legislative excerpts and an invented technical claim.
- [x] Reproduce the Markdown reports from JSON and test the USLM adapter on controlled XML.
- [x] Index the 29 GAO programs and score a separate predictions file, with abstentions.
- [x] Document sources, scope and a review method. Keep full source downloads outside Git.

The pilot demonstrates these mechanics. Coverage of Puerto Rican or federal law and agreement with GAO have yet to be measured.

## 1 · Reproduce the first links from source files

**Completed for the pinned inputs.** See the [measurements and discrepancies](m1-results.md) and the [source-derived report](../research/m1/evidence.md).

**Question.** Can we recover the article 2 citations directly from the Spanish PDF and find their counterparts in an actual House Title 42 release?

1. Follow the [source guide](sources.md). Save the original OGP PDF and one identified Title 42 XML release. Record versions and hashes. If a release differs from the example, compare the actual wording before using it.
2. Extract page 4 and a neighboring page. Check the article boundary, LPRA reference, accents and both federal citations against the printed text. Retain the page coordinates or a reproducible text mapping. Distinguish main text from marginal notes.
3. Run the USLM reader. Compare §§ 15002, 15043 and 1382c with the corresponding publication. Check scope, subdivision order, omissions, notes and signs of pending amendments. Preserve failures.
4. Combine the verified PR and USC records, run the scanner and inspect the two links. Remove one target to demonstrate an unresolved citation. Add a second edition to demonstrate ambiguity.

**Completion evidence.** Publish the permitted manifest, extraction command, checked pinpoints, counts of parsed and skipped sections, and a discrepancy log. Reproduce both links and the SSI geographic clue from source-derived units, with no invented target. Record any conditions that prevent verification. A five-passage success cannot establish general accuracy.

## 2 · Measure retrieval before expanding

Build a small bilingual test set containing explicit inclusion, explicit exclusion, fixed counts, qualified definitions, references split over lines and irrelevant mentions. Include passages with no geographic name. Mark expected spans and applicable definitions before changing the rules. Reserve unseen examples for evaluation.

Report correct, missed and spurious hits by language and rule, along with section-link accuracy and unresolved counts. Report precision as correct hits divided by returned hits and recall as correct hits divided by annotated hits. Mark empty denominators as unavailable. Compare against a literal Puerto Rico search on exactly the same material. Publish the hardest misses. Add a second law with a different layout before claiming the PR reader generalizes.

## 3 · Follow effects through programs

Start with three GAO rows. SSI (7) is a projected direct change. Tenant-based Section 8 (13) tests a possible indirect eligibility effect. The Public Housing Operating Fund (25) tests a projected absence of change despite a shared citation with row 13. These examples are public development cases and should be reported separately from any blind evaluation.

Reconstruct the historical authorities and assumptions, then run a separate review using a dated later corpus. Save predictions before consulting the [reference labels](../benchmarks/gao-14-31/). Keep GAO's report, answer key and documents quoting its conclusions out of the prediction inputs. Disclose possible model exposure. Score all 29 only when the missing authorities and abstentions are visible. Check the legal support for each prediction separately from the score.

## 4 · Publish a reviewable register

Pilot one federal program and its local administration. Track a chain from the governing definition to the eligibility or funding rule, the corresponding Puerto Rico provision and the affected population. Include a comparison state and any relevant statutory exceptions. Link conflicting interpretations to their authorities.

Model the territorial baseline, admission date, transition and eventual operation separately. For a concrete scenario, [H.R. 8393, 117th Congress, Senate-received version](https://www.govinfo.gov/app/details/BILLS-117hr8393rds) is historical proposed text. Identify the clause used and leave unaddressed issues open. Also examine Alaska and Hawaii's admission and subsequent conforming legislation as historical comparisons.

Publish each [review record](review-template.md) with source versions, dissenting views, action owner if known and a revision history. Report how many provisions were examined, how many were unresolved and which bodies of law remain outside the search.

## Parallel experiment · Reuse in claim analysis

Keep the same input format and evidence offsets. Split an invented claim into individual limitations, link each to candidate passages, and display the original wording side by side. Test one variable at a time, including direction, negation, quantity, dependency and antecedent references. Compare simple search, curated aliases and optional model suggestions on the same examples. Check false matches as carefully as missing ones. Use only approved public or synthetic material. Keep legal conclusions and nonpublic examination work outside this experiment.
