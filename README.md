# SME Valuation Toolkit

<!-- INLINE VIDEO URL -->

[![Preview of the SME Valuation Toolkit dashboard](docs/media/demo-preview.gif)](docs/media/demo.mp4)

[▶ Watch the full demo with narration and captions (MP4, 1 min 19 sec)](docs/media/demo.mp4)

*Check a seller's asking price against the cash a small business could generate, what it earns today and what similar businesses are worth.*

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-245777)
[![MIT licence](https://img.shields.io/badge/licence-MIT-00786e)](LICENSE)
[![Tests](https://github.com/uwaysm/sme-valuation-toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/uwaysm/sme-valuation-toolkit/actions/workflows/tests.yml)

## What it does

A seller wants A$3.75 million for a Perth electrical business. What would you offer? The toolkit forecasts how much cash the business could generate and works out what that cash is worth today. This is called a discounted cash flow (DCF) valuation. It also estimates what a buyer might pay as a multiple of annual earnings and checks how similar businesses are valued relative to their earnings and sales. One chart puts all five ranges alongside the asking price.

## Why it matters

- **Tests the asking price.** In the sample, the seller wants A$60,891 more than the cash flow estimate, but the price falls within both ranges based on similar businesses.
- **Shows what could change the offer.** A buyer can see how much the valuation falls if growth slows or investors want a higher return for taking on risk.
- **Shows what the owners' shares are worth.** The toolkit starts with the value of the whole business, subtracts debt and adds back cash.
- **Makes the figures easy to check.** The deal team can review the assumptions, forecast and valuation ranges together in one Excel workbook.

## Screenshots

**The dotted line shows where the A$3.75 million asking price sits across all five valuation ranges.**

![Kestrel dashboard with the asking price inside four bars and above the owner earnings range](docs/img/dashboard.png)

**After deducting A$450,000 of net debt, the owners' shares are worth an estimated A$3.24 million.**

![Cost of capital calculation alongside the steps from forecast cash flows to business and equity value](docs/img/detail.png)

**Annual cash flow after tax and reinvestment is forecast to rise from about A$396,000 in 2026 to A$490,000 in 2030.**

![Five-year cash flow forecast above Kestrel's revenue and earnings for 2023 to 2025](docs/img/forecast.png)

**The two tables show how much the business could be worth under different assumptions about risk, long-term growth and resale price.**

![Colour-coded tables with the current estimates outlined at A$3,689,109 for long-term growth and A$3,851,512 for resale](docs/img/sensitivities.png)

## Results at a glance

Figures from the bundled sample, **Kestrel Electrical Services Pty Ltd, a fictional Perth business**. All amounts are in Australian dollars.

| | Sample business |
| --- | ---: |
| Asking price for the whole business | A$3,750,000 |
| Discount rate (weighted average cost of capital) | 14.225% |
| Business value from discounted cash flow (DCF) | A$3,689,109 |
| Asking price above the DCF estimate | A$60,891 |
| Net debt (debt less cash) | A$450,000 |
| Value of the owners' shares after net debt | A$3,239,109 |
| DCF range across growth and discount rates | A$3,007,705 – A$4,828,420 |
| Business value at 4.0 to 5.5 times earnings (EBITDA) | A$3,128,000 – A$4,301,000 |
| Business value at 2.5 to 3.5 times owner earnings (SDE) | A$2,255,000 – A$3,157,000 |
| Similar businesses, based on earnings | A$3,323,500 – A$3,968,650 |
| Similar businesses, based on revenue | A$3,151,000 – A$3,864,000 |

In the demo, allowing for more risk raises the discount rate from 14.225% to 14.975% and lowers the estimated business value from A$3,689,109 to A$3,462,700.

*The sample business and all its figures are fictional and for demonstration only.*

## Key features

- **Cash flow forecast.** Adjust sales growth, profit margins and reinvestment to see how much cash the business could generate each year.
- **Two ways to value the business beyond the forecast.** Assume cash flow keeps growing at a steady rate or estimate a sale price as a multiple of the final year's earnings.
- **Two measures of earnings.** Use earnings before interest, tax, depreciation and amortisation (EBITDA) or add an owner adjustment to estimate seller's discretionary earnings (SDE).
- **Market comparison.** Compare the asking price with five valuation ranges on a single chart, including two based on eight fictional businesses.
- **What-if tables.** Vary the discount rate alongside long-term growth or the sale price as a multiple of earnings.
- **Formatted Excel workbook** with eight sheets.
- **Works offline** with no accounts, API keys or paid services.

---

## For developers

### Quickstart

Use Python 3.11 or newer and run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
sme-valuation value --case cases/sample_sme_valuation.yaml --out exports/valuation.xlsx
streamlit run app/streamlit_app.py
```

### Command line

```bash
sme-valuation value --case cases/sample_sme_valuation.yaml --out exports/valuation.xlsx
sme-valuation value --case cases/sample_sme_valuation.yaml --wacc 0.14 --exit-multiple 5.0
```

The CLI prints the weighted average cost of capital (WACC) calculation, enterprise and equity values, implied exit multiple and growth rate, and all five valuation ranges. Use `--out` to save an Excel workbook. The second example overrides the discount rate at 14% and switches to a sale at 5.0 times final-year EBITDA.

### Case file and comparables

[`cases/sample_sme_valuation.yaml`](cases/sample_sme_valuation.yaml) contains three years of revenue and EBITDA, a five-year forecast, debt, cash, the owner adjustment, the asking price, financing assumptions, terminal value settings and earnings multiples. Enter amounts in AUD and rates as decimals (0.055 for 5.5%). The optional asking price is for the whole business.

The `comparables` path is relative to the case file. [`data/sample/comparables.csv`](data/sample/comparables.csv) has one row per company. Put the company name in the first column, followed by `EV/EBITDA` and `EV/Revenue`. Both enterprise value (EV) multiples must be positive.

### Modelling conventions

- Free cash flow to the firm equals operating profit after tax plus depreciation and amortisation, less capital expenditure and the increase in net working capital. Tax applies only to positive operating profit.
- WACC weights the required return on equity and the after-tax cost of debt. The equity calculation includes premiums for size and company-specific risk.
- Terminal value uses either Gordon growth (cash flow growing at a constant rate indefinitely) or an exit multiple of final-year EBITDA. WACC must exceed terminal growth.
- Cash flows are discounted from year-end by default. Mid-year discounting brings operating cash flows forward by half a year, including those beyond the forecast under Gordon growth. An exit sale stays at year-end.
- Enterprise value equals the present value of forecast cash flows plus the present value of the terminal value. Equity value equals enterprise value less debt plus cash.
- The DCF bar spans the lowest and highest values in the selected 5 × 5 sensitivity table. Earnings multiples use the latest historical year. Peer ranges apply the 25th and 75th percentile multiples to the latest EBITDA or revenue.

### Excel export

The eight sheets are Summary, Assumptions, Forecast and FCF, WACC, Terminal value, Multiples and comparables, Sensitivities and Football field.

### Project layout

```
src/sme_valuation/   models, dcf, multiples, sensitivity, valuation, football, excel, cli
app/                 Streamlit dashboard
cases/               sample valuation case
data/sample/         fictional comparable companies
scripts/             demo recorder and screenshot capture
tests/               pytest suite
```

### Tests and CI

```bash
pytest -q
```

42 offline tests cover the forecast, WACC, terminal values, discounting, equity value, multiples, comparables, sensitivities, input validation, the chart, Excel export, CLI, dashboard and demo. GitHub Actions runs the suite on Python 3.11 and 3.12.

### Demo video

`python scripts/record_demo.py` records the narrated walkthrough to `docs/media/demo.mp4` and `docs/media/demo-preview.gif` using Playwright, Piper TTS and FFmpeg. Use `--voice` to specify a local Piper model (`.onnx`). With the dashboard running, `python scripts/capture_screenshots.py <app-url>` refreshes the screenshots.

## Licence

[MIT licence](LICENSE) © 2026 Uways Minty · [Project on GitHub](https://github.com/uwaysm/sme-valuation-toolkit)
