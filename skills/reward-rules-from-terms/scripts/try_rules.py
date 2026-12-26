#!/usr/bin/env python3
"""Runs purchases through a rules body with the app's reward engine, to check the rules before importing them.

  try_rules.py body.json "Swiggy,food,1000" "DMart,groceries,2500,2026-12-04" [--value 0.25]
  try_rules.py body.json --csv purchases.csv [--value 0.25] [--credited 445]

Sample: merchant,category,rupees[,date[,online|offline]]. CSV header: date,merchant,category,amount and optional
channel, network, foreign, upi_person, cycle, points (points the statement printed for that row).
--value: rupees per point. --credited: what the statement gave in total, to compare.
"""
import argparse, collections, csv, datetime as dt, math, re, sys
from cardlens_pack import Bad, check_body

ONLINE = re.compile("amazon|flipkart|myntra|nykaa|ajio|swiggy|zomato|blinkit|zepto|instamart|bigbasket|uber|ola|makemytrip|easemytrip|cleartrip|"
                    "goibibo|bookmyshow|netflix|spotify|tata neu|tata cliq|payzapp|paytm", re.I)
norm = lambda s: "".join(c for c in s if c.isalnum()).lower()
half_up = lambda x: math.floor(x + 0.5)


def eff(r, value):
    return r["rate"] if "rate" in r else r["pts"] / r["per"] * value


def earn(r, paise, value, rounding):
    if "rate" in r:
        return half_up(paise * r["rate"])
    exact = paise * r["pts"] / (100 * r["per"])
    points = paise // (100 * r["per"]) * r["pts"] if rounding == "block" else math.floor(exact) if rounding == "floor" else half_up(exact)
    return half_up(points * value * 100)


def pick(v, t):
    m, cat = t["merchant"], t["category"]
    online = t["channel"] or ("online" if ONLINE.search(m) or cat in ("shopping", "subs") else "offline")
    groups = [[r for r in v["rules"] if r["kind"] == "merchant" and any(norm(k) == norm(m) for k in r["keys"])],
              [r for r in v["rules"] if r["kind"] == "cat" and cat in r["keys"]], [r for r in v["rules"] if r["kind"] == "all"]]
    for r in (r for g in groups for r in g):
        if (r.get("channel") or online) != online or (r.get("network") and r["network"] != t["network"]):
            continue
        if any(cat == e[4:] if e.startswith("cat:") else e.lower() in m.lower() for e in r["except"]):
            continue
        if r.get("minPerTxnPaise") and t["paise"] < r["minPerTxnPaise"]:
            if r.get("network"):
                return r, True
            continue
        return r, False
    return None, False


def period(t, kind):
    d = t["date"]
    return {"month": f"{d:%Y-%m}", "quarter": f"{d.year}-Q{(d.month - 1) // 3 + 1}", "year": str(d.year)}.get(kind) or t["cycle"] or f"{d:%Y-%m}"


def run(body, txns, value):
    used, out, rounding = collections.Counter(), [], body["currency"].get("rounding")
    for t in sorted(txns, key=lambda t: t["date"]):
        vs = [v for v in body["versions"] if v["effectiveFrom"] <= t["date"].isoformat() <= (v.get("effectiveTo") or "9999")]
        if not vs:
            out.append((t, 0, "no version covers this date"))
            continue
        v = max(vs, key=lambda v: v["effectiveFrom"])
        merchant_reward = any(r["kind"] == "merchant" and any(norm(k) == norm(t["merchant"]) for k in r["keys"]) and (r.get("rate") or r.get("pts"))
                              for r in v["rules"])
        r, too_small = pick(v, t)
        why = ("UPI to a person" if t["upi_person"] and not v["upiP2P"] else "below the minimum" if t["paise"] < v["minPerTxnPaise"] or too_small else
               "foreign spend" if v["excludeForeign"] and t["foreign"] else
               f"{t['category']} is not eligible" if t["category"] in v["exclude"] and not merchant_reward else None)
        if why:
            out.append((t, 0, why))
            continue
        rate = r or v["base"]
        full = got = earn(rate, t["paise"], value, rounding)
        name = f"{r['id']} {r['kind']}" if r else "base"
        cap = next((c for c in v["caps"] if c["id"] == rate.get("capId")), None)
        if cap:
            key = (cap["id"], period(t, cap["period"]))
            limit = half_up(cap["amount"] * value * 100) if cap["unit"] == "pts" else cap["amount"]
            left = max(0, limit - used[key])
            if full > left:
                got = left + (half_up((full - left) / eff(rate, value) * eff(v["base"], value)) if cap["after"] == "base" and r else 0)
                name += f" · {cap['id']} reached"
            used[key] += min(full, left)
        out.append((t, got, f"{eff(rate, value) * 100:.4g}% · {name}"))
    return out


def txn(row):
    g = lambda k: (row.get(k) or "").strip()
    yes = lambda k: g(k).lower() in ("1", "y", "yes", "true")
    try:
        when = dt.date.fromisoformat(g("date")) if g("date") else dt.date.today()
    except ValueError:
        sys.exit(f"Use YYYY-MM-DD dates, not '{g('date')}'")
    return dict(date=when, merchant=g("merchant"), category=g("category"), paise=half_up(float(g("amount").replace(",", "")) * 100), channel=g("channel") or None,
                network=g("network").upper() or None, foreign=yes("foreign"), upi_person=yes("upi_person"), cycle=g("cycle") or None, points=g("points"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("body")
    ap.add_argument("samples", nargs="*")
    ap.add_argument("--csv")
    ap.add_argument("--value", type=float)
    ap.add_argument("--credited", type=float)
    a = ap.parse_args()
    body, warn = check_body(open(a.body, encoding="utf-8").read())
    if body["type"] != "rules":
        sys.exit("Not a rules body")
    points = body["currency"]["type"] == "points"
    if points and a.value is None:
        sys.exit("A points card needs --value (rupees per point, e.g. 1 or 0.25)")
    value = a.value or 1.0
    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig"))) if a.csv else []
    rows += [dict(zip(["merchant", "category", "amount", "date", "channel"], s.split(","))) for s in a.samples]
    out = run(body, [txn(r) for r in rows], value)
    differ = 0
    for t, got, why in out:
        note = ""
        if t["points"] and points:
            mine = got / 100 / value
            if abs(mine - float(t["points"].replace(",", ""))) >= 1:
                differ, note = differ + 1, f"  <- statement printed {t['points']}, rules give {mine:g}"
        print(f"{t['date']}  {t['merchant'][:28]:28} {t['category'][:12]:12} {t['paise'] / 100:>11,.2f}  ->  {got / 100:>8,.2f}  {why}{note}")
    total = sum(g for _, g, _ in out) / 100
    print(f"\nExpected Rs {total:,.2f} on {len(out)} purchases" + (f" · {differ} rows differ from the printed points" if differ else ""))
    if a.credited is not None:
        off = abs(total - a.credited) / max(total, a.credited, 0.01)
        print(f"Statement gave Rs {a.credited:,.2f} · {'match' if off <= 0.1 else 'CHECK'}: {off * 100:.0f}% apart")
    for w in warn:
        print("WARNING " + w)


if __name__ == "__main__":
    try:
        main()
    except Bad as e:
        sys.exit(f"REJECTED {e}")
