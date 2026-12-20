# GAO-14-31 · Historical program benchmark

Can an analysis recover the effects on 29 programs that GAO anticipated in
2014 under its Puerto Rico statehood scenario? [programs.csv](programs.csv)
records the reference answers at the **program** level.

**En español.** Los 29 renglones recogen las proyecciones de la GAO en 2014
bajo el supuesto de que Puerto Rico terminaría recibiendo el mismo trato que
los estados. La GAO dejó abierta la cuestión de si la ley exigiría esa
igualdad en cada programa. Para determinar qué leyes habría que enmendar
hoy, hace falta un análisis separado. Véase el
[resumen oficial en español](https://www.gao.gov/products/gao-14-301).

## How to check a row

[GAO-14-31](https://www.gao.gov/products/gao-14-31) was published March 4,
2014 and publicly released March 31. We manually mapped the categories on
[page 1 of the highlights](https://www.gao.gov/assets/gao-14-31-highlights.pdf#page=1)
to [Figure 3 of the report](https://www.gao.gov/assets/gao-14-31.pdf#page=23).
The report summarizes the categories on printed page 14. Figure 3 lists
the programs, historical authorities and anticipated effects on printed
pages 15–21, with notes through page 22.

| CSV field | Meaning |
| --- | --- |
| `id` | Project identifier derived from the Figure 3 row number. For example, `gao-07` is row 7. |
| `program` | Short English name. Use the ID to join records across translations or name changes. |
| `group` | Project code for GAO's historical assessment, defined below. |
| `printed_page` | Printed report page containing the row. Add 8 for the PDF viewer page number. |

| Group | Count | Meaning under GAO's scenario |
| --- | ---: | --- |
| `likely_change` | 11 | GAO anticipated a change to the program. |
| `indirect_eligibility` | 3 | Rules would likely stay the same, while changes to other benefits could affect who qualifies. |
| `likely_unchanged` | 15 | GAO expected the program to continue substantially as before. |

For example, compare Section 8 tenant-based assistance (`gao-13`, p. 18)
with the Public Housing Operating Fund (`gao-25`, p. 21). Both rows cite
42 U.S.C. § 1437a(b)(6) and (7). GAO identified a possible effect on
Section 8 eligibility because SSI and TANF payments count as income.
It anticipated no change to the operating fund. A shared citation alone
cannot distinguish those outcomes.

## Scope and evaluation

[Appendix I, pp. 36–38](https://www.gao.gov/assets/gao-14-31.pdf#page=44)
explains program selection and the assumption of eventual equal treatment.
Fiscal year 2010 obligations determine the row order. Individual spending
estimates use different years. GAO left open whether equal treatment was
legally required for a particular program. The report allows for exceptions
in admission legislation. Classifying a program as likely to change leaves
both the mechanism and the need for an amendment open.

1. For a historical evaluation, record each input's version and applicable
   date. Keep the reference labels and GAO's conclusions out of the inputs.
2. Before comparing with the CSV, save one prediction per ID, its supporting
   citations and rationale, or an explicit abstention. Check the evidence
   independently of whether the label matches.
3. Report coverage out of 29, abstentions and the confusion matrix by group.
   If testing current law, record changes since 2014 separately and explain
   any differences. The 29 selected programs cannot establish coverage of
   the entire U.S. Code.

Run `python -m unittest discover -s tests -p "test_gao.py"` from the repo
root to check the reference data. These tests measure the integrity of the
CSV. Evaluating an analysis system requires independent predictions.

## Score independent predictions

Save a UTF-8 CSV as `predictions.csv` with exactly two columns. This example
shows how to record a deliberate abstention.

```csv
id,prediction
gao-07,abstain
```

Use one of the three group codes above or `abstain` once per ID. Keep
supporting citations and rationale in a separate file keyed by the same IDs.
From the repository root, run

```sh
python benchmarks/gao-14-31/score.py predictions.csv
```

The JSON reports `correct` out of `total` (29), `covered` and the fraction
`coverage`. Missing IDs and explicit abstentions are listed separately. Both
count in the abstention column of the confusion matrix, whose rows are GAO
groups and columns are predictions. Duplicate IDs, unknown IDs, invalid
labels and the reference CSV header cause an error.
