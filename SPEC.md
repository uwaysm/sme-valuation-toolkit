# SPEC.md: SME Valuation Toolkit (DCF and Multiples)

## Purpose
Values a small or medium-sized business several ways and presents the range clearly: a discounted cash flow (DCF) with WACC and terminal value, EBITDA and SDE multiple ranges, and a simple comparable companies/transactions set. A football-field chart shows the valuation range on one page. It demonstrates valuation fundamentals and the ability to explain a valuation range.

Portfolio project by Uways Minty, aimed at search fund (ETA), private equity and boutique M&A analyst and intern roles.

## Stack
- Python 3.11+
- pandas, numpy
- PyYAML for case files
- Plotly (dashboard) and optionally matplotlib
- openpyxl for Excel export, with an embedded chart if practical
- Streamlit
- pytest

## Repository layout
```
Pyproject.toml
.gitignore
README.md
LICENSE
AGENTS.md
SPEC.md
.github/workflows/tests.yml
Cases/sample_sme_valuation.yaml
Data/sample/comparables.csv
Src/sme_valuation/
  __init__.py
  models.py
  dcf.py           # forecasts, WACC, terminal value, enterprise and equity value
  multiples.py     # EBITDA and SDE multiples, comparables summary
  sensitivity.py
  football.py      # football-field data and chart
  excel.py
  cli.py
App/streamlit_app.py
Tests/
```

## Common engineering requirements
- `pyproject.toml`: package `sme_valuation`, Python >= 3.11, dependencies, `dev` extra with pytest, console script `sme-valuation`.
- `src/sme_valuation/`: package modules with type hints.
- `app/streamlit_app.py`: Streamlit UI.
- `.github/workflows/tests.yml`: on push and pull_request, Python 3.11 and 3.12 matrix, `pip install -e ".[dev]"`, `pytest`.
- `tests/`: pytest, fast, offline.
- `.gitignore` already ignores `.venv/`, caches, `exports/`.
- Minimal `README.md` already exists; keep it minimal.

## Sample data (fictional, AUD)
A fictional Perth electrical services business, e.g. "Kestrel Electrical Services Pty Ltd": historical revenue and EBITDA for 3 years, forecast assumptions for 5 years (revenue growth, EBITDA margin, D&A, capex, change in net working capital, tax rate 30%), net debt and cash, owner salary adjustment for SDE. WACC inputs: risk-free rate, equity risk premium, beta, size premium, company-specific risk premium, cost of debt, debt/equity weights. Terminal value: exit EBITDA multiple and/or Gordon growth. Multiples: EBITDA multiple range (e.g. 4.0x–5.5x) and SDE multiple range (e.g. 2.5x–3.5x). A fictional comparables CSV with 6–10 fictional companies/transactions and EV/EBITDA and EV/Revenue multiples.

All sample data must be clearly fictional and labelled as sample data.

## Functional requirements
1. **Forecast.** Project revenue, EBITDA, D&A, EBIT, tax, capex and change in NWC to unlevered free cash flow for each forecast year.
2. **WACC.** CAPM cost of equity including size and company-specific premia; after-tax cost of debt; weighted by target capital structure. Show the build-up.
3. **Terminal value.** Gordon growth and exit multiple methods; check implied multiples/growth for cross-checking.
4. **DCF value.** Discount FCFs and terminal value (mid-year convention optional), enterprise value, less net debt = equity value.
5. **Multiples.** EBITDA and SDE multiple ranges applied to latest or normalised EBITDA/SDE; comparables summary (median, quartiles) to support the ranges.
6. **Football field.** Horizontal range bars for each method (DCF, EBITDA multiples, SDE multiples, comparables) with a reference line for an asking price if provided.
7. **Sensitivities.** WACC × terminal growth, and WACC × exit multiple, for enterprise value.
8. Validate inputs (e.g. WACC must exceed terminal growth) with clear errors.

## Interfaces

### CLI (`sme-valuation`)
```bash
Sme-valuation value --case cases/sample_sme_valuation.yaml --out exports/valuation.xlsx
Sme-valuation value --case cases/sample_sme_valuation.yaml --wacc 0.14 --exit-multiple 5.0
```
Print WACC build-up, DCF enterprise and equity value, multiple-based ranges and the valuation summary.

### Streamlit UI (`app/streamlit_app.py`)
- Sidebar inputs for forecast drivers, WACC components, terminal value method, multiple ranges and asking price.
- KPI cards: DCF enterprise value, equity value, WACC, implied multiples.
- Forecast and FCF table, WACC build-up.
- Football-field chart.
- Sensitivity tables with colour shading.
- Excel download.
- Works offline.

### Excel export
Sheets: Summary / valuation range, Assumptions, Forecast and FCF, WACC, Terminal value, Multiples and comparables, Sensitivities, Football field (data plus chart if practical). Formatted headers, AUD formats, percentages, multiples as "5.0x".

## Tests (pytest)
- FCFF calculation for a known year.
- WACC build-up.
- Gordon growth and exit multiple terminal values.
- Discounting, including mid-year option.
- Equity value bridge.
- SDE and EBITDA multiple ranges.
- Comparables summary statistics.
- Sensitivity table shape and base-case cell equals base value.
- Input validation (WACC <= g).
- Excel export sheets.
- CLI smoke test.

Tests must be fast and need no network.

## Acceptance criteria
- `pip install -e ".[dev]"` works and `pytest -q` passes.
- The CLI and Streamlit UI run offline on the sample data.
- - The football-field chart and sensitivities are produced for the sample case.
- Excel export includes the valuation, sensitivities and football-field data.
- CI workflow passes on GitHub Actions.
- No secrets, emails, phone numbers or 0X Technologies figures anywhere.
