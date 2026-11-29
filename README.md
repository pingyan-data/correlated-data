# correlated-data

Data behind the planned **Correlated** section of [data5pm.com](https://data5pm.com/correlated/).

## Purpose

This repo tests one idea. In an economic downturn, does spending on "instant pleasures" (gambling, cinema, alcohol, tobacco) keep rising while spending on restaurants, clothes, shoes, electronics and travel falls? Global sales of the biggest GLP-1 weight-loss drugs are tracked alongside.

Sweden is covered in detail with official statistics. The global side uses big listed companies, with numbers taken only from official filings or the companies' own interim reports. Each series will become a simple time-series line on the site.

Time window: 2018 to the latest available period. Monthly or quarterly where possible, annual only when nothing finer exists.

## Layout

| Path | Contents |
|---|---|
| `sources.yaml` | One entry per series: where it comes from, what it measures, coverage, status |
| `raw/` | Original files exactly as downloaded. Never edited. PDFs stay local and are not committed (see below). |
| `clean/` | Tidy CSVs: `date, series_id, value, unit, source_id` |
| `scripts/` | Fetch and clean scripts |
| `manifest.csv` | One row per raw file: `file, source_id, source_url, fetched_at_utc, sha256, bytes` |

## How to reproduce

Status: the data so far is:

- SCB household consumption (quarterly, seasonally adjusted, six COICOP groups, current and fixed prices), GDP, unemployment and KPIF.
- Eli Lilly and McDonald's revenue, from SEC.
- Svenska Spel lotteries (business area Tur), quarterly, from its interim reports.
- Cinema visits and box office in Sweden, annual, from Filminstitutet (FKB ticket data).

Everything else in `sources.yaml` is not fetched yet.

Run from the repo root (Python 3, standard library only):

```bash
python3 -I scripts/fetch_scb.py
```

```bash
SEC_CONTACT=you@example.com python3 -I scripts/fetch_sec.py
```

```bash
python3 -I scripts/fetch_pdfs.py
```

```bash
python3 -I scripts/pdf_to_text.py
```

```bash
python3 -I scripts/clean.py
```

`fetch_pdfs.py` downloads the Svenska Spel reports and Filminstitutet yearbooks into `raw/`. The PDFs are not committed because they total about 141 MB. `manifest.csv` records each file's URL, SHA-256 and size, so a fresh download can be checked against it. `pdf_to_text.py` extracts their text into `work/` (not committed) using macOS PDFKit, so that step needs a Mac with Swift. Cinema figures are typed in by hand from chart labels in `clean.py`, with file and page cited, because the PDF text loses the year order.

1. The fetch scripts save each response unchanged in `raw/` and append a row to `manifest.csv` with the UTC time, SHA-256 and size.
2. `clean.py` writes one tidy CSV per source in `clean/` (`date, series_id, value, unit, source_id`). It also writes `clean/series.csv`, with one row per `series_id`: title, unit, currency, price basis, frequency, seasonal adjustment and notes.
3. `date` is the first day of the period (2019K1 becomes `2019-01-01`). `frequency` in `series.csv` gives the period length. Only periods from 2018 are kept.
4. Anyone can check `raw/` against `manifest.csv` with `shasum -a 256`.

SEC EDGAR requests need a User-Agent with a contact email. `fetch_sec.py` reads it from the environment variable `SEC_CONTACT` and never stores it in the repo. It stays under SEC's limit of 10 requests per second.

SEC company revenue uses the latest-filed value for each period. Companies do not file Q4 on its own, so Q4 is the full year minus Q1 to Q3.

## Attribution and licence notes per source

| Source | Licence / terms (as checked 2026-11-29) |
|---|---|
| Statistics Sweden (SCB), PxWebApi | Open data, CC BY 4.0 per SCB's open-data policy (licence page not re-checked). Cite "Source: Statistics Sweden". |
| Sveriges Riksbank, SWEA API | Free of charge, rate-limited per IP. Reuse licence not stated. |
| Konjunkturinstitutet, statistik.konj.se | Official statistics. Terms not verified. |
| Myndigheten för kulturanalys | Page says official statistics are free to use. Status of the film tables not stated. |
| Svenska Filminstitutet | No terms stated (robots.txt returns 404). Charts credit Filmägarnas Kontrollbyrå. Cite "Source: Filminstitutet, Filmåret i siffror; data from Filmägarnas Kontrollbyrå". |
| Svenska Spel | Site footer says it is protected by copyright law (upphovsrättslagen). Figures are cited to the specific report. |
| Spelinspektionen | No terms on the statistics page. robots.txt allows all. |
| Tillväxtverket | Official statistics. Terms not verified. |
| Systembolaget | **Restrictive.** Terms allow copying for private use only and forbid automated tools for providing information about alcoholic beverages. Not fetched until the owner decides. |
| CAN | No reuse terms stated. |
| SEC EDGAR (US filers and foreign 20-F/6-K filers) | US government data, public domain. Fair-access policy applies. |
| Company investor-relations sites (Novo Nordisk, Inditex, H&M, L'Oréal, Entain, others) | Terms not verified. Figures will be cited to the specific report. |

## Caveats

- **COVID 2020-2021.** Restrictions closed or limited restaurants and cinemas in 2020-2021. Falls in those years reflect closures, not a money (income) effect.
- **Nominal vs real.** Current-price (nominal) series rise with inflation. Where a source has fixed prices or a volume measure, both are kept. Do not compare a nominal line with a real one.
- **Company figures.** Revenue is global and affected by exchange rates, and is kept in each company's reporting currency for now. Fiscal years differ: H&M ends 30 November, Diageo 30 June, Inditex 31 January, Apple late September.
- **Structural breaks.** Swedish gambling was re-regulated on 1 January 2019. SCB guest nights stop in 2021 and continue at Tillväxtverket from 2022. SCB consumption tables follow COICOP 2018. See `known_breaks` in `sources.yaml`.
