"""
Normalize section heading lines: fix OCR junk, strip numbering, clean punctuation.
"""

import re
import unicodedata

import ftfy

from src.extraction.cleaners.citation_cleaner import clean_citations

# Strip leading decorations (pipes, bullets, etc.)
_STRIP_LEADING = re.compile(r"^[>\|:\.\-*~\s]+")

# Leading artifacts from OCR (before general strip)
_LEADING_ARTIFACTS = [
    (re.compile(r"^'N\s*\|\s*", re.I), ""),
    (re.compile(r"^\|\s*\d+\.\s*"), ""),
    (re.compile(r"^'\d*\.\s*"), ""),
    (re.compile(r"^['\\]\s*"), ""),
    (re.compile(r"^[IVX]*\],?\s*", re.I), ""),  # I], II], etc.
]


def normalize_line(raw: str) -> str:
    """Normalize a line: NFKC, ftfy, citation cleanup, strip decorations, OCR fixes."""
    s = raw.strip()
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    s = ftfy.fix_text(s)
    # Strip leading OCR artifacts ('N | , ' , '3. , | 3. , ', \ , I], )
    for pat, repl in _LEADING_ARTIFACTS:
        s = pat.sub(repl, s)
    # Fix UNDER§ -> UNDER § (missing space before §)
    s = re.sub(r"\bUNDER§", "UNDER §", s, flags=re.I)
    # Citation cleaner (MPEP, CFR, USC normalization)
    s = clean_citations(s)
    # OCR typo fixes (non-citation)
    s = re.sub(r"\bPERSUANT\b", "PURSUANT", s, flags=re.I)
    s = re.sub(r"\bTH(?:1|!)S\b", "THIS", s, flags=re.I)
    s = re.sub(r"\b(?:1|!)S\b", "IS", s, flags=re.I)
    s = re.sub(r"\bTHISIS\b", "THIS IS", s, flags=re.I)
    s = re.sub(r"\bCENTRA!\b", "CENTRAL", s, flags=re.I)
    s = re.sub(r"\bREEXANINATION\b", "REEXAMINATION", s, flags=re.I)
    s = re.sub(r"\bREEXAMINAT\.\b", "REEXAMINATION", s, flags=re.I)
    s = re.sub(r"\bREVEW\b", "REVIEW", s, flags=re.I)
    s = re.sub(r"\bPRODCEDURAL\b", "PROCEDURAL", s, flags=re.I)
    s = re.sub(r"\bSTATUES\b", "STATUTES", s, flags=re.I)
    s = re.sub(r"\bSTATUTES\s+ANB\b", "STATUTES AND", s, flags=re.I)
    s = re.sub(r"\bANB\b", "AND", s, flags=re.I)
    s = re.sub(r"\bAPPLICARLE\b", "APPLICABLE", s, flags=re.I)
    s = re.sub(r"\bPUSUANT\b", "PURSUANT", s, flags=re.I)
    s = re.sub(r"\bSUFFICENT\b", "SUFFICIENT", s, flags=re.I)
    s = re.sub(r"\bRTINENT\b", "PERTINENT", s, flags=re.I)
    s = re.sub(r"\bDISMSSING\b", "DISMISSING", s, flags=re.I)
    # Header block OCR variants
    s = re.sub(r"\bCENTRAL\s+NEEXARINATIO\b", "CENTRAL REEXAMINATION", s, flags=re.I)
    s = re.sub(r"\bCES\s+RALRSEXAMINATIONUNIT\b", "CENTRAL REEXAMINATION UNIT", s, flags=re.I)
    s = re.sub(r"^L\s+", "I. ", s, flags=re.I)  # "L SUMMARY" → "I. SUMMARY" (OCR)
    s = re.sub(r"^WI\.\s+", "VI. ", s, flags=re.I)  # "WI. RELEVANT" → "VI. RELEVANT" (OCR)
    # Strip leading "A " (OCR for "I. " in "A CONCLUSION")
    s = re.sub(r"^A\s+", "", s, flags=re.I)
    # Strip leading numbering (3. , IV. , I]. , 1]. , 8, , etc.)
    # Use [IVX] only (not D,L,C,M) to avoid stripping "D" from "DECISION"
    # Use (?!\d) after digit+[.,] to avoid stripping "1." from "1.181"
    s = re.sub(r"^(?:[IVX]+\]?[.)]?|\d+\]?[.,](?!\d))\s*", "", s, flags=re.I)
    # Remove name prefix before heading (e.g. "FISHER, MICHELLE : DECISION ON PETITION")
    s = re.sub(r"^[A-Z][A-Z\s]*,\s*[A-Z][A-Z\s,\.]*:\s*", "", s)
    # Strip trailing punctuation junk (including :, !, em/en dash, *®)
    s = re.sub(r"\s*[*®\u00ae]+$", "", s)
    s = re.sub(r"\s*[.\-;,'\s:!\u2013\u2014\u2015]+$", "", s)
    # Strip leading decorations
    s = _STRIP_LEADING.sub("", s)
    s = " ".join(s.split())
    return s.strip()
