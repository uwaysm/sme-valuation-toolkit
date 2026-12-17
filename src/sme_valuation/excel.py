"""Formatted, self-contained Excel snapshot with numeric cells and a range chart."""

from collections.abc import Iterable
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .valuation import Valuation

AUD = '"A$"#,##0;[Red]("A$"#,##0);"–"'
PCT = "0.000%"
MULT = '0.00"x"'


def table(
    sheet: Worksheet, headers: list, rows: Iterable, formats: list[str] | None = None
) -> int:
    """Append a banded table and return the header row."""
    start = sheet.max_row + 2
    for i, row in enumerate([headers, *rows]):
        for j, value in enumerate(row, 1):
            cell = sheet.cell(start + i, j, value)
            if isinstance(value, str):
                cell.data_type = "s"
            cell.fill = PatternFill(
                "solid",
                fgColor="096D64" if not i else ("EEF5F6" if i % 2 else "FFFFFF"),
            )
            cell.font = Font(
                name="Calibri",
                size=11,
                bold=not i,
                color="FFFFFF" if not i else "19364A",
            )
            if i and formats:
                cell.number_format = formats[j - 1]
            sheet.column_dimensions[get_column_letter(j)].width = max(
                20, 34 if j == 1 else 20
            )
    return start


def pairs(sheet: Worksheet, title: str, rows: list[tuple]) -> None:
    """Write mixed-unit metrics with an individual format per value."""
    start = table(
        sheet, [title, "Value"], [(k, v) for k, v, _ in rows], ["General", "General"]
    )
    for i, (_, _, fmt) in enumerate(rows, 1):
        sheet.cell(start + i, 2).number_format = fmt


def workbook(v: Valuation) -> bytes:
    """Render the same analysis used on screen to an in-memory XLSX file."""
    book = Workbook()
    book.remove(book.active)
    case, base = v.case, v.base

    def page(title: str) -> Worksheet:
        ws = book.create_sheet(title)
        ws.freeze_panes = "B4"
        ws.sheet_view.showGridLines = False
        ws.sheet_format.defaultRowHeight = 19
        ws.merge_cells("A1:F1")
        cell = ws["A1"]
        cell.value = f"{title}  |  {case.label}  |  AUD"
        cell.data_type = "s"
        cell.fill = PatternFill("solid", fgColor="16334B")
        cell.font = Font(size=13, bold=True, color="FFFFFF")
        cell.alignment = Alignment(vertical="center")
        ws.row_dimensions[1].height = 30
        return ws

    summary = page("Summary")
    pairs(
        summary,
        "DCF valuation",
        [
            ("Terminal method", case.terminal_method, "General"),
            ("Applied WACC", v.rate, PCT),
            ("PV of forecast FCFF", base.pv_flows, AUD),
            ("PV of terminal value", base.pv_terminal, AUD),
            ("Enterprise value", base.enterprise, AUD),
            ("Less net debt", case.net_debt, AUD),
            ("Equity value", base.equity, AUD),
            ("Asking price (EV)", case.asking_price, AUD),
        ],
    )
    table(summary, list(v.ranges), v.ranges.values.tolist(), ["General", AUD, AUD])
    summary.append([])
    summary.append(
        [
            "DCF spans the selected sensitivity grid. Peer ranges use the first and third quartiles."
        ]
    )

    ws = page("Assumptions")
    f = case.forecast
    pairs(
        ws,
        "Input",
        [
            ("Debt", case.debt, AUD),
            ("Cash", case.cash, AUD),
            ("Owner adjustment", case.owner_adjustment, AUD),
            ("Years", f.years, "0"),
            ("Revenue growth", f.growth, PCT),
            ("EBITDA margin", f.margin, PCT),
            ("D&A / revenue", f.depreciation, PCT),
            ("Capex / revenue", f.capex, PCT),
            ("Change in NWC / revenue", f.change_nwc, PCT),
            ("Tax rate", f.tax, PCT),
            ("Mid-year discounting", case.mid_year, "General"),
            ("Terminal growth", case.terminal_growth, PCT),
            ("Exit multiple", case.exit_multiple, MULT),
        ],
    )
    table(
        ws,
        ["Financial year", "Revenue", "EBITDA"],
        [(a.year, a.revenue, a.ebitda) for a in case.history],
        ["0", AUD, AUD],
    )

    table(
        page("Forecast and FCF"),
        list(v.flows),
        v.flows.itertuples(index=False),
        ["0"] + [AUD] * 8,
    )
    pairs(
        page("WACC"),
        "Cost of capital",
        [(key, val, "0.00" if key == "Beta" else PCT) for key, val in v.costs.items()]
        + [("Applied WACC", v.rate, PCT)],
    )
    ws = page("Terminal value")
    table(
        ws,
        [
            "Method",
            "Terminal EV",
            "PV of terminal EV",
            "Enterprise value",
            "Equity value",
        ],
        [
            (name, d.terminal, d.pv_terminal, d.enterprise, d.equity)
            for name, d in v.scenarios.items()
        ],
        ["General"] + [AUD] * 4,
    )
    pairs(
        ws,
        "Cross-checks",
        [
            ("Gordon implied EV/EBITDA", base.implied_multiple, MULT),
            ("Exit implied growth", base.implied_growth, PCT),
        ],
    )

    ws = page("Multiples and comparables")
    table(
        ws,
        list(v.market),
        v.market.values.tolist(),
        ["General", AUD, MULT, MULT, AUD, AUD],
    )
    table(ws, list(v.stats), v.stats.values.tolist(), ["General", MULT, MULT, MULT])
    table(ws, list(v.peers), v.peers.values.tolist(), ["General", MULT, MULT])

    ws = page("Sensitivities")
    for method, grid in v.grids.items():
        start = table(
            ws,
            [f"WACC / {method}", *grid.columns],
            grid.itertuples(name=None),
            [PCT] + [AUD] * 5,
        )
        for cell in ws[start][1:6]:
            cell.number_format = PCT if method == "Gordon growth" else MULT
        ws.conditional_formatting.add(
            f"B{start + 1}:F{start + 5}",
            ColorScaleRule(
                start_type="min",
                start_color="FAD9B8",
                mid_type="percentile",
                mid_value=50,
                mid_color="FFFFFF",
                end_type="max",
                end_color="86D7C4",
            ),
        )
        ws.cell(start + 3, 4).font = Font(bold=True)

    ws = page("Football field")
    ranges = v.ranges.assign(Span=v.ranges.High - v.ranges.Low)
    start = table(ws, list(ranges), ranges.values.tolist(), ["General", AUD, AUD, AUD])
    chart = BarChart()
    chart.type = "bar"
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.title = "Enterprise value ranges (AUD)"
    chart.legend = None
    chart.width, chart.height = 23, 10
    end = start + len(ranges)
    for col in (2, 4):
        chart.add_data(
            Reference(ws, min_col=col, min_row=start, max_row=end),
            titles_from_data=True,
        )
    chart.set_categories(Reference(ws, min_col=1, min_row=start + 1, max_row=end))
    chart.series[0].graphicalProperties.noFill = True
    chart.series[0].graphicalProperties.line.noFill = True
    chart.series[1].graphicalProperties.solidFill = "096D64"
    ws.add_chart(chart, "A11")
    buf = BytesIO()
    book.save(buf)
    return buf.getvalue()
