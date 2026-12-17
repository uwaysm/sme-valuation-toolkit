# SME Valuation Toolkit (DCF and Multiples)

Value a business offline in AUD using discounted cash flow, earnings multiples and comparables, with a football-field chart, sensitivities and Excel export.

Run from the repository root with Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
sme-valuation value --case cases/sample_sme_valuation.yaml --out exports/valuation.xlsx
sme-valuation value --case cases/sample_sme_valuation.yaml --wacc 0.14 --exit-multiple 5.0
streamlit run app/streamlit_app.py
```
