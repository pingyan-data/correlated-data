"""Fetch company revenue from SEC EDGAR (companyconcept API) into raw/sec/.

Run from the repo root, with your own contact email in the environment:
    SEC_CONTACT=you@example.com python3 -I scripts/fetch_sec.py
SEC requires a User-Agent with a contact address. The address is never written to the repo.
"""
import csv, datetime, hashlib, os, pathlib, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

# name -> (source_id in sources.yaml, CIK, taxonomy, concept)
CONCEPTS = {
    "lly_revenues": ("glp1_lilly_revenue_q", "0000059478", "us-gaap", "Revenues"),
    "mcd_revenues": ("cmp_mcdonalds_revenue_q", "0000063908", "us-gaap", "Revenues"),
}

def append_manifest(path, source_id, url, data):
    with (ROOT / "manifest.csv").open("a", newline="") as f:
        csv.writer(f).writerow([
            path.relative_to(ROOT).as_posix(), source_id, url,
            datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            hashlib.sha256(data).hexdigest(), len(data),
        ])

def main():
    contact = os.environ.get("SEC_CONTACT")
    if not contact:
        sys.exit("Set SEC_CONTACT to your contact email first.")
    headers = {"User-Agent": f"correlated-data research {contact}", "Accept-Encoding": "identity"}
    out = ROOT / "raw" / "sec"
    out.mkdir(parents=True, exist_ok=True)
    for name, (source_id, cik, tax, concept) in CONCEPTS.items():
        url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/{tax}/{concept}.json"
        data = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60).read()
        path = out / f"{name}.json"
        path.write_bytes(data)
        append_manifest(path, source_id, url, data)
        print(f"{path.relative_to(ROOT)}  {len(data)} bytes")
        time.sleep(0.5)  # SEC fair access: max 10 requests per second

if __name__ == "__main__":
    main()
