# Source register and reproduction guide

## Material used in the pilot

| Source | What is used | Limit |
| --- | --- | --- |
| [OGP, Ley 64-2021](https://bvirtualogp.pr.gov/ogp/Bvirtual/leyesreferencia/PDF/64-2021.pdf#page=4) | Article 2 opening and (d), printed p. 4, revision 2024-08-29, in Spanish | The compilation carries an editorial notice on p. 16. Verify the enacted law and amendments for the relevant date. The URL may be updated in place. |
| [GovInfo, § 15002](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap144-subchapI-partA-sec15002.htm), [§ 15043](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap144-subchapI-partC-sec15043.htm), [§ 1382c](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap7-subchapXVI-partA-sec1382c.htm) | Selected Title 42 passages, 2024 edition, in English | Fixed federal edition for a reproducible example. The two jurisdictions' publications need separate currency checks. |
| [GAO-14-31](https://www.gao.gov/products/gao-14-31) | [Program-level labels](../benchmarks/gao-14-31/), Figure 3, printed pp. 15–21 | The report compares selected programs under assumptions made in 2014. |
| [House USLM guide](https://uscode.house.gov/download/resources/USLM-User-Guide.pdf) | Structural conventions illustrated in [synthetic XML](../tests/fixtures/uslm.xml) | Title 999 is invented. Complete real title files still require testing. |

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

## Manifest for a real acquisition

Keep a small manifest per original. The following fields describe the next ingestion milestone and are separate from the scanner's current unit format.

```json
{
  "publisher": "publisher name",
  "source_url": "https://example.org/edition/document",
  "retrieved_utc": "YYYY-MM-DDThh:mm:ssZ",
  "edition": "as printed, including exclusions",
  "language": "es-PR",
  "effective_from": null,
  "effective_to": null,
  "sha256_original": "compute on the original bytes",
  "access_and_reuse": "record the basis for access and sharing",
  "extraction": "method, version and page or XML path",
  "verification": "pending"
}
```

If a newer download differs, retain both versions and review affected units. For OCR, record the page and regions that required correction. Never silently fill a missing article, translate a defined term or convert a legislative proposal into operative law.
