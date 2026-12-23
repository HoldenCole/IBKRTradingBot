"""Build RotationOrders.xlsx — the manual-months order sheet.

One command regenerates the workbook from the latest ledger row:

    python -m src.portfolio.orders_workbook

The user then opens it, picks the risk tier, types the account value and
current holdings, and reads off dollar amounts to trade (IBKR order
entry accepts dollar amounts directly with fractional shares enabled).
The file never carries an account value of its own: the cell is left
empty, the weights always show, and the dollar columns stay blank until
a value is typed in.
The workbook embeds the CURRENT month's resolved weights — regenerate it
each month after the ledger row lands; the screener's output IS the
Data sheet. Interim tool while the automated executor is staged
(AUTOMATION.md); the executor replaces it.
"""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from src.portfolio import daily_guard
from src.portfolio.matrix import MATRIX_VERSION, TIERS
from src.portfolio.paper_logger import LEDGER_PATH, current_allocations, load_ledger, provisional_allocations
from src.regime.quadrant import Quadrant

OUT_PATH = Path(__file__).resolve().parents[2] / "RotationOrders.xlsx"

ARIAL = "Arial"
YELLOW = PatternFill("solid", fgColor="FFFF00")
GREY = PatternFill("solid", fgColor="F2F2F2")
NAVY = PatternFill("solid", fgColor="1F3864")
BLUE = Font(name=ARIAL, size=10, color="0000FF")
GREEN = Font(name=ARIAL, size=10, color="008000")
BOX = Border(*[Side(style="thin", color="BFBFBF")] * 4)
CUR = "$#,##0"
CUR_SIGNED = "$#,##0;($#,##0);-"

BOOK_ROWS = 8      # output rows 12..19
HOLD_ROWS = 10     # holdings rows 12..21
BLOCK = 10         # Data-sheet rows per tier block


def _font(size=10, bold=False, color="000000"):
    return Font(name=ARIAL, size=size, bold=bold, color=color)


WATCH_PATH = Path(__file__).resolve().parents[2] / "paper" / "watch.csv"


def _watch_rows() -> list[dict]:
    import csv
    if not WATCH_PATH.exists():
        return []
    with WATCH_PATH.open() as fh:
        return list(csv.DictReader(fh))


def _mark_to_market() -> "pd.DataFrame | None":
    """Current paper mark-to-market per tier (fail-soft: None on any error)."""
    try:
        import json
        import pandas as pd
        from src.data.yahoo import fetch_yahoo_daily
        from src.portfolio.paper_logger import load_ledger, mark_to_market
        ledger = load_ledger()
        ref = {"SPY"}
        for blob in ledger["allocations"]:
            for alloc in json.loads(blob).values():
                ref.update(alloc)
        px = {t: fetch_yahoo_daily(t, "6mo") for t in sorted(ref)}
        return mark_to_market(ledger, pd.DataFrame(px))
    except Exception:  # noqa: BLE001 - informational sheet must never block the order sheet
        return None


def _monthly_book_returns() -> "list[dict] | None":
    """Each ledger row's books held (daily-rebalanced) over that row's window:
    per-tier return and SPY for the same window. Fail-soft."""
    try:
        import json
        import pandas as pd
        from src.data.yahoo import fetch_yahoo_daily
        from src.portfolio.matrix import TIERS
        from src.portfolio.paper_logger import load_ledger
        ledger = load_ledger().sort_values("logged_at").reset_index(drop=True)
        ref = {"SPY"}
        for blob in ledger["allocations"]:
            for al in json.loads(blob).values():
                ref.update(al)
        px = pd.DataFrame({t: fetch_yahoo_daily(t, "1y") for t in sorted(ref)}).sort_index()
        rets = px.pct_change()
        starts = [pd.Timestamp(d) for d in ledger["logged_at"]]
        out = []
        for i in range(len(ledger)):
            lo = starts[i]; hi = starts[i + 1] if i + 1 < len(ledger) else None
            win = rets.loc[rets.index > lo]
            if hi is not None:
                win = win.loc[win.index <= hi]
            if win.empty:
                continue
            row = {"month": ledger.loc[i, "month"], "quadrant": ledger.loc[i, "quadrant"],
                   "window": f"{win.index[0].date()} to {win.index[-1].date()}",
                   "SPY": float((1 + win["SPY"]).prod() - 1)}
            allocs = json.loads(ledger.loc[i, "allocations"])
            for t in TIERS:
                r = sum(win[a].fillna(0.0) * w for a, w in allocs[t].items())
                row[t] = float((1 + r).prod() - 1)
            out.append(row)
        return out
    except Exception:  # noqa: BLE001
        return None


def _write_watch_sheet(wb, include_mtm: bool) -> None:
    from datetime import date
    ws = wb.create_sheet("Weekly Watch")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "1F3864"
    ws["A1"] = "WEEKLY REGIME WATCH — informational, trades nothing"
    ws["A1"].font = _font(12, bold=True, color="1F3864")
    ws["A2"] = ("Distance of each price to its regime boundary (mean of the prior 9 completed "
                "monthly closes). Provisional = quadrant if the month ended that day. Only the "
                "monthly ledger row rotates money (TESTS.md entry 67).")
    ws["A2"].font = _font(8, color="595959")
    headers = ["Date (UTC)", "SPY vs growth line", "DBC vs inflation line", "Provisional", "In force", "Divergence"]
    for j, h in enumerate(headers, start=1):
        c = ws.cell(row=4, column=j, value=h)
        c.font = _font(9, bold=True); c.fill = GREY; c.border = BOX
    for i, row in enumerate(_watch_rows(), start=5):
        vals = [row["logged_at"][:10], float(row["spy_dist"]), float(row["dbc_dist"]),
                row["provisional"], row["in_force"], "YES" if row["divergence"] == "True" else "no"]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=i, column=j, value=v); c.font = _font(10); c.border = BOX
            if j in (2, 3):
                c.number_format = "+0.0%;-0.0%"
    r0 = 5 + max(1, len(_watch_rows())) + 2
    ws.cell(row=r0, column=1, value=f"Paper ledger mark-to-market (as of {date.today().isoformat()})").font = _font(10, bold=True)
    mtm = _mark_to_market() if include_mtm else None
    if mtm is None or mtm.empty:
        ws.cell(row=r0 + 1, column=1, value="(unavailable this build — rerun with network)").font = _font(9, color="595959")
    else:
        for j, h in enumerate(["Tier", "Since", "Return", "Max drawdown", "Trading days"], start=1):
            c = ws.cell(row=r0 + 1, column=j, value=h)
            c.font = _font(9, bold=True); c.fill = GREY; c.border = BOX
        for i, rec in enumerate(mtm.to_dict("records"), start=r0 + 2):
            vals = [rec["tier"], rec["since"], rec["ret"], rec["maxDD"], int(rec["days"])]
            for j, v in enumerate(vals, start=1):
                c = ws.cell(row=i, column=j, value=v); c.font = _font(10); c.border = BOX
                if j in (3, 4):
                    c.number_format = "+0.00%;-0.00%"
        ws.cell(row=r0 + 2 + len(mtm), column=1,
                value="Daily-rebalanced paper books from each ledger row's logged_at; SPY = buy-and-hold benchmark.").font = _font(8, color="595959")
    # per-month paper books (each ledger row's books over its own window)
    monthly = _monthly_book_returns() if include_mtm else None
    if monthly:
        r1 = ws.max_row + 2
        ws.cell(row=r1, column=1, value="Paper books by ledger month (books as logged, held over each row's window)").font = _font(10, bold=True)
        for j, h in enumerate(["Month", "Quadrant", "CONS", "MOD", "AGG", "VAGG", "SPY", "Window"], start=1):
            c = ws.cell(row=r1 + 1, column=j, value=h); c.font = _font(9, bold=True); c.fill = GREY; c.border = BOX
        for i, rec in enumerate(monthly, start=r1 + 2):
            vals = [rec["month"], rec["quadrant"], rec["CONS"], rec["MOD"], rec["AGG"], rec["VAGG"], rec["SPY"], rec["window"]]
            for j, v in enumerate(vals, start=1):
                c = ws.cell(row=i, column=j, value=v); c.font = _font(10); c.border = BOX
                if 3 <= j <= 7:
                    c.number_format = "+0.00%;-0.00%"
    for col, w in {"A": 34, "B": 18, "C": 20, "D": 13, "E": 12, "F": 11, "G": 11, "H": 26}.items():
        ws.column_dimensions[col].width = w


def build(ledger_path: Path = LEDGER_PATH, out_path: Path = OUT_PATH,
          default_tier: str = "VAGG", include_mtm: bool = True,
          provisional: "str | None" = None, equity: "float | None" = None,
          guard: "daily_guard.Reading | str | None" = None) -> Path:
    """guard: today's 200-day reading, applied to the guarded tiers; a string says why there is none."""
    if provisional:
        from datetime import date as _date
        nxt = (_date.today().replace(day=1) + __import__("datetime").timedelta(days=32)).replace(day=1)
        month, quadrant, allocs, sig = provisional_allocations(nxt)
        bond_trend = sig["tlt_trend_up"]
        version_label = f"{MATRIX_VERSION} — PROVISIONAL {provisional} (ledger row not yet logged)"
    else:
        month, quadrant, allocs, restated = current_allocations(ledger_path)
        bond_trend = daily_guard.row_bond_trend(load_ledger(ledger_path).iloc[-1])
        version_label = MATRIX_VERSION + (" (restated from logged signals)" if restated else "")

    guard_note = None
    guarded = [t for t in TIERS if daily_guard.applies(t, Quadrant[quadrant])]
    if guarded:
        names = " and ".join(guarded)
        if isinstance(guard, daily_guard.Reading):
            allocs = {**allocs, **{t: daily_guard.book(t, Quadrant[quadrant], allocs[t], guard.inside, bond_trend) for t in guarded}}
            guard_note = f"{names} daily check: {guard}"
        else:
            guard_note = f"{names} daily check NOT RUN ({guard or 'no reading given'}): do not trade {names} from this sheet"

    wb = Workbook()
    # no recalc pass is available in the build environment — make Excel
    # compute every formula the moment the file opens
    wb.calculation.fullCalcOnLoad = True

    # ---------------- Data sheet: this month's resolved weights ----------
    data = wb.create_sheet("Data")
    data["H1"], data["H2"], data["H3"] = month, quadrant, version_label
    data["G1"], data["G2"], data["G3"] = "Month", "Quadrant", "Matrix"
    for cells in (("G1", "G2", "G3"),):
        for c in cells:
            data[c].font = _font(9, bold=True)
    for i, tier in enumerate(TIERS):
        base = i * BLOCK + 1
        data.cell(row=base, column=1, value=tier).font = _font(10, bold=True)
        for j, (ticker, weight) in enumerate(allocs[tier].items(), start=1):
            data.cell(row=base + j, column=1, value=ticker).font = _font(10)
            c = data.cell(row=base + j, column=2, value=round(weight, 4))
            c.number_format = "0.00%"
    data.sheet_properties.tabColor = "808080"

    # ---------------- Orders sheet ---------------------------------------
    ws = wb.active
    ws.title = "Orders"
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:I1")
    ws["A1"] = "MONTHLY ORDER SHEET — QUADRANT ROTATION"
    ws["A1"].font = _font(13, bold=True, color="FFFFFF")
    ws["A1"].fill = NAVY
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.merge_cells("A2:I2")
    ws["A2"] = ('="Ledger row: "&Data!$H$1&"  ·  "&Data!$H$2&"  ·  matrix "&Data!$H$3&'
                '"  —  regenerate monthly: python -m src.portfolio.orders_workbook"')
    ws["A2"].font = GREEN
    ws.merge_cells("A3:I3")
    ws["A3"] = ("YELLOW cells are yours: pick the tier, type your total account value, list "
                "current holdings (example rows below show the format — overwrite the 0s). "
                "Weights always show; dollar columns fill in once an account value is entered. "
                "Trade the SELL ALL rows first, then the book.")
    ws["A3"].font = _font(9, color="595959")

    ws["A5"] = "Risk tier"
    ws["A5"].font = _font(10, bold=True)
    ws["C5"] = default_tier
    dv = DataValidation(type="list", formula1='"CONS,MOD,AGG,VAGG"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(ws["C5"])
    ws["A6"] = "Total account value ($)"
    ws["A6"].font = _font(10, bold=True)
    ws["C6"] = equity  # user input, EMPTY by default: no account value is stored in the file
    ws["C6"].number_format = CUR
    ws["A7"] = "Settled cash plus the market value of current rotation positions"   # no leading "=": Excel would read it as a formula
    ws["A7"].font = _font(8, color="595959")
    for c in ("C5", "C6"):
        ws[c].fill = YELLOW
        ws[c].font = BLUE
        ws[c].border = BOX
        ws[c].alignment = Alignment(horizontal="center")
    ws["K5"] = "tier idx"
    ws["K5"].font = _font(8, color="BFBFBF")
    ws["L5"] = '=MATCH($C$5,{"CONS";"MOD";"AGG";"VAGG"},0)'
    ws["L5"].font = _font(8, color="BFBFBF")

    # holdings input table (left)
    ws["A10"] = "Your current holdings"
    ws["A10"].font = _font(10, bold=True)
    for col, header in (("A", "Ticker"), ("B", "Value ($)"), ("C", "Status")):
        c = ws[f"{col}11"]
        c.value = header
        c.font = _font(9, bold=True)
        c.fill = GREY
        c.border = BOX
    prefill = list(allocs[default_tier])  # example rows: this month's book at $0
    for k in range(HOLD_ROWS):
        r = 12 + k
        t = ws.cell(row=r, column=1, value=prefill[k] if k < len(prefill) else None)
        v = ws.cell(row=r, column=2, value=0 if k < len(prefill) else None)
        for c in (t, v):
            c.fill = YELLOW
            c.font = BLUE
            c.border = BOX
        v.number_format = CUR
        s = ws.cell(row=r, column=3)
        s.value = (f'=IF($A{r}="","",IF(COUNTIF($D$12:$D$19,$A{r})>0,'
                   f'"in book","SELL ALL"))')
        s.font = _font(9)
        s.border = BOX

    # target book table (right)
    ws["D10"] = "This month's target book"
    ws["D10"].font = _font(10, bold=True)
    headers = ["Ticker", "Weight", "Target $", "Held $", "Action", "Trade $ (+buy / −sell)"]
    for j, header in enumerate(headers):
        c = ws.cell(row=11, column=4 + j, value=header)
        c.font = _font(9, bold=True)
        c.fill = GREY
        c.border = BOX
    for k in range(BOOK_ROWS):
        r = 12 + k
        idx = f"{k + 1}+($L$5-1)*{BLOCK}+1"
        ws.cell(row=r, column=4).value = (
            f'=IF(INDEX(Data!$A:$A,{idx})=0,"",INDEX(Data!$A:$A,{idx}))')
        ws.cell(row=r, column=5).value = f'=IF($D{r}="","",INDEX(Data!$B:$B,{idx}))'
        ws.cell(row=r, column=5).number_format = "0.00%"
        ws.cell(row=r, column=6).value = f'=IF(OR($D{r}="",$C$6=""),"",ROUND(E{r}*$C$6,0))'
        ws.cell(row=r, column=6).number_format = CUR
        ws.cell(row=r, column=7).value = (
            f'=IF($D{r}="","",SUMIF($A$12:$A$21,$D{r},$B$12:$B$21))')
        ws.cell(row=r, column=7).number_format = CUR
        ws.cell(row=r, column=8).value = (
            f'=IF(OR($D{r}="",$C$6=""),"",IF(F{r}-G{r}>0,"BUY",'
            f'IF(OR((G{r}-F{r})/$C$6>0.05,AND(G{r}>F{r},$M$20>0.01*$C$6)),"SELL","HOLD")))')
        # overweight and underweight dollars; M20 is what the buys lack if the band holds sells back
        ws.cell(row=r, column=13).value = f'=IF(OR($D{r}="",$C$6=""),0,MAX(G{r}-F{r},0))'
        ws.cell(row=r, column=14).value = f'=IF(OR($D{r}="",$C$6=""),0,MAX(F{r}-G{r},0))'
        ws.cell(row=r, column=9).value = (
            f'=IF(OR($D{r}="",$C$6=""),"",IF(H{r}="BUY",F{r}-G{r},'
            f'IF(H{r}="SELL",-(G{r}-F{r}),0)))')
        ws.cell(row=r, column=9).number_format = CUR_SIGNED
        for col in range(4, 10):
            ws.cell(row=r, column=col).border = BOX
            ws.cell(row=r, column=col).font = _font(10)

    ws["D20"] = "Totals"
    ws["D20"].font = _font(10, bold=True)
    ws["F20"] = "=SUM(F12:F19)"
    ws["F20"].number_format = CUR
    ws["I20"] = "=SUM(I12:I19)"
    ws["I20"].number_format = CUR_SIGNED
    ws["M20"] = '=IF($C$6="",0,SUM(N12:N19)-SUMIF(M12:M19,">"&0.05*$C$6)-$C$23-MAX($C$6-SUM($B$12:$B$21),0))'
    ws.column_dimensions["M"].hidden = ws.column_dimensions["N"].hidden = True
    ws["A23"] = "Off-book positions to SELL entirely (left table, SELL ALL rows)"
    ws["A23"].font = _font(10)
    ws["C23"] = '=SUMPRODUCT(($C$12:$C$21="SELL ALL")*$B$12:$B$21)'
    ws["C23"].number_format = CUR
    ws["A24"] = "Cash remainder after all trades"
    ws["A24"].font = _font(10)
    ws["C24"] = '=IF($C$6="","",$C$6-SUM(F12:F19))'
    ws["C24"].number_format = CUR
    ws["A26"] = ("Execution: sells first (SELL ALL rows, then book SELLs), then buys. Limit "
                 "orders near the midpoint; IBKR order entry accepts these dollar amounts "
                 "directly ('Amount in USD') with fractional shares on. Equity ETFs near the "
                 "close; never miss a rotation waiting for the right hour (DEPLOYMENT.md).")
    ws["A26"].font = _font(8, color="595959")
    ws["A27"] = ("The 5pp drift band is built in: overweights inside the band read HOLD, "
                 "unless they are needed to pay for the buys. HOLD/BUY logic matches src/portfolio/order_calc.py, "
                 "which the automated executor also uses.")
    ws["A27"].font = _font(8, color="595959")

    if guard_note:
        ws["A28"] = guard_note
        ws["A28"].font = _font(9, bold=True, color="C00000")

    widths = {"A": 34, "B": 12, "C": 12, "D": 10, "E": 9, "F": 11, "G": 11, "H": 9, "I": 20,
              "K": 8, "L": 6}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    for i in range(1, 10):
        data.column_dimensions[get_column_letter(i)].width = 12

    _write_watch_sheet(wb, include_mtm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tier", default="VAGG", choices=TIERS,
                    help="tier pre-selected in the sheet (dropdown stays editable)")
    ap.add_argument("--no-mtm", action="store_true", help="skip the mark-to-market fetch")
    ap.add_argument("--equity", type=float, default=None,
                    help="optional: pre-fill the account value (default: leave the cell empty)")
    ap.add_argument("--provisional", metavar="LABEL", default=None,
                    help="preview NEXT month's book from current prices (e.g. 'intraday 9/30'); ledger untouched")
    args = ap.parse_args()
    try:
        guard = daily_guard.fetch()
    except daily_guard.GuardUnavailable as exc:
        guard = str(exc)
    path = build(guard=guard, default_tier=args.tier, include_mtm=not args.no_mtm, provisional=args.provisional, equity=args.equity)
    print(f"wrote {path}")
