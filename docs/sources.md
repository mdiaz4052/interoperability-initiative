# Source register and reproduction guide

## Material used in the pilot

| Source | What is used | Limit |
| --- | --- | --- |
| [OGP, Ley 64-2021](https://bvirtualogp.pr.gov/ogp/Bvirtual/leyesreferencia/PDF/64-2021.pdf#page=4) | Article 2 opening and (d), printed p. 4, revision 2024-08-29, in Spanish | The compilation carries an editorial notice on p. 16. Verify the enacted law and amendments for the relevant date. The URL may be updated in place. |
| [GovInfo, § 15002](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap144-subchapI-partA-sec15002.htm), [§ 15043](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap144-subchapI-partC-sec15043.htm), [§ 1382c](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap7-subchapXVI-partA-sec1382c.htm) | Selected Title 42 passages, 2024 edition, in English | Fixed federal edition for a reproducible example. The two jurisdictions' publications need separate currency checks. |
| [GAO-14-31](https://www.gao.gov/products/gao-14-31) | [Program-level labels](../benchmarks/gao-14-31/), Figure 3, printed pp. 15–21 | The report compares selected programs under assumptions made in 2014. |
| [House USLM guide](https://uscode.house.gov/download/resources/USLM-User-Guide.pdf) | Structural conventions illustrated in [synthetic XML](../tests/fixtures/uslm.xml) | Title 999 is invented. See [M1](m1-results.md) for Title 42. |

[legislation.json](../examples/legislation.json) contains manually transcribed passages. Bracketed ellipses identify omissions within a passage. Layout and link formatting were removed. Open the full authorities before citing them. A publication year alone cannot establish that provisions were simultaneously effective.

## Acquiring additional material

| Publisher | Suitable use | Next check |
| --- | --- | --- |
| [Office of the Law Revision Counsel](https://uscode.house.gov/download.html) | Download a dated U.S. Code release in USLM XML. | Preserve the full release description, including excluded laws, and look for pending amendments. |
| [GovInfo](https://www.govinfo.gov/developers) | Compare annual code editions, public laws, Statutes at Large and regulation collections. | Record the collection, package or granule, publication date and stable link. |
| [Congress.gov API](https://api.congress.gov/) | Monitor bills and legislative actions. | Separate proposals, enrolled text, enactments and effective dates. |
| [OGP Biblioteca Virtual](https://bvirtualogp.pr.gov/ogp/Bvirtual/Pages/default.aspx) | Locate Spanish compilations with incorporation histories. | Check the revision notice, original language, coverage, document layout and access terms. |
| [Departamento de Estado](https://bibliotecavirtual.estado.pr.gov/) | Trace individual Puerto Rico enactments. | Verify document identity and gaps in year coverage against other official records. |
| [Oficina de Servicios Legislativos](https://www.oslpr.org/) | Locate legislative history and translations. | Identify the version and authority of each text and request a data export if needed. |
| [LexJuris](https://www.lexjuris.org/policy.asp) and [Justia](https://law.justia.com/codes/puerto-rico/) | Discover citations for follow-up with primary sources. | Verify permission before bulk access or redistribution. A visible page does not establish permission to republish a database or its annotations. |

No Puerto Rico bulk API, complete LPRA collection or right to redistribute a private compilation is assumed. Keep original documents and manifests in the ignored local `data/` directory. Before publishing a sample, establish how it may be shared. Preserve the publisher's language. Store translations and editorial notes separately.

## Try the XML path offline

The reader accepts a trusted, unpacked House USLM title file in the `http://xml.house.gov/schemas/uslm/1.0` namespace. From the repository root, run the following with the included fixture.

```sh
python -m interop uslm tests/fixtures/uslm.xml --source urn:example:title999 --edition synthetic > units.json
python -m interop scan units.json --json
```

Expect two units, including one without hits. The XML reader retains subdivision labels, joins inline text and skips selected editorial, quoted, repealed and reserved material. It collapses whitespace and flattens tables. It does not reconstruct historical law, resolve relative hyperlinks or preserve printed page geometry. The CLI holds the resulting units in memory. Process one file at a time for the pilot.

For a real release, substitute the local XML path, exact HTTPS source URL and publisher's full release description. Use an edition-specific URL where available. The imported unit IDs contain the SHA-256 of the unpacked file. Comparing hashes across operating systems requires the same original bytes. The [test fixture](../tests/fixtures/uslm.xml) is pinned to LF in Git.

## Reproduce M1

Use Python 3.11 or newer at the repository root. On Windows, use `.venv/Scripts/python.exe` in place of `python` after creating a virtual environment. On macOS and Linux use `.venv/bin/python`. The scanner, claims demo, GAO scorer and House reader still work with the standard library.

```sh
python -m venv .venv
# Activate the environment or use its interpreter as described above.
python -m pip install -r requirements-pdf.txt
python -m unittest discover -s tests -v
```

### Acquire the pinned originals

```sh
python -m interop acquire sources/ley64.json --archive
python -m interop acquire sources/title42.json
```

The first command explicitly requests the [archived OGP PDF](https://web.archive.org/web/20250612190140id_/https://bvirtualogp.pr.gov/ogp/Bvirtual/leyesreferencia/PDF/64-2021.pdf). Omit `--archive` to try the publisher directly. Both routes must match the same [PDF pin](../sources/ley64.json). The [House pin](../sources/title42.json) identifies the ZIP and the XML inside it. Each download allows three attempts for transient failures, a 30-second socket timeout and pauses of one and two seconds. The tool never switches providers by itself.

For files already on disk, replace the corresponding download command with a local import. The federal input here is the original ZIP.

```sh
python -m interop acquire sources/ley64.json --local 64-2021.pdf
python -m interop acquire sources/title42.json --local title42.zip
```

The cache in `data/` stores originals and acquisition receipts by SHA-256. A local receipt records import time and leaves the original download time unknown. A cache hit verifies size and digest without contacting the publisher. Use `--refresh` for a new fetch. A mismatch stops the import and preserves the previous verified bytes. For another edition, inspect the original independently and create a separate source specification with its own size, hashes, identity, URL and printed or release metadata. Use trusted originals.

### Extract and inspect offline

```sh
python -m interop reproduce sources/ley64.json sources/title42.json
python -m interop evidence runs/m1 research/m1/selection.json
```

Give additional release specifications after the first ZIP specification to index multiple editions. Use `--cache` on acquisition and extraction to change the cache directory. Use a fresh `--out` directory for a different run and pass that directory to `evidence`. Regenerate the evidence after changing inputs.

| Output in `runs/m1/` | What to inspect |
| --- | --- |
| `sources.json`, `summary.json` | Original hashes, observed retrieval route, extraction versions, counts and warnings |
| `puerto-rico.json` | Raw page strings, excluded lines, article headings, subdivisions and mappings |
| `sections.jsonl`, `exceptions.json` | One JSON object per retained section with spans, embedded references and geographic candidates, plus a separate ledger of skipped sections and repeated identifiers |
| `relationships.json` | Every PR body passage, including zero-hit passages, and its citation spans and candidates |
| `evidence.json`, `evidence.md` | Selected passages, joined sections and separately requested federal checks |

PDF page and line numbers start at one. To reproduce a mapped line, take `pages[page-1].splitlines()[line-1]`, normalize to NFC and collapse whitespace. The result equals `text[start:end]` in the enclosing heading or passage. Lines are joined with a single space. USLM span offsets count Unicode code points in the normalized section body. A definition's `span_index` points to its enclosing subdivision. All text offsets start at zero and exclude the end.

### Check the 2024 annual edition and falsify the joins

The first command separately caches the three [pinned GovInfo HTML files](../research/m1/govinfo.json). The second runs offline against one House release and the generated evidence. It writes `checks.json` and stops with an error on a mismatch.

```sh
python -m research.m1.verify --acquire
python -m research.m1.verify
```

The check isolates GovInfo's statute field, removes linked numeric superscripts and HTML markup, decodes entities and compares the bodies after folding curly quotes and removing whitespace. It repeats the selected joins first without each target and then with both real editions. The comparison never supplies text to the extraction run.

Compare your results with the [published packet](../research/m1/evidence.md) and [measurements](m1-results.md). Retrieval timestamps and the route used to acquire files can vary. Full runs and original files stay out of Git.
