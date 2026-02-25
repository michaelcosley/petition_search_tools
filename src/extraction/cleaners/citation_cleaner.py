"""
Clean and normalize MPEP, CFR, and USC citations in text.
Handles encoding garbage, OCR corruptions, spacing, and formatting.

Order of operations (per spec):
  1) Fix encoding
  2) Normalize acronyms (CFR, USC, MPEP)
  3) Insert § where missing
  4) Fix spacing around § and between CFR/section
  5) Fix malformed parentheses (OCR)
  6) Roman numeral OCR (MPEP context only)
  7) Strip trailing punctuation
"""

import re


def clean_citations(text: str) -> str:
    """
    Normalize MPEP, CFR, and USC citations.
    Syntactic normalization only—no semantic validation of section numbers.
    Does not normalize case law (U.S. Reports, USPQ, etc.).
    """
    if not text or not text.strip():
        return text

    s = text

    # --- 1. Encoding fixes ---
    s = s.replace("Â§", "§")

    # --- 1b. OCR: comma as decimal in section numbers (1,183 -> 1.183) ---
    # Match § 1,183 or CFR 1,183 or 2635,402(a) - use fixed-width lookbehinds
    s = re.sub(r"(§\s)(\d{1,4}),(\d{2,3})(?=\s|\)|$|\(|,)", r"\1\2.\3", s, flags=re.I)
    s = re.sub(r"(CFR\s)(\d{1,4}),(\d{2,3})(?=\s|\)|$|\(|,)", r"\1\2.\3", s, flags=re.I)
    s = re.sub(r"(C\.F\.R\.\s)(\d{1,4}),(\d{2,3})(?=\s|\)|$|\(|,)", r"\1\2.\3", s, flags=re.I)
    s = re.sub(r"(MPEP\s)(\d{1,4}),(\d{2,3})(?=\s|\)|$|\(|,)", r"\1\2.\3", s, flags=re.I)
    # 2635,402(a) - only when preceded by § or C.F.R. (avoid 90/013,069)
    s = re.sub(r"(§\s|C\.F\.R\.\s*§\s*)(\d{1,4}),(\d{2,3})(?=\([a-zA-Z0-9])", r"\1\2.\3", s, flags=re.I)
    s = s.replace("Â§Â§", "§§")
    s = re.sub(r"[8Â]\s*§", "§", s)
    s = s.replace("â€œ", "").replace("â€", "")
    s = re.sub(r'[""\u201c\u201d]', "", s)
    s = re.sub(r"[''`â€™]", "'", s)
    s = re.sub(r"[\u2013\u2014\u2015]", "–", s)

    # --- 2. Normalize acronyms (CFR, USC, MPEP) ---
    # Leading numeric noise ONLY when directly preceding CFR/USC (spec rule 8)
    # 735 U.S.C. -> 35 U.S.C., 737 CFR -> 37 C.F.R. (do NOT touch 51424 U.S. 319, USPQ)
    s = re.sub(r"\b735\s+U\.?\s*S\.?\s*C\.?\b", "35 U.S.C.", s, flags=re.I)
    s = re.sub(r"\b635\s+U\.?\s*S\.?\s*C\.?\b", "35 U.S.C.", s, flags=re.I)
    s = re.sub(r"\b737\s*C\.?F\.?R\.?\.?\b", "37 C.F.R.", s, flags=re.I)
    s = re.sub(r"\b637\s*C\.?F\.?R\.?\.?\b", "37 C.F.R.", s, flags=re.I)
    s = re.sub(r"\b2135\s+U\.?\s*S\.?\s*C\.?\b", "35 U.S.C.", s, flags=re.I)

    # 35 C.F.R. -> 37 C.F.R. (35 is USC title, 37 is CFR title; common OCR mix-up)
    s = re.sub(r"\b35\s+C\.F\.R\.", "37 C.F.R.", s, flags=re.I)

    # CFR variants -> C.F.R. (require E or F to avoid CR. in addresses)
    s = re.sub(r"\bCER§\b", "C.F.R. §", s, flags=re.I)
    s = re.sub(r"\bC\.EF\.R\.\b", "C.F.R.", s, flags=re.I)
    s = re.sub(r"\bC\.?E\.?F\.?R\.?\b", "C.F.R.", s, flags=re.I)
    s = re.sub(r"\bC\.?\s*[EF]\.?\s*R\.?\.?\b", "C.F.R.", s, flags=re.I)
    s = re.sub(r"\b(37|35)\s+C\.?R\.?\b", r"\1 C.F.R.", s, flags=re.I)

    # USC -> U.S.C. (only in 35/37 U.S.C. context)
    s = re.sub(r"\b(35|37)U\b", r"\1 U", s)  # 35U -> 35 U (before USC norm)
    s = re.sub(r"\b(35|37)\s+U\.?\s*S\.?\s*C\.?\b", r"\1 U.S.C.", s, flags=re.I)
    s = re.sub(r"\b(35|37)\s+USC\b", r"\1 U.S.C.", s, flags=re.I)
    s = re.sub(r"\b(35|37)\s+U\s+SC\.?\b", r"\1 U.S.C.", s, flags=re.I)

    # MPEP: (MPEP) -> MPEP, strip leading noise (3°, 19, etc.)
    s = re.sub(r"\(MPEP\)", "MPEP", s, flags=re.I)
    s = re.sub(r"^[°º]\s*", "", s)
    s = re.sub(r"^\d+°\s*", "", s)
    s = re.sub(r"^[\d\-]+\s+(?=MPEP\b)", "", s, flags=re.I)
    # Strip leading digits before 37/35 (e.g. "15 37 CFR" -> "37 CFR")
    s = re.sub(r"^(\d{1,2})\s+(?=37\s|35\s)", "", s)

    # --- 3. Insert missing § (statute/reg only, not case law) ---
    # OCR: 1.1.83 -> 1.183 (extra dot in section number)
    s = re.sub(r"(\d)\.(\d)\.(\d{2,})", r"\1.\2\3", s)
    _sec = r"\d[\d.]*(?:\([^)]+\))?"
    s = re.sub(r"\b35\s+U\.?\s*S\.?\s*C\.?\s+(" + _sec + r")", r"35 U.S.C. § \1", s, flags=re.I)
    s = re.sub(r"\b37\s+U\.?\s*S\.?\s*C\.?\s+(" + _sec + r")", r"37 U.S.C. § \1", s, flags=re.I)
    s = re.sub(r"\b(37|35)\s+C\.F\.R\.\s+(" + _sec + r")", r"\1 C.F.R. § \2", s, flags=re.I)
    s = re.sub(r"\bC\.F\.R\.\s+(" + _sec + r")", r"C.F.R. § \1", s, flags=re.I)
    s = re.sub(r"\bMPEP\s+(" + _sec + r")", r"MPEP § \1", s, flags=re.I)

    # --- 4. Fix spacing ---
    # 37CFR, 37C.F.R. (no space) -> 37 C.F.R.
    s = re.sub(r"\b(37|35)CFR\b", r"\1 C.F.R.", s, flags=re.I)
    s = re.sub(r"\b37C\.F\.R\.", "37 C.F.R.", s, flags=re.I)
    # 37CFR1 -> 37 C.F.R. (no section: § 1 likely incomplete OCR, e.g. 1,183 with rest dropped)
    s = re.sub(r"\b37CFR1\b", "37 C.F.R.", s, flags=re.I)
    # 37CFR + other section numbers -> 37 C.F.R. § X
    s = re.sub(r"\b37CFR(\d[\d.]*)", r"37 C.F.R. § \1", s, flags=re.I)
    # Missing space between CFR and section: 37 CFR1.530(d) -> 37 C.F.R. § 1.530(d)
    s = re.sub(r"\b(37|35)\s+C\.?F\.?R\.?(" + _sec + r")", r"\1 C.F.R. § \2", s, flags=re.I)
    s = re.sub(r"\bCFR(" + _sec + r")", r"C.F.R. § \1", s, flags=re.I)
    s = re.sub(r"\b(37|35)\s+C\.?F\.?R\.?\.?\s*§?\s*(" + _sec + r")", r"\1 C.F.R. § \2", s, flags=re.I)
    # Standalone 37/35 CFR (no section) -> 37 C.F.R.
    s = re.sub(r"\b(37|35)\s+C\.?F\.?R\.?\b", r"\1 C.F.R.", s, flags=re.I)
    # Spacing around §: C.F.R.§1.181 -> C.F.R. § 1.181
    s = re.sub(r"([A-Z\.])\s*§\s*(\d)", r"\1 § \2", s, flags=re.I)
    s = re.sub(r"§\s*(\d)", r"§ \1", s)
    s = re.sub(r"§§\s*(\d)", r"§§ \1", s)
    s = re.sub(r"§\s+§", "§§", s)
    # Missing space before 37/35 when preceded by letter
    s = re.sub(r"([A-Z])(37|35)(?=\s*C\.F\.R|U\.S\.C)", r"\1 \2", s, flags=re.I)

    # --- 5. Fix malformed parenthesis OCR ---
    # ({ -> ( (avoid double paren from {->()
    s = re.sub(r"\(\{", "(", s)
    # b} -> b), } -> ), { -> (, \( -> )(
    s = s.replace("}", ")")
    s = s.replace("{", "(")
    s = re.sub(r"\\\(", ")(", s)
    # (1]) or (I]) -> (II) - 1 and ] are OCR for Roman numeral I
    s = re.sub(r"\([1I]\]\)", "(II)", s, flags=re.I)
    # (]) -> (I) - ] is OCR for I
    s = re.sub(r"\(\]\)", "(I)", s)
    # )5) -> )(5) - missing open paren before digit in subsection
    s = re.sub(r"\)(\d)\)", r")(\1)", s)
    # (D(A) -> (D)(A) - missing ) between subsections
    s = re.sub(r"([a-zA-Z])\(([a-zA-Z])(?=\)|$)", r"\1)(\2", s)

    # --- 6. Roman numeral OCR (MPEP context only) ---
    def _fix_roman(m: re.Match) -> str:
        pre, roman, post = m.group(1), m.group(2), m.group(3)
        r = roman.upper()
        r = re.sub(r"VIL\b", "VII", r, flags=re.I)
        r = re.sub(r"I1\b", "II", r, flags=re.I)
        r = re.sub(r"IIL\b", "III", r, flags=re.I)
        r = re.sub(r"IID\b", "II", r, flags=re.I)
        r = re.sub(r"II1\b", "III", r, flags=re.I)
        r = re.sub(r"1I\b", "II", r, flags=re.I)
        return pre + r + post

    s = re.sub(
        r"(MPEP\s+§\s*\d[\d.]*\s+)([IVXLCDM0-9]+)([\.\s\)]|$)",
        _fix_roman,
        s,
        flags=re.I,
    )
    s = re.sub(
        r"(MPEP\s+§\s*\d[\d.]*\()([IVXLCDM0-9]+)(\)|$)",
        _fix_roman,
        s,
        flags=re.I,
    )
    # MPEP § 2265 VII. 45. -> MPEP § 2265 VII 45 (strip dot after Roman, trailing dot)
    s = re.sub(
        r"(MPEP\s+§\s*\d[\d.]*\s+[IVXLCDM]+)\.\s+(\d+)(\.\s*)$",
        r"\1 \2",
        s,
        flags=re.I,
    )

    # --- 7. Strip trailing punctuation ---
    s = re.sub(r"\)\.\s*$", ")", s)
    s = re.sub(r"(\.\d+(?:\([^)]+\))?)\)\s*$", r"\1", s)
    s = re.sub(r"\.{2,}\s*$", "", s)
    # Remove trailing . only when after digit (e.g. "302.") not after R/C (C.F.R., U.S.C.)
    s = re.sub(r"(\d)\.\s*$", r"\1", s)
    # Remove . after section number when followed by space (e.g. "MPEP § 724.02. If")
    s = re.sub(r"(§\s*\d[\d.]*(?:\([^)]+\))?)\.\s+", r"\1 ", s)
    s = re.sub(r"[\"',]\s*$", "", s)
    # Fix double dots (U.S.C.., C.F.R..) - run before final cleanup
    s = re.sub(r"U\.S\.C\.\.+", "U.S.C.", s)
    s = re.sub(r"C\.F\.R\.\.+", "C.F.R.", s)

    # Multiple sections
    s = re.sub(r"§§\s*(\d[^,\-]*)\s*/\s*(\d[^,\s]*)", r"§§ \1, \2", s, flags=re.I)
    s = re.sub(r",\s*AND\s+", ", ", s, flags=re.I)
    s = re.sub(r"§§\s*(\d[^,\-]*)\s*-\s*(\d[^,\s]*)", r"§§ \1–\2", s, flags=re.I)

    # Unrecoverable: remove § followed by garbage
    s = re.sub(r"§\s*[A-Z][A-Z0-9@#$%^&*()]*\s*\)?", "", s)
    # Remove CFR/USC followed by garbage (e.g. "37 C.F.R. LA7G@)")
    s = re.sub(r"\b(37|35)\s+C\.F\.R\.\s+[A-Z][A-Z0-9@#$%^&*()]*\s*\)?\s*$", r"\1 C.F.R.", s, flags=re.I)

    s = re.sub(r"\s+,\s*", ", ", s)
    # Final pass: insert § if still missing (catches edge cases)
    s = re.sub(r"\b35\s+U\.S\.C\.\s+(\d[\d.]*(?:\([^)]+\))?)", r"35 U.S.C. § \1", s, flags=re.I)
    s = re.sub(r"\b37\s+U\.S\.C\.\s+(\d[\d.]*(?:\([^)]+\))?)", r"37 U.S.C. § \1", s, flags=re.I)
    s = re.sub(r"\b(37|35)\s+C\.F\.R\.\s+(\d[\d.]*(?:\([^)]+\))?)", r"\1 C.F.R. § \2", s, flags=re.I)
    # C.F.R. § without 37/35 prefix -> 37 C.F.R. § (default CFR title)
    s = re.sub(r"(?<!35 )(?<!37 )\bC\.F\.R\.\s*§", "37 C.F.R. §", s, flags=re.I)
    # Ensure C.F.R. and U.S.C. have trailing dot when at end
    s = re.sub(r"\b(37|35)\s+C\.F\.R\s*$", r"\1 C.F.R.", s, flags=re.I)
    s = re.sub(r"\b(35|37)\s+U\.S\.C\s*$", r"\1 U.S.C.", s, flags=re.I)
    return " ".join(s.split())
