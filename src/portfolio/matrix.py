"""Playbook matrix v19 — locked allocation per (risk tier, quadrant).

Design rules (PORTFOLIOS.md): MOD defines WHAT each regime owns; CONS
dilutes with cash; AGG/VAGG escalate octane only. v3 changes (validated
on both the 2007-2026 and 1987-2007 samples):

- S (stagflation) cells: cash + TREND-CONDITIONAL DURATION — the
  COND_DURATION placeholder resolves to TLT when TLT is above its
  10-month SMA (growth-scare stagflation) and to SHY otherwise
  (inflation-shock stagflation). Gold removed (negative both eras).
- R (reflation) cells: cross-sectional momentum tilt — the cell's
  commodity trio is reweighted 45/32.5/22.5 by trailing 6-month
  momentum at resolution time.

v4 change (validated on both eras, no pre-2007 degradation):
- D (deflation) cells: gold raised to 25-30% (gold earned +25%/+31%
  annualized in D-months in the two samples) and a 10-15% equity
  rebound slice added (positive in both eras); duration stays
  UNCONDITIONAL — the trend filter was tested and rejected for D
  (70-96% of D-months already have bonds trending up).

v5 change (two-sample short screen, PORTFOLIOS.md):
- D cells gain a SHORT_OIL sleeve in MOD (10%), AGG and VAGG (15%),
  funded from TLT. Oil is the only asset negative in absolute terms in
  a regime in BOTH eras (USO -43%/yr modern D-months, GSCI negative
  pre-2007); D-classification itself requires commodities below their
  10-month SMA, so the short is the trend filter's short side and is
  self-limiting (an oil spike flips the regime out of D). CONS stays
  long-only.
- INCLUDE_SHORTS is the global on/off switch for the whole short book —
  this sleeve and any future validated short resolves through it. OFF
  reverts every short placeholder to its long fallback (TLT), restoring
  the v4 cells exactly.
- Margin-free implementation: each short resolves to a 2x inverse ETF
  at HALF the sleeve weight plus SHY for the remainder (10% short oil
  -> 5% SCO + 5% SHY), so the ledger marks to market with real ETFs.

v6 change (stagflation sub-sector short screen, PORTFOLIOS.md):
- S cells gain a SHORT_ENERGY sleeve in MOD (10%), AGG and VAGG (15%),
  funded from the cash leg. Energy equities are the only sub-sector
  (besides semis, which failed the impact test) negative in absolute
  terms in S-months in BOTH eras, underperforming the broad market by
  ~13pp/yr in each — sector alpha, not a disguised market short (broad
  US index shorts are banned by standing user rule). Implementation:
  ERY (2x inverse S&P Energy) at half weight. Fallback when shorts are
  OFF: SHY, restoring the v5 long-only S cells exactly. CONS stays
  long-only.

v7 change (bottom-signal round two, PORTFOLIOS.md):
- Washout-conditional D rebound slice: when sector breadth is washed
  out (<25% of the 18-sector universe above its own 10m SMA at
  month-end — the first bottom signal to pass BOTH eras), the D-cell
  equity slice grows by up to 10pp, funded from TLT, in MOD/AGG/VAGG
  only (CONS keeps its drawdown mandate untouched). VAGG's shift caps
  at its TLT weight (5pp). Fail-closed: breadth unknown -> standard
  cell. Signal is month-end-observed; no intra-month machinery.

All tickers are real ETFs so the paper ledger marks to market without
simulation. The IBS options overlay is a separate sleeve, not part of
this rotation ledger.

v8 change (reflation tension study, PORTFOLIOS.md entry 69):
- AGG Reflation cell re-places its leverage: equity leg drops to 1x
  (QQQ, was QLD) and the energy leg rises to 2x (ERX, was XLE). In
  Reflation the energy leg is where leverage is efficient and the
  equity leg is the one that breaks on the R->S path; 1x/2x beat
  2x/1x on return and Sortino in both eras. VAGG unchanged (the
  same swap cost 0.6pp in both eras for no risk-adjusted gain).

v9 change (gold instrument by regime, PORTFOLIOS.md entry 72):
- The regime decides the gold instrument. Miners = bullion + 0.43
  equity beta + rate sensitivity - carry: a headwind in Reflation,
  a tailwind in Deflation. AGG/VAGG Reflation gold slot GDX -> GLD
  (tilt trio ERX/GLD/DBC); AGG/VAGG Deflation gold slot GLD -> GDX.
  Improves CAGR, Sortino and maxDD in both eras. CONS/MOD keep GLD
  everywhere (miners in D cost them 8-9pp of drawdown).

v10 change (Conservative tier only, PORTFOLIOS.md entry 133, user decision):
- CONS targets a worst fall under 10% and 8-10% a year. Every CONS cell is
  the v9 cell at 90% plus 10% SHY, and CONS alone gets a daily guard
  (src/portfolio/daily_guard.py): in Growth or Reflation, hold the CONS
  Stagflation cell while the S&P 500 is below its 200-day average.
  MOD, AGG and VAGG are unchanged and have no guard.

v11 change (Very Aggressive tier only, PORTFOLIOS.md entry 134, user
direction: maximise VAGG's return):
- VAGG's Stagflation duration sleeve is 3x bonds (TMF, was TLT) when TLT
  is above its 10-month average, SHY otherwise as before. +2.2pp / +1.0pp
  CAGR in the two eras with no deeper maximum drawdown. Same asset, more
  octane; the bond-trend condition is unchanged.

v12 change (Very Aggressive tier only, PORTFOLIOS.md entry 135, user
decision): VAGG gets the same daily 200-day guard as CONS
(src/portfolio/daily_guard.py), into its own Stagflation cell. No weight
changes. It depends on trading near the close: a day late it earned less
than no guard in 2007-2026.

v13 change (Aggressive tier only, PORTFOLIOS.md entry 136, user decision):
AGG gets both v11's 3x bonds in Stagflation (TMF for TLT in a bond
uptrend) and the daily 200-day guard. MOD is now the only tier with
neither.

v14 change (Aggressive tier only, PORTFOLIOS.md entry 137, user direction:
13% in a year the tier made 26% is not an Aggressive return): AGG's daily
guard is removed the same day, before it was traded. The 3x bonds stay.

v15 change (Very Aggressive tier only, PORTFOLIOS.md entry 138, user
decision): VAGG's daily guard is removed for the same reason, also before
it was traded. The 3x bonds stay. CONS is the only tier with a guard.

v16 change (Moderate tier only, PORTFOLIOS.md entry 139, user decision):
half of MOD's Stagflation bond sleeve is held in TMF instead of TLT, in a
bond uptrend only (SHY otherwise, as before). MOD gets no daily guard.

v17 change (Aggressive tier only, PORTFOLIOS.md entries 143-144, user
decision): AGG gets half of the daily guard. In a Growth or Reflation month
with the S&P 500 below its 200-day average, half of AGG moves to its
Stagflation book. No cell changes. src/portfolio/daily_guard.py holds it.

v18 change (Moderate and Very Aggressive, PORTFOLIOS.md entries 145-146,
user decision): the same half guard as AGG. Every tier now has a daily rule.

v19 change (PORTFOLIOS.md entry 148, user decision): the daily guard's share
steps down with risk: CONS 100%, MOD 50%, AGG 25%, VAGG 15%.

v21 change (AGG, entry 160, user decision): the daily guard moves 50% of its growth part, not 25%.
The share lives in daily_guard.py and starts with the January 2027 book.

v20 change (MOD, AGG and VAGG, PORTFOLIOS.md entries 154-155, user decision):
the regime switch moves in fifths. Growth is on by the share of SPY's 8, 9,
10, 11 and 12-month averages it is above, inflation the same way with DBC, and
the month's book is the matching mix of the four cells (resolve_mix). The
daily guard acts on the Growth and Reflation part only. CONS keeps the single
10-month line. No cell changes.
"""

from __future__ import annotations

from src.regime.quadrant import Quadrant

G, R, Q_S, D = Quadrant.GROWTH, Quadrant.REFLATION, Quadrant.STAGFLATION, Quadrant.DEFLATION

_MOD_R = {"SPY": 0.30, "XLE": 0.25, "GLD": 0.25, "DBC": 0.20}

MATRIX_VERSION = "v21"
STEPPED = ("MOD", "AGG", "VAGG")     # tiers whose book is a mix of cells; CONS uses the single 10-month line

# Global switch for the short book. OFF -> every short placeholder
# resolves to its long fallback, restoring the v4 long-only cells.
INCLUDE_SHORTS = True

# Placeholder resolved by resolve_allocation(): TLT in a bond uptrend,
# SHY (cash) otherwise. Fail-closed: unknown trend -> cash.
COND_DURATION = "COND_DURATION"
COND_DURATION_3X = "COND_DURATION_3X"  # v11: the same condition, held in TMF
COND_BOND = {COND_DURATION: "TLT", COND_DURATION_3X: "TMF"}

# Short placeholders. Each maps to (2x-inverse ETF, leverage) for the
# margin-free implementation, and to a long fallback used when shorts
# are switched off. Future validated shorts register here.
SHORT_OIL = "SHORT_OIL"
SHORT_ENERGY = "SHORT_ENERGY"
SHORT_IMPL: dict[str, tuple[str, float]] = {
    SHORT_OIL: ("SCO", 2.0),
    SHORT_ENERGY: ("ERY", 2.0),
}
SHORT_FALLBACK: dict[str, str] = {SHORT_OIL: "TLT", SHORT_ENERGY: "SHY"}

# v7: washout-conditional D rebound slice — tier -> equity asset that
# grows by up to WASHOUT_SHIFT (from TLT) when breadth is washed out.
# CONS excluded by design (drawdown mandate).
WASHOUT_REBOUND: dict[str, str] = {"MOD": "SPY", "AGG": "QQQ", "VAGG": "QLD"}
WASHOUT_SHIFT = 0.10

MATRIX: dict[str, dict[Quadrant, dict[str, float]]] = {
    "CONS": {  # v10: the v9 cells at 90%, the rest in SHY; plus the daily guard in daily_guard.py
        G: {"SPY": 0.36, "IEF": 0.36, "GLD": 0.18, "SHY": 0.10},
        R: {"SPY": 0.189, "XLE": 0.1575, "GLD": 0.1575, "DBC": 0.126, "SHY": 0.37},
        Q_S: {"SHY": 0.64, COND_DURATION: 0.36},
        D: {"TLT": 0.36, "SHY": 0.325, "GLD": 0.225, "SPY": 0.09},
    },
    "MOD": {
        G: {"QQQ": 0.70, "IEF": 0.30},
        R: dict(_MOD_R),
        Q_S: {"SHY": 0.40, SHORT_ENERGY: 0.10, COND_DURATION: 0.25, COND_DURATION_3X: 0.25},  # v16: half in 3x bonds
        D: {"TLT": 0.35, SHORT_OIL: 0.10, "GLD": 0.30, "XLP": 0.15, "SPY": 0.10},
    },
    "AGG": {
        G: {"QLD": 1.00},
        R: {"QQQ": 0.30, "ERX": 0.25, "GLD": 0.25, "DBC": 0.20},  # v8: 1x eq / 2x energy; v9: bullion in R
        Q_S: {"SHY": 0.25, SHORT_ENERGY: 0.15, COND_DURATION_3X: 0.60},  # v13: 3x bonds
        D: {"TLT": 0.25, SHORT_OIL: 0.15, "TMF": 0.15, "GDX": 0.30, "QQQ": 0.15},  # v9: miners in D
    },
    "VAGG": {
        G: {"TQQQ": 1.00},
        R: {"TQQQ": 0.30, "ERX": 0.25, "GLD": 0.25, "DBC": 0.20},  # v9: bullion in R
        Q_S: {"SHY": 0.15, SHORT_ENERGY: 0.15, COND_DURATION_3X: 0.70},  # v11: 3x bonds
        D: {"TMF": 0.35, "TLT": 0.05, SHORT_OIL: 0.15, "GDX": 0.30, "QLD": 0.15},  # v9: miners in D
    },
}

TIERS = list(MATRIX)

# Each tier's reflation commodity trio, tilted by 6-month momentum.
R_TILT: dict[str, list[str]] = {
    "CONS": ["XLE", "GLD", "DBC"],
    "MOD": ["XLE", "GLD", "DBC"],
    "AGG": ["ERX", "GLD", "DBC"],  # v8 ERX; v9 GLD
    "VAGG": ["ERX", "GLD", "DBC"],  # v9 GLD
}
TILT_SHARES = (0.45, 0.325, 0.225)  # best -> worst momentum


def all_tickers() -> list[str]:
    """Concrete tickers the ledger may hold (placeholders resolved)."""
    out: set[str] = set()
    for tier in MATRIX.values():
        for weights in tier.values():
            out.update(weights)
    out.difference_update(COND_BOND)
    out.update(COND_BOND.values())
    for placeholder, (etf, _lev) in SHORT_IMPL.items():
        out.discard(placeholder)
        out.add(etf)
        out.add(SHORT_FALLBACK[placeholder])
    out.update({"TLT", "SHY"})
    return sorted(out)


def resolve_allocation(
    tier: str,
    quadrant: Quadrant,
    tlt_trend_up: bool | None = None,
    commodity_momentum: dict[str, float] | None = None,
    include_shorts: bool | None = None,
    breadth_washout: bool | None = None,
) -> dict[str, float]:
    """Concrete weights for a tier/quadrant given the resolution signals.

    - COND_DURATION -> TLT (COND_DURATION_3X -> TMF) if tlt_trend_up else SHY
      (None fails closed to SHY)
    - Short placeholders (include_shorts defaults to the module-level
      INCLUDE_SHORTS switch): ON -> inverse ETF at weight/leverage plus
      SHY for the remainder; OFF -> the long fallback (v4 cells).
    - In REFLATION, the tier's commodity trio is reweighted by momentum
      rank when commodity_momentum covers all three assets.
    - In DEFLATION, when breadth_washout is True the rebound equity
      slice grows by up to WASHOUT_SHIFT from TLT (MOD/AGG/VAGG only;
      None/False fails closed to the standard cell).
    """
    if include_shorts is None:
        include_shorts = INCLUDE_SHORTS
    base = dict(MATRIX[tier][quadrant])
    for placeholder, fund in COND_BOND.items():
        if placeholder not in base:
            continue
        w = base.pop(placeholder)
        bond = fund if tlt_trend_up else "SHY"
        base[bond] = round(base.get(bond, 0.0) + w, 4)
    for placeholder, (etf, leverage) in SHORT_IMPL.items():
        if placeholder not in base:
            continue
        w = base.pop(placeholder)
        if include_shorts:
            inv = round(w / leverage, 4)
            base[etf] = round(base.get(etf, 0.0) + inv, 4)
            if w - inv > 1e-9:
                base["SHY"] = round(base.get("SHY", 0.0) + (w - inv), 4)
        else:
            fallback = SHORT_FALLBACK[placeholder]
            base[fallback] = round(base.get(fallback, 0.0) + w, 4)
    if quadrant is R and commodity_momentum:
        trio = [a for a in R_TILT[tier] if a in base]
        if len(trio) == 3 and all(a in commodity_momentum for a in trio):
            pool = sum(base[a] for a in trio)
            ranked = sorted(trio, key=lambda a: -commodity_momentum[a])
            total = sum(TILT_SHARES)
            for asset, share in zip(ranked, TILT_SHARES):
                base[asset] = round(pool * share / total, 4)
    if breadth_washout and quadrant is D and tier in WASHOUT_REBOUND:
        shift = round(min(WASHOUT_SHIFT, base.get("TLT", 0.0)), 4)
        if shift > 0:
            asset = WASHOUT_REBOUND[tier]
            base["TLT"] = round(base["TLT"] - shift, 4)
            base[asset] = round(base.get(asset, 0.0) + shift, 4)
            if base["TLT"] == 0:
                del base["TLT"]
    return base


def _resolve(tier: str, quadrant: Quadrant, sig: dict) -> dict[str, float]:
    return resolve_allocation(tier, quadrant, sig.get("tlt_trend_up"), sig.get("commodity_momentum"),
                              include_shorts=sig.get("include_shorts"), breadth_washout=sig.get("breadth_washout"))


def mix_of(tier: str, quadrant: Quadrant, sig: dict | None) -> dict[Quadrant, float]:
    """The cells the tier holds this month and their shares. A month logged without a mix is all one cell."""
    mix = (sig or {}).get("mix") if tier in STEPPED else None
    if not mix:
        return {quadrant: 1.0}
    if abs(sum(mix.values()) - 1) > 0.001:
        raise ValueError(f"regime shares add up to {sum(mix.values())}, not 1")
    return {Quadrant[q]: x for q, x in mix.items()}


def resolve_mix(tier: str, quadrant: Quadrant, sig: dict | None, only: tuple[Quadrant, ...] | None = None) -> dict[str, float]:
    """The month's book from the logged signals. `only` keeps just those cells' part of it."""
    out: dict[str, float] = {}
    for q, share in mix_of(tier, quadrant, sig).items():
        if only is None or q in only:
            for t, w in _resolve(tier, q, sig or {}).items():
                out[t] = out.get(t, 0.0) + share * w
    return {t: round(w, 6) for t, w in out.items() if w > 1e-9}


def allocation(tier: str, quadrant: Quadrant) -> dict[str, float]:
    """Signal-free resolution (conditional duration fails closed to cash)."""
    return resolve_allocation(tier, quadrant)
