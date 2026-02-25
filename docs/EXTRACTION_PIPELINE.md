# Section Headings Extraction Pipeline

Process diagram for extracting and normalizing section headings from USPTO petition decision text files.

## Flowchart

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        EXTRACT SECTION HEADINGS                               │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌──────────────────┐
  │  Text files     │  data/text_files/*.txt (with \f page markers)
  │  (PDF → text)    │
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ Page filtering   │  PTOL form filter, Transmittal form filter
  │ (optional)       │  (config: filter_ptol_forms, filter_transmittal_form)
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ For each line:   │
  │ is_all_caps?     │  At least one letter, all uppercase (or case_sensitive=false)
  └────────┬────────┘
           │ yes
           ▼
  ┌──────────────────┐
  │ normalize_line() │  ◄── MAIN NORMALIZATION
  └────────┬────────┘
           │
           │  ┌─────────────────────────────────────────────────────────────┐
           │  │ 1. NFKC Unicode normalization                                │
           │  │ 2. ftfy (fix encoding)                                      │
           │  │ 3. clean_citations()  ◄── MPEP/CFR/USC citation cleaner     │
           │  │ 4. OCR typo fixes (PERSUANT, REEXAMINATION, etc.)             │
           │  │ 5. Strip leading numbering (I., IV., 3., etc.)                │
           │  │ 6. Strip trailing punctuation                               │
           │  │ 7. Strip leading decorations (|, >, etc.)                     │
           │  └─────────────────────────────────────────────────────────────┘
           │
           ▼
  ┌──────────────────┐
  │ score_line()     │  KEEP rules (legal citations, DECISION, etc.)
  │                  │  IGNORE rules (addresses, form fields, etc.)
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ classify()      │  KEEP | IGNORE | REVIEW (based on keep_min, ignore_min)
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ get_category()  │  Lookup in config/category_mapping.json
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ merge_consecutive│  (optional, config: merge_multi_line_titles)
  │ _titles()        │  Merge consecutive lines that form document titles
  │                  │  → MergedTitle with category "Title", merged=True
  └────────┬────────┘
           │
           ▼
  ┌──────────────────┐
  │ Output          │  .txt (KEEP only) + .xlsx (all + deduplicated by raw_line)
  └─────────────────┘
```

## Multi-Line Title Merge

Consecutive all-caps lines that form a single document title are merged into one row:

- **Continuation signals**: Line ends with OF, THE, AND, FOR, UNDER, etc., or comma
- **Same file, consecutive line numbers**
- **Don't merge** when next line starts with I., II., 1., or is CONCLUSION, RELEVANT FACTS, etc.
- Merged rows get `category="Title"` and `merged=True` in Excel
- Config: `merge_multi_line_titles: true` (default)

## Citation Cleaner (clean_citations)

Runs inside `normalize_line()` after ftfy. Handles MPEP, CFR, USC citations:

| Stage | Examples |
|-------|----------|
| Encoding | Â§ → §, smart quotes removed |
| Leading noise | °37 CFR → 37 CFR, 15 37 CFR → 37 CFR |
| USC | 35 USC § 304 → 35 U.S.C. § 304 |
| CFR | 37 CFR 1.181 → 37 C.F.R. § 1.181, C.E.R. → C.F.R. |
| MPEP | 19 MPEP § 2261 → MPEP § 2261 |
| Multiple | §§ 1.181 / 1.182 → §§ 1.181, 1.182; AND removed |
| Failure cases | No over-normalization (e.g. "APPLICATION UNDER USC" stays) |

## How to Run

From project root:

```bash
python -m src.extraction.extract_section_headings
```

Output: `output/headings_YYYY-MM-DD.txt` and `output/headings_YYYY-MM-DD.xlsx` (sheet 1: all rows, sheet 2: deduplicated by raw_line with count)

## File Layout

```
src/extraction/
├── extract_section_headings.py   # Main extraction logic
├── normalization.py              # normalize_line (calls clean_citations)
├── categorization.py             # Category lookup
├── cleaners/
│   ├── citation_cleaner.py       # MPEP/CFR/USC normalization
│   └── tests/
│       └── test_citation_cleaner.py
└── tests/
    ├── test_normalization.py
    └── test_categorization.py
```
