# Purchasing Intelligence

A Streamlit purchasing source explorer with separate Material No / Material Code and Material Name / Drawing No, distinct SAP Code and Description, price evidence, annual volumes, FX and review workflows.

## Install

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Important limitations

- This is a **new integrated baseline**, not a verified merge of prior GitHub ZIPs. Existing repository code and confidential real Excel data were not available to compare.
- The Turkish monthly-purchasing template uses `Malzeme No` as ID and `Malzeme Kodu` as name when both headers coexist, based on the supplied screenshot. Check actual values.
- Annual pivot data cannot be used to infer monthly transactions. Upload monthly source separately; if pivot and monthly totals overlap, do not sum them.
- MSG/EML prices are *review candidates*, not approved offers; no automatic cross-file product linking from name similarity.
- CBD is supported as Excel-layout extraction, not a complete independent arbitrary-format CBD parser.
- FX rates must be verified and entered by the user; no live FX retrieval or default rate.
- Price comparisons show evidence, not automatic savings decisions. Effective dates, units and supplier identity require verification.
- Local SQLite on Streamlit Community Cloud may be ephemeral. Use a persistent database for production.
- `AxiosError: Network Error` during upload is transport-level and cannot be fixed by an Excel parser. Check browser Network tab, Streamlit logs, and upload configuration.
- Screenshots are insufficient to promise 100% matching accuracy. Confirm real headers and values with anonymized test fixtures.

## Test

```bash
python -m unittest discover -s tests -v
```

## GitHub deployment

Upload the **contents** of the ZIP to the repository root, not the ZIP file itself. Set the Streamlit entrypoint to `app.py`. Make a backup branch first. This replaces the existing application and does not preserve undocumented legacy behavior.
