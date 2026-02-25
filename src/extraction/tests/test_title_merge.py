"""Tests for multi-line title merge logic."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from src.extraction.extract_section_headings import INPUT_DIR, extract_headings
from src.extraction.normalization import normalize_line
from src.extraction.title_merge import (
    MergedTitle,
    looks_like_continuation,
    merge_consecutive_titles,
)


# --- looks_like_continuation ---


@pytest.mark.parametrize(
    "line_a,line_b",
    [
        ("DECISION ON", "PETITION UNDER 37 C.F.R. § 1.181"),
        ("RECONSIDERATION OF ORIGINAL PETITION TO THE USPTO DIRECTOR UNDER 37", "CFR. § 1.183 FOR AUTHORIZATION"),
        ("DECISION DISMISSING PATENT", "OWNER'S PETITION TO VACATE"),
        ("DECISION DISMISSING", "PETITIONS FILED"),
        ("C.F.R. § 1.181 REQUESTING WITHDRAWAL OF THE FINAL REJECTION AND ENTRY", "OF PATENT OWNER AMENDMENT"),
        ("REQUIREMENTS FOR A SHOWING OF SUFFICIENT", "CAUSE AND AN EXTENSION FOR A REASONABLE"),
        ("CAUSE AND AN EXTENSION FOR A REASONABLE", "TIME"),
        # Truncated "Decision on Petition" + continuation
        ("DECISION ON PETITION", "UNDER 37 C.F.R. § 1.181"),
        ("DECISION ON PETITIONS", "UNDER 37 C.F.R. § 1.182"),
        ("DECISION ON PETITION UNDER", "37 C.F.R. § 1.181"),
        # ": DECISION" continuation format (normalize strips ":" -> DECISION, DISMISSING PETITION)
        ("DECISION", "DISMISSING PETITION"),
        ("DECISION", "GRANTING"),
        ("DISMISSING PETITION", "TO WAIVE § 1.550"),
        # Numbered decision blocks (use normalized - merge passes normalized_line)
        (normalize_line("1. THIS IS A DECISION ON THE PETITION FILED 11/30/22."), normalize_line("2. THIS DECISION IS ISSUED PURSUANT TO:")),
        (normalize_line("1. THIS IS A DECISION ON THE PETITION FILED 03/07/2024."), normalize_line("2. THIS DECISION IS ISSUED PURSUANT TO:")),
        (normalize_line("2. THIS DECISION IS ISSUED PURSUANT TO:"), "A. XX 37 CFR 1.550(c) — The time for taking any action"),
    ],
)
def test_looks_like_continuation_yes(line_a: str, line_b: str) -> None:
    assert looks_like_continuation(line_a, line_b, same_file=True, consecutive_lines=True) is True


@pytest.mark.parametrize(
    "line_a,line_b",
    [
        ("CONCLUSION", "RELEVANT FACTS"),
        ("I. SUMMARY", "II. BACKGROUND"),
        ("DECISION ON PETITION", "I. RELEVANT FACTS"),
        ("BACKGROUND", "DISCUSSION"),
    ],
)
def test_looks_like_continuation_no(line_a: str, line_b: str) -> None:
    assert looks_like_continuation(line_a, line_b, same_file=True, consecutive_lines=True) is False


def test_looks_like_continuation_different_file() -> None:
    assert looks_like_continuation("DECISION ON", "PETITION UNDER", same_file=False, consecutive_lines=True) is False


def test_looks_like_continuation_non_consecutive() -> None:
    assert looks_like_continuation("DECISION ON", "PETITION UNDER", same_file=True, consecutive_lines=False) is False


# --- merge_consecutive_titles ---


@dataclass
class _Row:
    raw_line: str
    normalized_line: str
    source_file: str
    line_number: int
    classification: str = "KEEP"
    keep_score: int = 10
    ignore_score: int = 0
    matched_keep_rules: str = "K1"
    matched_ignore_rules: str = ""
    category: str = ""


def _row(raw: str, norm: str, source: str, line: int, **kw) -> _Row:
    defaults = dict(
        raw_line=raw,
        normalized_line=norm,
        source_file=source,
        line_number=line,
        classification="KEEP",
        keep_score=10,
        ignore_score=0,
        matched_keep_rules="K1",
        matched_ignore_rules="",
        category="",
    )
    defaults.update(kw)
    return _Row(**defaults)


def test_merge_two_consecutive_lines() -> None:
    rows = [
        _row("DECISION ON", "DECISION ON", "file.txt", 21),
        _row("PETITION UNDER 37 CFR 1.181", "PETITION UNDER 37 C.F.R. § 1.181", "file.txt", 22),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 1
    assert isinstance(result[0], MergedTitle)
    assert result[0].merged_count == 2
    assert result[0].category == "Title"
    assert "DECISION ON" in result[0].raw_line
    assert "PETITION UNDER" in result[0].raw_line


def test_merge_three_lines() -> None:
    rows = [
        _row("REQUIREMENTS FOR A SHOWING OF SUFFICIENT", "REQUIREMENTS FOR A SHOWING OF SUFFICIENT", "file.txt", 10),
        _row("CAUSE AND AN EXTENSION FOR A REASONABLE", "CAUSE AND AN EXTENSION FOR A REASONABLE", "file.txt", 11),
        _row("TIME", "TIME", "file.txt", 12),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 1
    assert isinstance(result[0], MergedTitle)
    assert result[0].merged_count == 3
    assert "SUFFICIENT" in result[0].raw_line
    assert "TIME" in result[0].raw_line


def test_no_merge_when_section_start() -> None:
    rows = [
        _row("DECISION ON PETITION", "DECISION ON PETITION", "file.txt", 20),
        _row("I. RELEVANT FACTS", "RELEVANT FACTS", "file.txt", 21),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2
    assert not isinstance(result[0], MergedTitle)
    assert not isinstance(result[1], MergedTitle)


def test_no_merge_different_files() -> None:
    rows = [
        _row("DECISION ON", "DECISION ON", "file1.txt", 21),
        _row("PETITION UNDER", "PETITION UNDER", "file2.txt", 21),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_no_merge_non_consecutive_lines() -> None:
    rows = [
        _row("DECISION ON", "DECISION ON", "file.txt", 21),
        _row("PETITION UNDER", "PETITION UNDER", "file.txt", 23),  # gap
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_no_merge_standalone_sections() -> None:
    rows = [
        _row("DECISION DISMISSING", "DECISION DISMISSING", "file.txt", 24),
        _row("CONCLUSION", "CONCLUSION", "file.txt", 25),
    ]
    result = merge_consecutive_titles(rows)
    # CONCLUSION is standalone - should not merge
    assert len(result) == 2


def test_no_merge_uspto_header() -> None:
    """USPTO header should not merge with next line."""
    rows = [
        _row("UNITED STATES PATENT AND TRADEMARK OFFICE", "UNITED STATES PATENT AND TRADEMARK OFFICE", "file.txt", 1),
        _row("BEFORE THE PATENT TRIAL AND APPEALS BOARD", "BEFORE THE PATENT TRIAL AND APPEALS BOARD", "file.txt", 2),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_no_merge_address_continuation() -> None:
    """Address line ending with comma + city/state/zip should not merge."""
    rows = [
        _row("1395 BRICKELL AVENUE, SUITE 700", "1395 BRICKELL AVENUE, SUITE 700", "file.txt", 10),
        _row("MIAMI FL 33131", "MIAMI FL 33131", "file.txt", 11),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_no_merge_form_field() -> None:
    """REEXAMINATION CONTROL NO. line should not merge."""
    rows = [
        _row("SOME HEADER", "SOME HEADER", "file.txt", 5),
        _row("REEXAMINATION CONTROL NO. : 90013949 PATENT NO. : D778103", "REEXAMINATION CONTROL NO. : 90013949", "file.txt", 6),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_no_merge_party_block() -> None:
    """Party block (PATENT OWNER + THIRD PARTY REQUESTER) must not merge into Title."""
    rows = [
        _row(
            "PATENT OWNER: SHIELLS LAW FIRM P.C 5718 WESTHEIMER RD SUITE 1000 HOUSTON, TX 77057",
            "PATENT OWNER: SHIELLS LAW FIRM P.C 5718 WESTHEIMER RD SUITE 1000 HOUSTON, TX 77057",
            "file.txt",
            160,
        ),
        _row(
            "THIRD PARTY REQUESTER: MARK C. NELSON, ESQ. BARNES & THORNBURG LLP 2121 NORTH PEARL STREET SUITE 700 DALLAS, TX 75201",
            "THIRD PARTY REQUESTER: MARK C. NELSON, ESQ. BARNES & THORNBURG LLP 2121 NORTH PEARL STREET SUITE 700 DALLAS, TX 75201",
            "file.txt",
            161,
        ),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2
    assert not isinstance(result[0], MergedTitle)
    assert not isinstance(result[1], MergedTitle)


def test_no_merge_metadata_plus_address() -> None:
    """Form metadata + address block must not merge into Title."""
    rows = [
        _row(
            "REEXAMINATION CONTROL NO. : 90013949 PATENT NO. : D778103 ART UNIT : 2900",
            "REEXAMINATION CONTROL NO. : 90013949 PATENT NO. : D778103 ART UNIT : 2900",
            "file.txt",
            1,
        ),
        _row(
            "30 ROCKEFELLER PLAZA 20TH FLOOR NEW YORK, NY 10112",
            "30 ROCKEFELLER PLAZA 20TH FLOOR NEW YORK, NY 10112",
            "file.txt",
            2,
        ),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2


def test_merge_cap_prevents_runaway() -> None:
    """Max merged lines (4) prevents runaway merges."""
    rows = [
        _row("PATENT OWNER: A", "PATENT OWNER: A", "file.txt", 1),
        _row("LINE2", "LINE2", "file.txt", 2),
        _row("LINE3", "LINE3", "file.txt", 3),
        _row("LINE4", "LINE4", "file.txt", 4),
        _row("LINE5", "LINE5", "file.txt", 5),
    ]
    # First row is IGNORE-like (PATENT OWNER) - won't merge. But if we use non-party lines:
    # Actually the spec says PATENT OWNER: A - so first line has _NO_TITLE_MERGE, won't merge with LINE2.
    # Let me use a different example: DECISION ON + 4 continuations. We cap at 4 merged lines.
    rows = [
        _row("DECISION ON", "DECISION ON", "file.txt", 1),
        _row("PETITION UNDER", "PETITION UNDER", "file.txt", 2),
        _row("37 CFR 1.181", "37 C.F.R. § 1.181", "file.txt", 3),
        _row("FOR RECONSIDERATION", "FOR RECONSIDERATION", "file.txt", 4),
        _row("OF THE REJECTION", "OF THE REJECTION", "file.txt", 5),
    ]
    result = merge_consecutive_titles(rows)
    # Should merge at most 4 lines (1-4), line 5 stays separate
    assert len(result) == 2
    assert isinstance(result[0], MergedTitle)
    assert result[0].merged_count == 4
    assert not isinstance(result[1], MergedTitle)
    assert result[1].line_number == 5


def test_no_merge_ignore_rows() -> None:
    """IGNORE rows must never be merged into a title."""
    rows = [
        _row("DECISION ON", "DECISION ON", "file.txt", 1),
        _row("PATENT OWNER: STEVEN J SHATTIL", "PATENT OWNER: STEVEN J SHATTIL", "file.txt", 2, classification="IGNORE"),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2
    assert not isinstance(result[0], MergedTitle)


def test_merge_reconsideration_title() -> None:
    """True title: RECONSIDERATION OF ... + CFR continuation should merge and get Title."""
    rows = [
        _row(
            "RECONSIDERATION OF ORIGINAL PETITION TO THE USPTO DIRECTOR UNDER 37",
            "RECONSIDERATION OF ORIGINAL PETITION TO THE USPTO DIRECTOR UNDER 37",
            "file.txt",
            10,
        ),
        _row("CFR. § 1.183 FOR AUTHORIZATION", "CFR. § 1.183 FOR AUTHORIZATION", "file.txt", 11),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 1
    assert isinstance(result[0], MergedTitle)
    assert result[0].category == "Title"
    assert "RECONSIDERATION" in result[0].raw_line


def test_citation_bundle_not_title() -> None:
    """Citation bundle (15 37 CFR 1.510...) does not start as title - merged gets KEEP not Title."""
    rows = [
        _row("15 37 CFR 1.510(6)(5). 16 MPEP 2266.03.", "15 37 C.F.R. § 1.510(6)(5). 16 MPEP § 2266.03.", "file.txt", 1),
        _row("MORE TEXT", "MORE TEXT", "file.txt", 2),
    ]
    # Citation line doesn't end with continuation signal for "MORE TEXT", so they might not merge.
    # If they did merge, first line doesn't match _TITLE_START, so category would be empty.
    # Let's use a case where they would merge: e.g. "37 CFR" + "1.510" - line ends with digit.
    rows = [
        _row("15 37 CFR", "15 37 C.F.R.", "file.txt", 1),
        _row("1.510(6)(5). 16 MPEP 2266.03.", "1.510(6)(5). 16 MPEP § 2266.03.", "file.txt", 2),
    ]
    result = merge_consecutive_titles(rows)
    # May or may not merge depending on looks_like_continuation. "15 37 CFR" ends with CFR - not in _CONTINUATION_ENDINGS.
    # "15 37 C.F.R." - last word C.F.R. - not in set. So they might not merge.
    # Use a clearer case: pure citation bundle that could merge with something - e.g. "°37 CFR. § 1.183." + "10 MPEP 2272."
    # Actually the key test is: if we have a citation-only line that gets merged, it should NOT become Title.
    # Simpler: two lines that DO merge (e.g. "MPEP 2248" + "RESPONSE TIMES") - first doesn't match _TITLE_START.
    rows = [
        _row("MPEP 2248", "MPEP § 2248", "file.txt", 1),
        _row("RESPONSE TIMES ARE SET TO EXPIRE", "RESPONSE TIMES ARE SET TO EXPIRE", "file.txt", 2),
    ]
    # "MPEP 2248" - short, no period - might be continuation. But "RESPONSE" doesn't start with section.
    # "MPEP 2248" ends with digit - not in continuation. len < 45 and no period - True! So they merge.
    result = merge_consecutive_titles(rows)
    assert len(result) == 1
    assert isinstance(result[0], MergedTitle)
    # First line "MPEP 2248" does NOT match _TITLE_START -> category should be empty, not Title
    assert result[0].category != "Title"


def test_extract_headings_truncated_title_lookahead(tmp_path: Path, monkeypatch) -> None:
    """Truncated 'DECISION ON PETITION' merges with next line 'UNDER 37 C.F.R. § 1.181' even if not all-caps."""
    monkeypatch.setattr(
        "src.extraction.extract_section_headings.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "test.txt").write_text(
        "SOME HEADER\n"
        "DECISION ON PETITION\n"
        "Under 37 C.F.R. § 1.181\n"  # mixed case - would not be extracted alone
        "I. RELEVANT FACTS\n",
        encoding="utf-8",
    )
    rows = extract_headings()
    # Should have merged "DECISION ON PETITION" + "Under 37 C.F.R. § 1.181"
    titles = [r for r in rows if "DECISION ON PETITION" in r.raw_line and "1.181" in r.raw_line]
    assert len(titles) >= 1, f"Expected merged title, got: {[r.raw_line for r in rows]}"
    assert "UNDER 37" in titles[0].raw_line.upper() or "1.181" in titles[0].raw_line


def test_extract_headings_standalone_decision_category(tmp_path: Path, monkeypatch) -> None:
    """Standalone 'DECISION' before 'In view of the foregoing' gets category Decision; otherwise Title."""
    monkeypatch.setattr(
        "src.extraction.extract_section_headings.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "test.txt").write_text(
        "SOME HEADER\n"
        "DECISION\n"
        "In view of the foregoing, the petition is denied.\n"
        "---\n"
        ": DECISION\n"
        ": DISMISSING PETITION\n",
        encoding="utf-8",
    )
    rows = extract_headings()
    decision_rows = [r for r in rows if "DECISION" in r.raw_line]
    assert len(decision_rows) >= 2
    # First: standalone "DECISION" before "In view of..." -> Decision
    r1 = next((r for r in decision_rows if r.raw_line.strip() == "DECISION"), None)
    assert r1 is not None, f"Expected standalone DECISION row, got: {[r.raw_line for r in rows]}"
    assert r1.category == "Decision", f"Expected Decision, got {r1.category}"
    # Second: ": DECISION" continuation -> Title (or merged with next line)
    r2 = next((r for r in decision_rows if r.raw_line.strip() == ": DECISION"), None)
    if r2:
        assert r2.category == "Title", f"Expected Title for : DECISION, got {r2.category}"


@pytest.mark.parametrize(
    "next_line",
    [
        "For the reasons set forth above, the petition is GRANTED.",
        "In view of the forgoing, the petition is GRANTED-IN-PART.",
        "I. Standard of Review",
        "I. Requester's November 8, 2021 petition in opposition to patent owner's filing",
        "I. Petition to vacate order and terminate the reexamination for lack of SNQ",
        "Petitioner requests that the documents submitted under seal be expunged.",
        "Relevant Statutes, Regulations, and Practice",
        "Issues Presented",
        "The requester petitions the Office to waive the provisions of 37 CFR § 1.550(g).",
        "37 C.F.R. §1.181 provides (in part):",
        "In the above identified petition, Patent Owner requests expungement.",
        "Patent owner petitions for reopening of prosecution after allowance.",
    ],
)
def test_extract_headings_decision_body_starts_are_decision(tmp_path: Path, monkeypatch, next_line: str) -> None:
    """Standalone DECISION followed by body-opening text should be categorized as Decision."""
    monkeypatch.setattr(
        "src.extraction.extract_section_headings.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "test.txt").write_text(
        "HEADER\n"
        "DECISION\n"
        f"{next_line}\n",
        encoding="utf-8",
    )
    rows = extract_headings()
    row = next((r for r in rows if r.raw_line.strip() == "DECISION"), None)
    assert row is not None, f"Expected DECISION row, got: {[r.raw_line for r in rows]}"
    assert row.category == "Decision", f"Expected Decision, got {row.category} for next line: {next_line}"
