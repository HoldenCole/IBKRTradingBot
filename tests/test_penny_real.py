"""Matching company names between the price list and SEC filings."""
import json
from research.penny import real as R


def test_names_match_across_sources():
    for a, b in (("iHeartMedia, Inc. - Class A Common Stock", "IHEARTMEDIA, INC."), ("Chegg, Inc. Common Stock", "CHEGG, INC"), ("Akebia Therapeutics, Inc. - Common Stock", "Akebia Therapeutics, Inc."), ("The Hain Celestial Group, Inc. - Common Stock", "HAIN CELESTIAL GROUP INC")): assert R.key(a) == R.key(b) != ""
    assert R.key("GoPro, Inc. - Class A Common Stock") != R.key("Chegg, Inc")


def test_largest_sales_tag_wins_and_double_names_are_dropped(tmp_path):
    for t, rows in ((R.REV[0], [(1, "Alpha Inc", 5), (2, "Beta Corp", 7), (3, "Beta Inc", 9)]), (R.REV[1], [(1, "Alpha Inc", 8)])): (tmp_path / f"{t}_CY2025.json").write_text(json.dumps({"data": [dict(cik=c, entityName=n, val=v) for c, n, v in rows]}))
    s = R.sales(str(tmp_path), "CY2025"); assert s[1][1] == 8; assert R.by_name(s) == {"alpha": (1, 8)}      # two companies called Beta: neither is used
