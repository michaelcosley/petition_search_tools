#!/usr/bin/env python3
"""
Extract text from PDFs in data/pdf_files/ and write to data/text_files/,
preserving directory structure. Skips PDFs that already have a corresponding .txt.

Page boundaries: Uses form feed (\\f) between pages for programmatic splitting.
Each page also starts with a human-readable marker: --- PAGE N ---

To split by page: content.split("\\f")
To skip first 2 pages: "\\f".join(content.split("\\f")[2:])
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdf_files"
TEXT_DIR = ROOT / "data" / "text_files"


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract text from a PDF file. Uses form feed (\\f) between pages for
    programmatic splitting, plus human-readable '--- PAGE N ---' markers."""
    from pypdf import PdfReader

    reader = PdfReader(pdf_path)
    parts = []
    for i, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        marker = f"--- PAGE {i + 1} ---\n\n" if i > 0 else "--- PAGE 1 ---\n\n"
        parts.append(marker + text)
    return "\f".join(parts)


def main() -> None:
    if not PDF_DIR.exists():
        print(f"PDF directory not found: {PDF_DIR}")
        return

    pdf_files = sorted(PDF_DIR.rglob("*.pdf"))
    if not pdf_files:
        print(f"No PDF files found in {PDF_DIR}")
        return

    extracted = 0
    skipped = 0
    failed = 0

    for pdf_path in pdf_files:
        try:
            rel = pdf_path.relative_to(PDF_DIR)
        except ValueError:
            continue

        txt_path = TEXT_DIR / rel.with_suffix(".txt")
        if txt_path.exists():
            skipped += 1
            continue

        txt_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            text = extract_text_from_pdf(pdf_path)
            txt_path.write_text(text, encoding="utf-8")
            extracted += 1
            print(f"  {rel}")
        except Exception as e:
            failed += 1
            print(f"  Failed {rel}: {e}")

    print(f"\nExtracted: {extracted}, skipped (already exist): {skipped}, failed: {failed}")


if __name__ == "__main__":
    main()
