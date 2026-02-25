from pathlib import Path

from src.extraction.extract_titles import extract_titles


def test_extract_titles_mixed_case_fragments_merge(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "src.extraction.extract_titles.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "sample.txt").write_text(
        "TInre Swift et al. :\n"
        "US. Patent No.: 9,464,207 B2 -: DECISION\n"
        "Ex Parte Reexamination Proceeding : ON\n"
        "Control No.: 90/014,801 : PETITIONS\n",
        encoding="utf-8",
    )

    rows = extract_titles()
    assert rows, "Expected at least one extracted title row"
    assert any("DECISION ON PETITIONS" in r.normalized_line for r in rows), [r.normalized_line for r in rows]
    row = next(r for r in rows if "DECISION ON PETITIONS" in r.normalized_line)
    assert row.category == "Title"
    assert row.merged_count >= 3


def test_extract_titles_colon_decision_continuation(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "src.extraction.extract_titles.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "sample.txt").write_text(
        ": DECISION\n"
        ": DISMISSING PETITION\n",
        encoding="utf-8",
    )

    rows = extract_titles()
    assert rows, "Expected title extracted from ': DECISION' continuation format"
    assert any("DECISION DISMISSING PETITION" in r.normalized_line for r in rows)


def test_extract_titles_skip_non_fragment_lines(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "src.extraction.extract_titles.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "sample.txt").write_text(
        "TInre Swift et al. :\n"
        "Control No.: 90/014,801 :\n"
        "Ex Parte Reexamination Proceeding\n",
        encoding="utf-8",
    )

    rows = extract_titles()
    assert rows == []


def test_extract_titles_skip_standalone_decision_fragment(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "src.extraction.extract_titles.INPUT_DIR",
        tmp_path,
    )
    (tmp_path / "sample.txt").write_text(
        "US. Patent No.: 9,464,207 B2 -: DECISION\n",
        encoding="utf-8",
    )

    rows = extract_titles()
    assert rows == []
