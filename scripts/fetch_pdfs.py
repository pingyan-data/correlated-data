"""Download Svenska Spel interim/year-end reports and Filminstitutet "Filmåret i siffror" PDFs into raw/.

Run from the repo root:  python3 -I scripts/fetch_pdfs.py
Files are saved unchanged and recorded in manifest.csv. Files already present are skipped.
"""
import csv, datetime, hashlib, pathlib, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (correlated-data research)"}

SVS = "https://om.svenskaspel.se/wp-content/uploads/"
# Links as listed on https://om.svenskaspel.se/om-oss/bolagsstyrning/finansiell-information-och-hallbarhetsredovisning/
SVENSKASPEL = {
    "2018-q1": "2025/07/delarsrapport-2018-q1.pdf", "2018-q2": "2025/07/delarsrapport-2018-q2.pdf",
    "2018-q3": "2025/07/delarsrapport-2018-q3.pdf", "2018-fy": "2025/07/bokslutskommunike-2018.pdf",
    "2019-q1": "2025/07/delarsrapport-2019-q1.pdf", "2019-q2": "2025/07/delarsrapport-2019-q2.pdf",
    "2019-q3": "2025/07/delarsrapport-2019-q3.pdf", "2019-fy": "2025/07/bokslutskommunike-2019.pdf",
    "2020-q1": "2025/07/delarsrapport-2020-q1.pdf", "2020-q2": "2025/07/delarsrapport-2020-q2.pdf",
    "2020-q3": "2025/07/delarsrapport-2020-q3.pdf", "2020-fy": "2025/07/bokslutskommunike-2020.pdf",
    "2021-q1": "2025/07/delarsrapport-2021-q1.pdf", "2021-q2": "2025/07/delarsrapport-2021-q2-1.pdf",
    "2021-q3": "2025/07/delarsrapport-2021-q3.pdf", "2021-fy": "2025/07/bokslutskommunike-2021.pdf",
    "2022-q1": "2025/07/delarsrapport-2022-q1.pdf", "2022-q2": "2025/07/delarsrapport-2022-q2.pdf",
    "2022-q3": "2025/07/delarsrapport-2022-q3.pdf", "2022-fy": "2025/07/bokslutskommunike-2022.pdf",
    "2023-q1": "2025/07/delarsrapport-2023-q1.pdf", "2023-q2": "2025/07/delarsrapport-2023-q2.pdf",
    "2023-q3": "2025/07/delarsrapport-2023-q3.pdf", "2023-fy": "2025/07/bokslutskommunike-2023.pdf",
    "2024-q1": "2025/07/delarsrapport-2024-q1.pdf", "2024-q2": "2025/07/delarsrapport-2024-q2.pdf",
    "2024-q3": "2025/07/delarsrapport-2024-q3.pdf", "2024-fy": "2025/07/bokslutskommunike-2024.pdf",
    "2025-q1": "2025/07/delarsrapport-2025-q1.pdf", "2025-q2": "2025/10/delarsrapport-2025-q2.pdf",
    "2025-q3": "2025/10/delarsrapport-q3-2025.pdf", "2025-fy": "2026/02/bokslutskommunike-2025.pdf",
    "2026-q1": "2026/04/delarsrapport-q1-2026.pdf", "2026-q2": "2026/07/delarsrapport-q2-2026.pdf",
    "2026-q3": "2026/10/delarsrapport-q3-2026.pdf",
}

SFI = "https://www.filminstitutet.se"
# Links as listed on https://www.filminstitutet.se/sv/fa-kunskap-om-film/analys-och-statistik/filmaret-i-siffror/
FILMINSTITUTET = {
    "2018": "/globalassets/2.-fa-kunskap-om-film/analys-och-statistik/filmaret-i-siffror/ff-2018/factsfigures2018_eng.pdf",
    "2019": "/contentassets/28b36175dddc42c295d73e89f6847b10/filmaret_i_siffror_2019_final2.pdf",
    "2020": "/contentassets/bc9545af179e49a899d966f1f8b3a342/filmaret-i-siffror__2020_highres.pdf",
    "2021": "/contentassets/3bceb1470daf406b9e0916b4c084ff3f/filmaret-i-siffror-2021.pdf",
    "2022": "/contentassets/419b056ac76b4ec698ef1e88417e4d83/filmaret-i-siffror-2022.pdf",
    "2023": "/globalassets/2.-fa-kunskap-om-film/analys-och-statistik/publikationer/filmaret-i-siffror/filmaret-i-siffror-2023.pdf",
    "2024": "/globalassets/2.-fa-kunskap-om-film/analys-och-statistik/publikationer/filmaret-i-siffror/filmaret-i-siffror-2024.pdf",
    "2025": "/globalassets/2.-fa-kunskap-om-film/analys-och-statistik/publikationer/filmaret-i-siffror/filmaret-i-siffror-2025.pdf",
}


def fetch(url, path, source_id):
    if path.exists():
        print(f"skip {path.relative_to(ROOT)} (already downloaded)")
        return
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
    if not data.startswith(b"%PDF"):
        raise SystemExit(f"not a PDF: {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    with (ROOT / "manifest.csv").open("a", newline="") as f:
        csv.writer(f).writerow([
            path.relative_to(ROOT).as_posix(), source_id, url,
            datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            hashlib.sha256(data).hexdigest(), len(data),
        ])
    print(f"{path.relative_to(ROOT)}  {len(data)} bytes")
    time.sleep(2)  # be gentle: one file every two seconds


def main():
    for key, rel in SVENSKASPEL.items():
        fetch(SVS + rel, ROOT / "raw" / "svenskaspel" / f"{key}.pdf", "se_svenskaspel_ngr_q")
    for year, rel in FILMINSTITUTET.items():
        fetch(SFI + rel, ROOT / "raw" / "filminstitutet" / f"filmaret-i-siffror-{year}.pdf", "se_filminstitutet_cinema")


if __name__ == "__main__":
    main()
