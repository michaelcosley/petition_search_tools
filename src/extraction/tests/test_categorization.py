"""Tests for categorization module."""

import pytest

from src.extraction.categorization import get_category
from src.extraction.normalization import normalize_line


# Test data: (normalized_line, expected_category)
# Uses the normalized form as input (result of normalize_line)
CATEGORIZATION_CASES = [
    ("DECISION", "Decision"),
    ("CONCLUSION", "Conclusion"),
    ("ADDITIONAL DISCUSSION", "Discussion"),
    ("FURTHER DISCUSSION OF THE PETITION REQUIREMENTS", "Discussion"),
    ("DISCUSSION", "Discussion"),
    ("FORMAL MATTERS", "Formal Matters"),
    ("RULES AND FOR SUMMARY TERMINATION OF REEXAMINATION, AS A", "Petition"),
    ("PETITION FOR SUSPENSION OF THE RULES AND FOR SUMMARY", "Petition"),
    ("THE RULES AND FOR SUMMARY TERMINATION OF REEXAMINATION, AS A", "Petition"),
    ("SUSPENSION OF THE RULES AND FOR SUMMARY TERMINATION OF", "Petition"),
    ("PETITION BASED ON UNINTENTIONAL DELAY", "Petition"),
    ("PETITION FOR SUSPENSION OF THE RULES AND FOR SUMMARY TERMINATION OF", "Petition"),
    ("FOR SUSPENSION OF THE RULES AND FOR SUMMARY TERMINATION OF", "Petition"),
    ("PROCEDURAL HISTORY", "Procedural History"),
    ("RELEVANT PROCEDURAL HISTORY", "Procedural History"),
    ("MOST RELEVANT PROCEDURAL HISTORY TO PETITION", "Procedural History"),
    ("PETITION REQUIREMENTS", "Requirements"),
    ("RELEVANT BACKGROUND", "Statement of Facts"),
    ("REVIEW OF RELEVANT FACTS", "Statement of Facts"),
    ("BACKGROUND", "Statement of Facts"),
    ("FACTUAL FINDINGS", "Statement of Facts"),
    ("PERTINENT BACKGROUND", "Statement of Facts"),
    ("STATEMENT OF RELEVANT FACTS", "Statement of Facts"),
    ("REVIEW OF RELEVANT FACTS", "Statement of Facts"),
    ("REVIEW OF THE RELEVANT FACTS", "Statement of Facts"),
    ("BRIEF STATEMENT OF RELEVANT FACTS", "Statement of Facts"),
    ("BACKGROUND AND ANALYSIS", "Statement of Facts"),
    ("RELEVANT BACKGROUND", "Statement of Facts"),
    ("RELEVANT FACTS", "Statement of Facts"),
    ("REVIEW OF THE PERTINENT BACKGROUND", "Statement of Facts"),
    ("SUMMARY", "Summary"),
    ("STATUS OF CLAIMS", "Status of Claims"),
    ("STATUS OF THE CLAIMS", "Status of Claims"),
    ("APPLICABLE LAW, RULES AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    ("STATUTES AND REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("RELEVANT AUTHORITY", "Statutes, Regulations, and Procedures"),
    # Laws and regs (from CSV test cases)
    ("RELEVANT REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("STATUTES, REGULATIONS, PATENT EXAMINING PROCEDURES", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE LAWS AND REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("RELEVANT PROSECUTION HISTORY", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE RULES", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE LAWS, RULES AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE PROCEDURES", "Statutes, Regulations, and Procedures"),
    ("RELEVANT LAW AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    ("RELEVANT AUTHORITIES", "Statutes, Regulations, and Procedures"),
    ("APPENDIX OF RELEVANT STATUTES, REGULATIONS, PROCEDURES", "Statutes, Regulations, and Procedures"),
]


@pytest.mark.parametrize("normalized_line,expected_category", CATEGORIZATION_CASES)
def test_categorization(normalized_line: str, expected_category: str) -> None:
    """Test that get_category produces expected output for normalized lines."""
    assert get_category(normalized_line) == expected_category


def test_normalize_then_categorize() -> None:
    """Test full pipeline: raw -> normalize -> categorize."""
    # Raw input -> normalized -> category
    raw = "3. FORMAL MATTERS ;"
    normalized = normalize_line(raw)
    category = get_category(normalized)
    assert normalized == "FORMAL MATTERS"
    assert category == "Formal Matters"
