"""
Filter for the ex parte reexamination transmittal form page.
Returns True if the page should be excluded (filtered out).
"""

# Key phrases (matched after normalizing page text)
TRANSMITTAL_PHRASE = (
    "Enclosed is a copy of the latest communication from the United States "
    "Patent and Trademark Office in the above identified ex parte reexamination "
    "proceeding (37 CFR 1.550(f))."
)

# Key phrases that identify the transmittal form (order matters for matching)
_TRANSMITTAL_KEY = "enclosed is a copy of the latest communication from the united states patent and trademark office"
_TRANSMITTAL_CFR = "37 cfr 1.550(f)"


def should_filter_page(page_text: str) -> bool:
    """Return True if this page is the transmittal form and should be excluded."""
    if not page_text or not page_text.strip():
        return False
    # Normalize: collapse whitespace, lowercase for matching
    normalized = " ".join(page_text.split()).lower()
    return _TRANSMITTAL_KEY in normalized and _TRANSMITTAL_CFR in normalized
