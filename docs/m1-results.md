# M1 · Source acquisition and legislative reproduction

**Complete for the two pinned sources.** Both Article 2 citations resolved from the PDF into House XML. Both federal geographic clues were recovered. The versioned section index worked for joins. Reviewing definitions required the subdivision boundaries and introductory text that the pilot flattened.

[Read the evidence](../research/m1/evidence.md) · [Repeat the run](sources.md#reproduce-m1) · [Inspect the JSON](../research/m1/evidence.json) · [Check the sources](../research/m1/sources.json)

## What the documents show

| Source passage | Observation | Limit |
| --- | --- | --- |
| Ley 64-2021, art. 2 opening, p. 4 | The printed line ends with “42” and the next starts with “USC 15002”. The heading gives 1 L.P.R.A. § 882. | The citation resolves to § 15002 as a whole. |
| Art. 2(d), p. 4 | The Office definition cites § 15043. Subsection (a) opens with an allotment condition. | The local citation does not select (a) or establish compliance. |
| 42 U.S.C. § 15002(28) | The State definition expressly includes Puerto Rico, subject to the exception language. The section introduction supplies subchapter scope. | Inclusion alone cannot establish differential treatment. |
| 42 U.S.C. § 1382c(e) | The geographic definition uses a count of 50 states without naming Puerto Rico. | A separate SSI review candidate. Neither selected PR passage cites it. |

The readers never load the manually curated examples. The selection file names two PR passages and one additional section for display after the full run. No legal interpretation or amendment decision is automated.

## Acquisitions and discrepancies

- **Puerto Rico.** Five direct attempts at the [OGP URL](https://bvirtualogp.pr.gov/ogp/Bvirtual/leyesreferencia/PDF/64-2021.pdf) timed out, including two retries. A second OGP path also timed out. The [June 2025 capture of that URL](https://web.archive.org/web/20250612190140id_/https://bvirtualogp.pr.gov/ogp/Bvirtual/leyesreferencia/PDF/64-2021.pdf) and [July capture of OGP’s organic laws copy](https://web.archive.org/web/20250717085038id_/https://bvirtualogp.pr.gov/ogp/Bvirtual/LeyesOrganicas/pdf/64-2021.pdf) returned identical PDF bytes. The 545,664-byte compilation prints December 23, 2021 and revision August 29, 2024. The live site's present bytes remain unknown.
- **Edition conflict.** The [agency-hosted copy](https://docs.pr.gov/files/OPDPI-Oficina_Proteccion_Defensa/Ley6421.pdf) has 17 pages, revision January 19, 2022 and a December **13** date. Its Article 2 lacks the LPRA caption. It was excluded. [Inspection records](../research/m1/inspection.json) preserve the hashes and retrieval routes.
- **United States.** The [House release](https://uscode.house.gov/download.html) through Public Law 119-162 except 119-155 matched the supplied ZIP digest and size of 18,165,762 bytes. The single `usc42.xml` member measured 113,756,773 bytes. Its CRC, independent SHA-256, title, namespace and publication were checked. The pinned archive and House downloads each took one attempt with no retries.
- **Annual comparison.** Three separate GovInfo 2024 statute bodies matched the House bodies after the [documented normalization](sources.md#check-the-2024-annual-edition-and-falsify-the-joins), including removal of one linked footnote marker in § 15043. The PDF’s Article 2 hyperlinks point to **2019** GovInfo material. M0 used **2024** federal excerpts. No edition is assumed to govern. Effective dates and pending changes remain unverified.

## Measured results

| Stage | Result |
| --- | --- |
| OGP | 16 pages, 29 articles, 89 passages including 63 labeled subdivisions, 22 LPRA headings. Articles 16 and 18 are marked omitted. |
| PR body citations | 10 simple USC occurrences resolved to 3 distinct sections, 0 unresolved, 0 ambiguous. Two ranges require review. Three CFR occurrences were tagged only. |
| House XML | 6,673 sections, 139,587 subdivisions and 22,451 embedded references retained. Embedded references were not independently resolved. |
| Skipped XML sections | 2,190 of 8,863 elements, comprising 909 transferred, 698 repealed, 381 inside quoted content and 202 omitted. |
| Geographic rule | 156 candidate definitions across the title. These have no measured precision or recall. |
| Falsification | Each selected citation became unresolved after removing its target and ambiguous with the real 2024 edition added. [Both controls](../research/m1/checks.json) passed. |
| Offline performance | Two Windows x64 runs with Python 3.13.17 and pypdf 7.4.2 took 4.10 and 3.95 seconds for extraction and linking. Including evidence and annual checks took 4.56 and 4.42 seconds. Peak process working sets for the complete runs were 50.5 and 50.9 MiB, measured with psutil. All nine outputs matched byte for byte using the same cache. |
| Tests | 24 baseline tests and 41 with M1, including the claims demonstration and GAO checks. |

## What still needs review

The [counts and warnings](../research/m1/summary.json) distinguish manual review from failed joins. Visual inspection of pages 1, 3–5 and 16 confirmed the enacting clause, neighboring articles, line break and editorial notice. No OCR was needed. Four possible labels were inline gender or number forms on pp. 6–8 and 10. Article 4 actually prints **14041 a 15046**. Article 21 uses **15041-45**. Neither range was corrected or expanded. Multi-column layouts, unrecognized notices and other numbering conventions can defeat these rules.

**Subdivision identifiers are not unique.** Across 33 sections, 68 identifiers each occurred twice. In § 280g(a), an editorial footnote confirms two enacted paragraphs numbered (2). A level in § 6914a lacks an identifier. The run retains source order, parent indices and text spans. It removes explicit footnote links and notes but preserves 756 unclassified superscripts. Tables lose geometry. The section projection alone cannot safely assign a qualifier to a particular definition.

**M2 recommendation.** Evaluate retrieval and scope separately on held-out bilingual passages. Include a second OGP layout, repeated identifiers, exceptions, exclusions and irrelevant mentions. Compare against literal search and score unresolved and ambiguous links before adding semantic ranking.
