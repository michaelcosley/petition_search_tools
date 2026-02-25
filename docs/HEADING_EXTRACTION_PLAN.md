# Heading Extraction Enhancement Plan

This plan organizes the llm_review suggestions by priority and maps them to implementation phases. It also proposes new CSV columns to support the scoring pipeline.

---

## Proposed CSV Columns

| Column | Purpose |
|--------|---------|
| `raw_line` | Original line as extracted (before normalization) |
| `normalized_line` | Line after cleanup (ftfy, replacements, strip) |
| `source_file` | Path to source text file (keep existing) |
| `line_number` | Line number in source (keep existing) |
| `classification` | `KEEP` / `IGNORE` / `REVIEW` |
| `keep_score` | Sum of positive signal points |
| `ignore_score` | Sum of negative signal points |
| `matched_keep_rules` | Comma-separated rule IDs that fired (e.g. `K1,K3,K4`) |
| `matched_ignore_rules` | Comma-separated rule IDs that fired (e.g. `N1,N2`) |

**Simpler variant** (if you want smaller CSVs initially): drop `matched_keep_rules` and `matched_ignore_rules`, keep scores and classification only.

---

## Phase Overview

| Phase | Focus | Effort | Value |
|-------|-------|--------|-------|
| **1** | Normalization only (ftfy + key replacements) | Low | High – fixes mojibake, improves matching |
| **2** | Add `raw_line`, `normalized_line`, classification | Low | High – gives you a clean column + trash column |
| **3** | Scoring classifier (keep/ignore signals) | Medium | High – separates good vs trash |
| **4** | Rule IDs in CSV for debugging | Low | Medium – helps tune thresholds |
| **5** | Citation normalization, OCR typo fixes | Medium | Medium – reduces near-duplicates |
| **6** | De-hyphenation, full must-keep/ignore bundles | High | Lower – polish, edge cases |

---

## Phase 1: Normalization (Start Here)

**Goal:** Clean junk before scoring; no scoring yet. Still output all-caps lines, but add a normalized form.

| Suggestion | Add? | Notes |
|------------|------|-------|
| Unicode normalize (NFKC) | ✅ Yes | Low risk, helps consistency |
| `ftfy.fix_text()` | ✅ Yes | Fixes mojibake (§, quotes, dashes) |
| `Â§` → `§` replacement map | ✅ Yes | Already covered by ftfy; add as backup |
| Curly quotes → ASCII | ✅ Yes | ftfy handles; optional explicit map for corpus-specific cases |
| Em/en dash → `-` | ✅ Yes | Reduces noise |
| Strip leading `^[>\|:\.\-*~\s]+` | ✅ Yes | Removes table bullets, pipes |
| Collapse/trim whitespace | ✅ Yes | Standard cleanup |
| Citation normalization (C.F.R., § spacing) | ⏳ Phase 5 | Depends on Phase 3 working first |
| OCR typo fixes (CENTRA!, PERSUANT, etc.) | ⏳ Phase 5 | Add after scoring is stable |

**Output change:** Add `normalized_line` column; keep current `heading` as `raw_line` (or rename). Both in CSV.

---

## Phase 2: Raw + Normalized + Classification Column

**Goal:** Expose raw vs normalized and add a simple classification placeholder.

| Item | Notes |
|------|-------|
| Rename `heading` → `raw_line` | Or keep both: `raw_line` and `normalized_line` |
| Add `classification` column | Initially: all `REVIEW` (or derive from simple heuristics) |
| Keep all rows | No filtering yet; classification is for manual review / later scoring |

**Output:** CSV has `raw_line`, `normalized_line`, `source_file`, `line_number`, `classification`.

---

## Phase 3: Scoring Classifier

**Goal:** Compute keep_score and ignore_score; set classification from thresholds.

| Suggestion | Add? | Notes |
|------------|------|-------|
| Positive signals K1–K6 | ✅ Yes | Start with K1, K2, K3, K4; add K5, K6 if needed |
| Negative signals N1–N4 | ✅ Yes | N1 (boilerplate) and N2 (address) are highest value |
| Threshold: keep ≥ 6, ignore ≥ 6 | ✅ Yes | Tune after seeing results |
| Must-keep regex bundle | ✅ Yes | Use to boost score for clear headers |
| Must-ignore regex bundle | ✅ Yes | Use to boost ignore_score for addresses, table headers |
| 3-way: KEEP / IGNORE / REVIEW | ✅ Yes | REVIEW = ambiguous, needs human check |

**Output:** Add `keep_score`, `ignore_score`. Set `classification` from scores. Optionally add `matched_keep_rules`, `matched_ignore_rules` (Phase 4).

---

## Phase 4: Rule IDs for Debugging

**Goal:** Know *why* a line was kept or ignored.

| Item | Notes |
|------|-------|
| `matched_keep_rules` | e.g. `K1,K3,K4` |
| `matched_ignore_rules` | e.g. `N1,N2` |

Helps when tuning thresholds and adding/removing rules.

---

## Phase 5: Citation + OCR Typo Fixes

**Goal:** Normalize citations and common OCR errors so similar lines group better.

| Suggestion | Add? | Notes |
|------------|------|-------|
| C.E.R. / C.F.R. normalization | ✅ Yes | High impact for legal headers |
| PERSUANT → PURSUANT | ✅ Yes | Common typo |
| TH1S / THIS 1S → THIS | ✅ Yes | Contextual |
| CENTRA! → CENTRAL | ✅ Yes | Seen in your data |
| REEXANINATION variants → REEXAMINATION | ✅ Yes | Seen in your data |
| § spacing normalization | ⚠️ Optional | Nice for grouping; can defer |
| Roman numeral fixes (VIL → VII) | ⚠️ Optional | Add if you see many |

---

## Phase 6: Deferred / Optional

| Suggestion | Defer? | Reason |
|------------|--------|--------|
| De-hyphenate line breaks | ✅ Defer | Need paragraph/line context; more complex |
| Full common-word correction dict | ✅ Defer | Start with shortlist; expand if needed |
| Table row detection (many `\|`) | ⚠️ Consider for Phase 3 | Strong ignore signal; low effort |

---

## Recommended Implementation Order

1. **Phase 1** – Normalization pipeline (ftfy + replacements + strip). Output `raw_line` and `normalized_line`.
2. **Phase 2** – Add `classification` column (initially `REVIEW` for all).
3. **Phase 3** – Implement scoring (K1–K4, N1–N2 to start). Set classification from thresholds.
4. **Phase 4** – Add `matched_keep_rules` and `matched_ignore_rules` to CSV.
5. **Phase 5** – Add citation and OCR typo fixes to normalization.

---

## Config Considerations

Move tunable items into `config.json` or a separate `scoring_rules.json`:

- Thresholds: `keep_min`, `ignore_min`
- Enable/disable specific rules
- Replacement map (regex/substitutions)
- Optional: paths to custom keep/ignore regex lists

---

## Text File Output

The `.txt` output could be:

- **Option A:** Only `normalized_line` where `classification == KEEP`.
- **Option B:** All rows with a prefix, e.g. `[KEEP] `, `[IGNORE] `, `[REVIEW] `.
- **Option C:** Keep current behavior (all lines) until scoring is tuned, then switch to filtered.

Recommend **Option C** initially so you can compare before/after without losing data.
