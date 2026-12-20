# Interoperability Initiative

**Which provisions would need attention if Puerto Rico became a state, who could act, and why?**

This public research project compares Puerto Rican and federal law at the level of individual provisions. Its first tool finds citations, definitions, exceptions and geographic language in English and Spanish. Each match stays attached to its wording, source and edition so a reader can check the proposed connection.

[Guía en español](docs/inicio.md) · [Design](docs/design.md) · [Roadmap](docs/roadmap.md) · [Sources](docs/sources.md)

## See the first comparison

[Open the bilingual evidence report](examples/legislation.md) and the [worked review](examples/review.md). They illustrate two ways a search for **Puerto Rico** can mislead a reader.

| Passage | What a search finds | What to check next |
| --- | --- | --- |
| Ley 64-2021, art. 2 → 42 U.S.C. § 15002(28) | Puerto Rico appears inside an inclusive definition of “State.” | How far does that definition reach? Find its scope and any exceptions. |
| 42 U.S.C. § 1382c(e), SSI | A fixed count of states appears without naming Puerto Rico. | Follow the residence rule, other definitions and applicable exceptions. |

These examples use five short, manually selected excerpts from 2024 publications. They demonstrate retrieval. Which laws would require amendment remains an open research question, including the possibility that no change is needed.

## Reproduce the links from the original documents

The [M1 evidence report](research/m1/evidence.md) follows both Article 2 citations from the Spanish PDF into a full House Title 42 release. It also shows the SSI definition found independently of those links. [Results and limitations](docs/m1-results.md) include a comparison with three GovInfo 2024 sections and tests with missing and competing editions.

Follow the [source guide](docs/sources.md#reproduce-m1) to download verified files or import local copies. The PDF reader is optional. Only acquisition needs network access after installation.

## Run locally

Use Python 3.11 or newer from the repository root. The pilot runs offline with the standard library. On Windows, `py -3` can replace `python` when it selects a supported version.

```sh
python -m interop scan examples/legislation.json
python -m interop scan examples/legislation.json --json
python -m interop scan examples/claims.json --profile claims
python -m unittest discover -s tests -v
```

The [second example](examples/claims.md) uses a fictional claim and three invented descriptions of a temperature sensor and valve. Watch what changes when the probe moves downstream, or when the sentence says there is **no** sensor. The same code locates the words. A reader still has to evaluate the relation.

## Project map

| Path | What is there |
| --- | --- |
| [interop/](interop/) | Source acquisition, OGP and House USLM readers, scanner, reports and two rule profiles |
| [sources/](sources/) and [research/m1/](research/m1/) | Source pins, observed provenance, selected evidence and comparison checks |
| [schemas/](schemas/) | Versioned JSON input format |
| [examples/](examples/) | Editable inputs, reproducible reports and an illustrative human review exercise |
| [benchmarks/gao-14-31/](benchmarks/gao-14-31/) | 29 historical program assessments from GAO, with page references and evaluation guidance |
| [docs/](docs/) | System design, research method, source register and next experiments |
| [tests/](tests/) | Offline unit, integration and data integrity checks |

**Current limits.** One OGP compilation and one Title 42 release establish feasibility. The rules have no general accuracy estimate. They leave legal effect and the applicable edition for a reviewer. The [roadmap](docs/roadmap.md) describes the next evaluation.

## Contributing

A useful first contribution is one publicly verifiable passage that the scanner missed or mislabeled. Include the URL, edition, pinpoint, observed result and expected result. Add a small test when possible. For legal analysis, use the [review template](docs/review-template.md) and identify contrary evidence. English and Spanish are welcome.

Keep private information, nonpublic applications, unpublished work product, API keys and restricted databases out of this public repository. The examples use short excerpts with attribution or invented text. The project is independent research and does not speak for a government agency. A project license has yet to be selected.
