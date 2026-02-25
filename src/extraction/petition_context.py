"""
Detect when text indicates petitioning under or pursuant to a statute/CFR/MPEP citation.

Analyzes the raw text surrounding a citation to distinguish:
- petition_under: petition/request/terminated/filed under the cite
- pursuant_to: pursuant to / pursuant the cite / pursuant+cite (with or without space)
- in_accordance_with: in accordance with the cite
- "": just citing, no petition/pursuant context

Text is normalized before matching to handle OCR and inconsistent formats:
- pursuantto, pursuant_to, PURSUANTTO -> pursuant to
- pursuant37, pursuant35, pursuantCFR, pursuantMPEP -> pursuant <cite>
"""

import re


def _normalize_for_pursuant(text: str) -> str:
    """
    Normalize text before pursuant-pattern matching.
    Handles OCR variants and inconsistent spacing between 'pursuant' and citation.
    """
    if not text or not text.strip():
        return text
    s = text
    # Collapse multiple spaces
    s = re.sub(r"\s+", " ", s)
    # pursuantto, pursuant_to, PURSUANTTO -> pursuant to
    s = re.sub(r"\bpursuantto\b", "pursuant to", s, flags=re.I)
    s = re.sub(r"\bpursuant_to\b", "pursuant to", s, flags=re.I)
    # pursuant_the -> pursuant the (keep; different phrase)
    s = re.sub(r"\bpursuant_the\b", "pursuant the", s, flags=re.I)
    # pursuant + no space + citation start: insert space
    s = re.sub(r"\bpursuant(37)\b", r"pursuant \1", s, flags=re.I)
    s = re.sub(r"\bpursuant(35)\b", r"pursuant \1", s, flags=re.I)
    s = re.sub(r"\bpursuant(CFR)\b", r"pursuant \1", s, flags=re.I)
    s = re.sub(r"\bpursuant(C\.?F\.?R\.?)\b", r"pursuant C.F.R.", s, flags=re.I)
    s = re.sub(r"\bpursuant(MPEP)\b", r"pursuant \1", s, flags=re.I)
    s = re.sub(r"\bpursuant(U\.?\s*S\.?\s*C\.?)\b", r"pursuant U.S.C.", s, flags=re.I)
    # 37CFR, 35USC (no space) when after pursuant - insert space for pattern match
    s = re.sub(r"(pursuant\s+)(37)(CFR)\b", r"\1\2 \3", s, flags=re.I)
    s = re.sub(r"(pursuant\s+)(35)(USC)\b", r"\1\2 \3", s, flags=re.I)
    return s


# Citation pattern (USC, CFR, MPEP) - used to find citation in context
_CITATION_PAT = re.compile(
    r"\b(?:35|37)\s*U\.?\s*S\.?\s*C\.?\s*§?\s*\d[\d.]*(?:\([^)]+\))?|"
    r"\b(?:37|35)\s*(?:C\.?F\.?R\.?|CFR)\s*§?\s*\d[\d.]*(?:\([^)]+\))?|"
    r"\bCFR\s+§?\s*\d[\d.]*(?:\([^)]+\))?|"
    r"\bMPEP\s*§?\s*\d[\d.]*(?:\([^)]+\))?",
    re.I,
)

# Petition-under patterns: require petition-related phrase before "under".
# Excludes: rejection under, submission under, objection under, applicant under,
# patent owner under, affidavits under, declaration under, extension under, etc.
_PETITION_UNDER_PAT = re.compile(
    r"\b(?:"
    r"petitions?\s+filed\s+under\s+|"
    r"petition\s+under\s+|"
    r"petitions?\s+under\s+|"
    r"petitioning\s+under\s+|"
    r"request\s+under\s+|"
    r"terminated\s+under\s+|"
    r"limited\s+under\s+|"
    r"filed\s+under\s+|"
    r"consideration\s+under\s+|"
    r"grantable\s+petition\s+under\s+|"
    r"petition\s+to\s+(?:terminate|deny|vacate)[^.]*under\s+|"
    r"REQUEST\s+UNDER\s+|"
    r"Petition\s+Under\s+|"
    r"DECISION\s+ON\s+PETITION\s+UNDER\s+|"
    r"USPTO\s+Under\s+"
    r")(?:37|35)\s*(?:CFR|C\.?F\.?R\.?|U\.?S\.?C\.?)|"
    r"\b(?:petition|petitions|petitioning|request|terminated|filed|limited|consideration)\s+under\s+"
    r"(?:37|35)\s*(?:CFR|C\.?F\.?R\.?|U\.?S\.?C\.?)|"
    r"\b(?:petition|petitions|petitioning|request|terminated|filed|limited|consideration)\s+under\s+CFR\s+",
    re.I,
)

# Pursuant patterns (applied to normalized text):
# "pursuant to 37", "pursuant 37", "pursuant the 35", etc.
# After _normalize_for_pursuant, we have consistent spacing.
_PURSUANT_PAT = re.compile(
    r"\bpursuant\s+(?:to\s+)?(?:the\s+)?(?:37|35|CFR|C\.F\.R\.|MPEP|U\.S\.C\.)\b",
    re.I,
)

# In accordance with (exclude "submitted in accordance with" - submission procedure, not petition)
_IN_ACCORDANCE_PAT = re.compile(
    r"(?<!submitted\s)\bin\s+accordance\s+with\s+(?:37|35|CFR|MPEP)",
    re.I,
)


def get_petition_context(
    text: str,
    context_chars_before: int = 120,
    context_chars_after: int = 60,
) -> str:
    """
    Analyze text surrounding a citation and return petition context type.

    Args:
        text: Raw line or context containing the citation.
        context_chars_before: Chars before citation to consider (default 120).
        context_chars_after: Chars after citation to consider (default 60).

    Returns:
        "petition_under" | "pursuant_to" | "in_accordance_with" | ""
    """
    if not text or not text.strip():
        return ""

    # Find first citation match to scope context
    m = _CITATION_PAT.search(text)
    if not m:
        # No citation - check whole text for patterns (e.g. heading "PETITION UNDER 37 CFR")
        pass
    else:
        start = max(0, m.start() - context_chars_before)
        end = min(len(text), m.end() + context_chars_after)
        text = text[start:end]

    # Normalize for pursuant detection (OCR, inconsistent spacing)
    text = _normalize_for_pursuant(text)

    # Check in order of specificity
    if _PETITION_UNDER_PAT.search(text):
        return "petition_under"
    if _PURSUANT_PAT.search(text):
        return "pursuant_to"
    if _IN_ACCORDANCE_PAT.search(text):
        return "in_accordance_with"
    return ""
