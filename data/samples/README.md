# Synthetic ETL samples

`agreements_demo.csv` and `agreements_demo.xlsx` contain deterministic,
demonstration-only agreement records. They deliberately mix:

- valid records;
- a duplicate business key;
- missing and invalid identifiers;
- missing, negative, and Brazilian-formatted monetary values;
- multiple and invalid date formats;
- divergent municipality spelling;
- an inert formula-like value used to test upload defenses;
- an unsupported status and a missing agency.

No financial row represents a real government agreement or transfer. The files
are regenerated from the same source data with:

```powershell
Set-Location backend
uv run municipaldata-generate-samples
```

Their publication hashes and the public IBGE snapshot provenance are recorded in
`docs/PUBLICATION_CHECKLIST.md`.
