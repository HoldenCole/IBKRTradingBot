"""Turn two Ken French library downloads into one table in research/cache. Data only, nothing is executed.

    python3 -I research/french.py <folder with the two industry zips> <output csv>
"""
import csv, sys, zipfile
from pathlib import Path


def blocks(p):
    """{title: (columns, rows)} for each table in the file."""
    z = zipfile.ZipFile(p); t = z.read(z.namelist()[0]).decode("latin1").splitlines(); out, title, cols = {}, None, None
    for a in t:
        x = [v.strip() for v in a.split(",")]
        if len(x) == 13 and x[0].isdigit() and cols: out[title][1].append([x[0], *map(float, x[1:])])
        elif len(x) == 13 and not x[0]: cols = x[1:]; out[title] = (cols, [])
        elif a.strip(): title = a.strip(); cols = None
    return out


if __name__ == "__main__":
    d = Path(sys.argv[1]); m = blocks(d / "12_Industry_Portfolios_CSV.zip"); day = blocks(d / "12_Industry_Portfolios_daily_CSV.zip")
    pick = lambda b, s: next(v for k, v in b.items() if k.startswith(s)); cols, R = pick(day, "Average Value Weighted Returns"); n = {r[0]: r[1:] for r in pick(m, "Number of Firms")[1]}; s = {r[0]: r[1:] for r in pick(m, "Average Firm Size")[1]}; j = cols.index("BusEq")
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "tech", "xtech", "market", "techshare"]); mon, cap = None, None
        for r in R:
            if r[0][:6] != mon: mon = r[0][:6]; cap = [a * b if a > 0 and b > 0 else 0 for a, b in zip(n[mon], s[mon])]
            v = r[1:]; c = [k if x > -99 else 0 for k, x in zip(cap, v)]; tot = sum(c); ex = tot - c[j]
            w.writerow([f"{r[0][:4]}-{r[0][4:6]}-{r[0][6:]}", v[j] / 100, sum(k * x for i, (k, x) in enumerate(zip(c, v)) if i != j) / ex / 100, sum(k * x for k, x in zip(c, v)) / tot / 100, c[j] / tot]); cap = [k * (1 + x / 100) for k, x in zip(c, v)]
