"""Command-line valuation and optional Excel export."""

import argparse
from pathlib import Path

from .excel import workbook
from .football import aud
from .models import load_case
from .valuation import evaluate


def main() -> None:
    parser = argparse.ArgumentParser(prog="sme-valuation")
    value = parser.add_subparsers(required=True).add_parser("value")
    value.add_argument("--case", type=Path, required=True)
    value.add_argument("--out", type=Path)
    value.add_argument("--wacc", type=float, help="Decimal override, e.g. 0.14")
    value.add_argument(
        "--exit-multiple", type=float, help="Use exit method at this EV/EBITDA multiple"
    )
    args = parser.parse_args()
    try:
        case = load_case(args.case)
        if args.exit_multiple is not None:
            case.exit_multiple = args.exit_multiple
            case.terminal_method = "Exit multiple"
        v = evaluate(case, args.wacc)
        print(case.label, "· AUD")
        print("WACC build-up")
        for label, amount in v.costs.items():
            print(
                f"  {label:<24}",
                f"{amount:.2f}" if label == "Beta" else f"{amount:.3%}",
            )
        print(f"Applied WACC {v.rate:.3%} · {case.terminal_method}")
        print("DCF enterprise value", aud(v.base.enterprise))
        print("Less net debt", aud(case.net_debt))
        print("DCF equity value", aud(v.base.equity))
        print(
            f"Implied exit {v.base.implied_multiple:.2f}x · Implied growth {v.base.implied_growth:.2%}"
        )
        print("Valuation summary · enterprise value ranges")
        for name, low, high in v.ranges.itertuples(index=False):
            print(f"  {name:<22} {aud(low)} – {aud(high)}")
        if args.out:
            if args.out.suffix.lower() != ".xlsx":
                raise ValueError("Output must be an .xlsx workbook")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(workbook(v))
            print("Saved", args.out)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
