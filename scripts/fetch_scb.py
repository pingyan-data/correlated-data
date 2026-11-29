"""Fetch the first SCB series into raw/scb/ and record each file in manifest.csv.

Run from the repo root:  python3 -I scripts/fetch_scb.py
Raw files are the PxWebApi v1 JSON responses exactly as returned. Never edit them.
"""
import csv, datetime, hashlib, json, pathlib, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://api.scb.se/OV0104/v1/doris/en/ssd/"

def item(code, values):
    return {"code": code, "selection": {"filter": "item", "values": values}}

# name -> (source_id in sources.yaml, table path, query variables)
QUERIES = {
    "hcons_q_sa": ("se_scb_hcons_q_coicop_sa", "NR/NR0103/NR0103B/NR0103ENS2010T14KvN", [
        item("Andamal", ["CP02", "CP03", "CP08", "CP09", "CP11", "S14"]),
        item("ContentsCode", ["0000079O", "0000079L"]),  # SA current prices, SA constant prices
    ]),
    "gdp_q_sa": ("se_scb_gdp_q_sa", "NR/NR0103/NR0103B/NR0103ENS2010T10SKv", [
        item("Anvandningstyp", ["BNPM"]),
        item("ContentsCode", ["NR0103CE"]),  # SA constant prices
    ]),
    "aku_m": ("se_scb_aku_unemployment_m", "AM/AM0401/AM0401A/AKURLBefM", [
        item("Arbetskraftstillh", ["ALÖSP"]),
        item("TypData", ["SR_DATA"]),
        item("Kon", ["1+2"]),
        item("Alder", ["tot15-74"]),
    ]),
    "kpif_m": ("se_scb_kpif_m", "PR/PR0101/PR0101G/KPIF2020", [
        item("ContentsCode", ["000007ZN"]),  # index 2020=100
    ]),
}

def append_manifest(path, source_id, url, data):
    m = ROOT / "manifest.csv"
    with m.open("a", newline="") as f:
        csv.writer(f).writerow([
            path.relative_to(ROOT).as_posix(), source_id, url,
            datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            hashlib.sha256(data).hexdigest(), len(data),
        ])

def main():
    out = ROOT / "raw" / "scb"
    out.mkdir(parents=True, exist_ok=True)
    for name, (source_id, table, variables) in QUERIES.items():
        url = BASE + table
        body = json.dumps({"query": variables, "response": {"format": "json"}}).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
        data = urllib.request.urlopen(req, timeout=60).read()
        path = out / f"{name}.json"
        path.write_bytes(data)
        append_manifest(path, source_id, url, data)
        print(f"{path.relative_to(ROOT)}  {len(data)} bytes")
        time.sleep(1)  # SCB allows 30 calls per 10 s; stay far below

if __name__ == "__main__":
    main()
