# Design and research specification

## Decision the project serves

For a given provision, date and admission scenario, a reviewer should be able to answer four questions.

1. What treatment does a person, institution or activity receive in Puerto Rico and in a comparison state under the same facts?
2. Which words, definitions, exceptions, regulations or holdings explain the result?
3. Under the chosen admission terms, what changes automatically, what stays in place and what remains uncertain?
4. Which actor, if any, would have to change a provision or an administrative practice? What evidence would reverse that assessment?

The smallest output is a [reviewable comparison](../examples/review.md). A future public register would combine those comparisons, preserving disagreements and the sources each reviewer used.

## Architecture

```mermaid
flowchart TD
  A["Source edition and pinpoint"] --> B["Adapter or manual transcription"]
  B --> C["Versioned text units"]
  C --> D["Rules and bilingual vocabulary"]
  D --> E["Matched spans and candidate citations"]
  E --> F["Reader checks the complete authority"]
  E -.-> G["Optional model proposes a relation"]
  G -.-> F
  F --> H["Reviewed comparison under one scenario"]
  H --> I["Impact register and change history"]
```

The software extracts spans, joins explicit section citations and identifies some candidate geographic definitions. A reviewer still determines meaning and effect. The worked review is written by hand. Downloading is separate from offline parsing and analysis.

### Source-derived runs

The [M1 commands](sources.md#reproduce-m1) use the same matching function as the v1 scanner. A small locator index allows the source readers to stream one federal section at a time. The original v1 inputs and reports remain available. Richer source records preserve the information needed to inspect a join.

- A PDF passage has a law, article, optional subdivision path, normalized text and a page and line map. Its identity includes the PDF hash. The heading and any LPRA reference stay separate from body citations.
- A federal record has a section locator, XML member hash and ordered spans. A span's parent is an index into that section's span array. A source identifier can repeat. Use the section identity and span index to distinguish occurrences. A chapeau is the introductory wording that precedes a list.
- A join uses an explicit USC locator. Zero, one and multiple candidates are unresolved, resolved and ambiguous respectively. A resolved section provides a place to look. The citation alone cannot establish incorporation of any particular subdivision.
- The geographic rule looks for a quoted term, a possible intervening qualifier, and *means* or *includes* followed by a name or fixed count in the same clause. The reader can inspect the containing subdivision and preceding ancestor introductions. Exceptions, scope and legal operation require review.

The [report selection](../research/m1/selection.json) applies to completed results. It supplies no citation targets to either adapter or to the resolver. The [independent annual check](../research/m1/verify.py) operates after the original run.

### What the core knows

A **unit** is the smallest independently addressable passage supplied for a run. One law may produce many units. Different editions of the same section may coexist. References may have zero, one or several candidate texts. The input is a JSON array described by [units.v1.schema.json](../schemas/units.v1.schema.json). The Python loader checks the field set, value types, nonblank text, language format, source type and unique IDs.

| Field | Meaning |
| --- | --- |
| `id` | Unique in the input. Give a changed passage a new identity and keep previous editions accessible. |
| `locator` | Structural address used to join citations. For USC examples this is a section path such as `/us/usc/t42/s15002`. PR paths are local project conventions. |
| `pinpoint` | Reader-facing article, subdivision, page or paragraph. Never infer an exact subdivision match from a section-level join. |
| `language` | Language of this text, such as `es-PR` or `en`. Keep translations as separate records. |
| `source` | Traceable HTTPS URL, or `urn:example:…` for invented text. |
| `edition` | Publisher's version, revision or release point. Legal effectiveness needs separate verification. |
| `kind` | `excerpt`, `uslm_section` or `synthetic`. An excerpt may contain marked omissions. |
| `text` | Exact string scanned. A source adapter may have already normalized the layout. |

The JSON report retains all units, including zero-hit passages. Each receives a SHA-256 digest of its UTF-8 text and an ordered list of hits. The envelope contains `version`, `profile`, `review_status` and `units`. The scanner only produces `unreviewed` output.

Each hit records `label`, `start`, `end` and `surface`. The invariant is `unit.text[start:end] == surface`. These are zero-based Unicode code point indices with an exclusive end. Browser code using UTF-16 needs to convert indices before highlighting. Markdown collapses whitespace for display. Use the JSON when checking offsets.

A citation hit also carries a normalized `target` and a list of candidate unit IDs. Empty lists remain unresolved. Multiple IDs preserve ambiguity across excerpts or editions. Even one ID requires inspection. The digest identifies supplied text, which can be a partial transcription. Keep a separate hash of any original file used for research.

### Domain profiles

The scanner only applies the chosen rules. It does not globally replace words or merge a translation with the original.

- **Legislation** recognizes selected English and Spanish expressions, USC references, LPRA and CFR occurrences, geographic language, scope, conditions and exceptions. Subdivisions remain visible in the original match. Plural section symbols, dashed references and common list or range connectors trigger review. Relative references, complex lists, amended text and implicit definitions require further work.
- **Claims** groups search terms such as *temperature sensor* and *sonda térmica*. It retains the matched expression, location phrase and negation separately. The [exercise](../examples/claims.md) deliberately makes the wrong arrangement easy to retrieve. No direction, disclosure or patentability determination is produced.

Rules and aliases live in [profiles](../interop/profiles/). Add the smallest positive case and a plausible false match before expanding a vocabulary. Record which domain and language a term belongs to. A broad family of terms helps recall. Alternatives such as *upstream* and *downstream* require opposite interpretations.

## Research model for a later register

Keep three records separate as the project grows.

| Record | Proposed contents |
| --- | --- |
| Source version | Publisher, authority type, language, original URL and hash, retrieval time, release, effective interval or unknown, amendment history and extraction method |
| Evidence relation | Source unit and span, target unit or unresolved locator, relation type, scope, qualifier, origin of the suggestion and counterevidence |
| Review | Scenario and date, affected actor and facts, comparator, observed treatment, legal mechanism, proposed action, reviewer, disposition, rationale and superseded review ID |

A link may mean *cites*, *defines*, *incorporates*, *excepts*, *amends*, *implements* or *interprets*. Only explicit section references receive automatic candidate links today. Keep one-to-many and cross-language links. Store reverse links to find affected reviews when text changes. Start with simple tables until a real traversal requires a graph database.

### Scenario discipline

- **Territorial baseline.** Pin the relevant date, party, transaction and legal authorities. Name the comparison state or justify a generally applicable federal baseline. Examine both favorable and adverse differences.
- **Admission hypothesis.** State the exact transition language or explicitly mark it unspecified. Distinguish admission day, transitional years and eventual operation. Consider a general continuity clause, a named exception, a fixed state count and an extension by definition separately. Preserve contingent branches where the admission terms would decide the answer.
- **GAO historical scenario.** Use the assumptions and source years in [GAO-14-31](../benchmarks/gao-14-31/). Keep this experiment separate from a current-law review.

For each review, separate the observed difference (inclusion, exclusion, differential formula, no identified difference or unknown) from its mechanism (statute, rule, case, administrative practice or unknown). Separately record the response under the scenario (no action indicated, application by existing language, conforming amendment, transition measure, policy choice or unresolved). Identify Congress, the Puerto Rico legislature, an agency or another competent actor only when the evidence supports the assignment.

For a claimed conflict, describe the actual incompatible obligations or basis for displacement and test interpretations under which both laws operate. For a claimed dependency on the Insular Cases, trace the controlling holding and its use by later courts. Record majority opinions, separate opinions and historical background independently.

### Optional AI and human review

A later model may suggest a structured relation, identify missing evidence or draft a comparison. Pass it identified passages with their surrounding context and allow an explicit abstention. Keep source material isolated from instructions. Record model and prompt versions, input IDs, cited spans, proposed reasoning and alternatives. Reject invented IDs and verify direct quotations against the stored text.

A reviewer checks the complete source, governing date, amendments, exceptions, competing readings and scenario. Save acceptance, rejection or a request for further evidence with reasons. Preserve the original proposal. Reopen dependent reviews when their evidence or assumptions change. Measure retrieval separately from interpretation so a polished paragraph cannot hide a missing source.
