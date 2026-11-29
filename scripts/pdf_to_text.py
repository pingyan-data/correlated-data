"""Extract plain text from the PDFs in raw/ into work/text/ (not committed; rebuilt on demand).

Run from the repo root (macOS, uses PDFKit through Swift):  python3 -I scripts/pdf_to_text.py
"""
import pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "work"


def main():
    exe = WORK / "bin" / "pdftext"
    exe.parent.mkdir(parents=True, exist_ok=True)
    if not exe.exists():
        subprocess.run(["swiftc", "-O", str(ROOT / "scripts" / "pdftext.swift"), "-o", str(exe)], check=True)
    for pdf in sorted((ROOT / "raw").glob("*/*.pdf")):
        out = WORK / "text" / pdf.parent.name / f"{pdf.stem}.txt"
        if out.exists() and out.stat().st_mtime >= pdf.stat().st_mtime:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(exe), str(pdf), str(out)], check=True, capture_output=True)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
