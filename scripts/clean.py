"""Turn raw/ files into tidy CSVs in clean/.

Run from the repo root:  python3 -I scripts/clean.py

clean/<source_id>.csv   columns: date, series_id, value, unit, source_id
clean/series.csv        one row per series_id: what it is (title, unit, currency, frequency, ...)

date is the first day of the period: 2019K1 -> 2019-01-01, 2019M03 -> 2019-03-01,
a company quarter starting 2019-01-01 -> 2019-01-01. frequency in series.csv says how long the period is.
Only periods from 2018 onward are kept.
"""
import csv, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW, CLEAN = ROOT / "raw", ROOT / "clean"
START = "2018"
SERIES = []  # rows for clean/series.csv


def period_to_date(p):
    if "K" in p:  # quarter, e.g. 2019K1
        y, q = p.split("K")
        return f"{y}-{(int(q) - 1) * 3 + 1:02d}-01"
    if "M" in p:  # month, e.g. 2019M03
        y, m = p.split("M")
        return f"{y}-{m}-01"
    raise ValueError(p)


def px_rows(name):
    """PxWebApi v1 'json' response -> list of (key dict, value). Keys are the variable codes."""
    d = json.loads((RAW / "scb" / f"{name}.json").read_text(encoding="utf-8"))
    codes = [c["code"] for c in d["columns"] if c["type"] != "c"]
    contents = [c["code"] for c in d["columns"] if c["type"] == "c"]  # one value per content code
    out = []
    for row in d["data"]:
        for cc, v in zip(contents, row["values"]):
            if v in ("..", "-", ""):
                continue
            key = dict(zip(codes, row["key"]), ContentsCode=cc)
            out.append((key, float(v)))
    return out


def write(source_id, rows):
    rows.sort(key=lambda r: (r[1], r[0]))
    with (CLEAN / f"{source_id}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "series_id", "value", "unit", "source_id"])
        for date, sid, value, unit in rows:
            w.writerow([date, sid, f"{value:.6f}".rstrip("0").rstrip("."), unit, source_id])


def meta(series_id, source_id, title, unit, currency, price_basis, frequency, sa, notes=""):
    SERIES.append([series_id, source_id, title, unit, currency, price_basis, frequency, sa, notes])


# ---------------------------------------------------------------- SCB
HCONS = {
    "CP02": "Alcoholic beverages, tobacco and narcotics",
    "CP03": "Clothing and footwear",
    "CP08": "Information and communication",
    "CP09": "Recreation, sport and culture",
    "CP11": "Restaurants and accommodation services",
    "S14": "Household consumption, total",
}
BASIS = {"0000079O": ("current", "current prices"), "0000079L": ("fixed", "fixed prices (ref. 2025)")}


def clean_scb():
    rows = []
    for key, v in px_rows("hcons_q_sa"):
        if key["Tid"][:4] < START:
            continue
        basis, label = BASIS[key["ContentsCode"]]
        sid = f"se_hcons_{key['Andamal'].lower()}_{basis}"
        rows.append((period_to_date(key["Tid"]), sid, v, "SEK million"))
    write("se_scb_hcons_q_coicop_sa", rows)
    for code, title in HCONS.items():
        for cc, (basis, label) in BASIS.items():
            meta(f"se_hcons_{code.lower()}_{basis}", "se_scb_hcons_q_coicop_sa",
                 f"{title}, {label}", "SEK million", "SEK", basis, "quarterly", "true",
                 f"SCB NR0103ENS2010T14KvN, Andamal {code}, ContentsCode {cc}")

    rows = [(period_to_date(k["Tid"]), "se_gdp_fixed", v, "SEK million")
            for k, v in px_rows("gdp_q_sa") if k["Tid"][:4] >= START]
    write("se_scb_gdp_q_sa", rows)
    meta("se_gdp_fixed", "se_scb_gdp_q_sa", "GDP, fixed prices (ref. 2025)", "SEK million", "SEK",
         "fixed", "quarterly", "true", "SCB NR0103ENS2010T10SKv, BNPM, NR0103CE")

    rows = [(period_to_date(k["Tid"]), "se_unemployment_rate", v, "percent")
            for k, v in px_rows("aku_m") if k["Tid"][:4] >= START]
    write("se_scb_aku_unemployment_m", rows)
    meta("se_unemployment_rate", "se_scb_aku_unemployment_m", "Unemployment rate, 15-74", "percent", "",
         "", "monthly", "true", "SCB AKURLBefM, ALÖSP, SR_DATA, 1+2, tot15-74. A rate: do not index it.")

    rows = [(period_to_date(k["Tid"]), "se_kpif", v, "index 2020=100")
            for k, v in px_rows("kpif_m") if k["Tid"][:4] >= START]
    write("se_scb_kpif_m", rows)
    meta("se_kpif", "se_scb_kpif_m", "KPIF (CPI with fixed interest rate)", "index 2020=100", "",
         "", "monthly", "false", "SCB KPIF2020, 000007ZN")


# ---------------------------------------------------------------- SEC
def days(f):
    import datetime as dt
    return (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days


def sec_quarters(name):
    """Quarterly values from a companyconcept file, latest filing wins.
    Q4 is always full year minus Q1-Q3, all from the latest filings. A Q4 filed on its own is replaced,
    because restatements refile Q1-Q3 and the full year but not Q4 (McDonald's 2019), which would
    otherwise mix restated and original figures."""
    d = json.loads((RAW / "sec" / f"{name}.json").read_text(encoding="utf-8"))
    facts = [f for f in d["units"]["USD"] if f.get("start") and f["form"] in ("10-K", "10-Q", "10-K/A", "10-Q/A")]
    best = {}
    for f in facts:
        k = (f["start"], f["end"])
        if k not in best or f["filed"] > best[k]["filed"]:
            best[k] = f
    q = {k: f["val"] for k, f in best.items() if 80 <= days(f) <= 100}
    fy = {k: f["val"] for k, f in best.items() if 350 <= days(f) <= 380}
    derived = set()
    for (s, e), v in fy.items():
        inside = [(k, qv) for k, qv in q.items() if k[0] >= s and k[1] < e]  # Q1-Q3 only, not a filed Q4
        if len(inside) == 3:
            last_end = max(k[1] for k, _ in inside)
            import datetime as dt
            q4_start = (dt.date.fromisoformat(last_end) + dt.timedelta(days=1)).isoformat()
            q[(q4_start, e)] = v - sum(qv for _, qv in inside)
            derived.add((q4_start, e))
    return {k: v for k, v in q.items() if k[0][:4] >= START}, {k for k in derived if k[0][:4] >= START}


def clean_sec():
    for name, sid, source_id, title in [
        ("lly_revenues", "lilly_revenue", "glp1_lilly_revenue_q", "Eli Lilly, total revenue"),
        ("mcd_revenues", "mcdonalds_revenue", "cmp_mcdonalds_revenue_q", "McDonald's, total revenues"),
    ]:
        if not (RAW / "sec" / f"{name}.json").exists():
            print(f"skip {name}: raw file missing (run scripts/fetch_sec.py)")
            continue
        q, derived = sec_quarters(name)
        rows = [(s[:7] + "-01", sid, v / 1e6, "USD million") for (s, e), v in q.items()]
        write(source_id, rows)
        meta(sid, source_id, title, "USD million", "USD", "current", "quarterly", "false",
             f"SEC companyconcept us-gaap:Revenues. Latest-filed values. {len(derived)} Q4 values derived as full year minus Q1-Q3.")


def main():
    CLEAN.mkdir(exist_ok=True)
    clean_scb()
    clean_sec()
    with (CLEAN / "series.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["series_id", "source_id", "title", "unit", "currency", "price_basis", "frequency",
                    "seasonally_adjusted", "notes"])
        w.writerows(SERIES)
    print(f"{len(SERIES)} series written to clean/")


if __name__ == "__main__":
    main()
