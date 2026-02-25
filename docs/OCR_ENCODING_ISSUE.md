# OCR Encoding Issue: Brief for Fixing OCR Settings

## The Problem

OCR output contains **mojibake** (encoding corruption). Specifically:

- **Observed:** `Â§` (A-circumflex + section sign)
- **Expected:** `§` (section sign only)
- **Affected context:** MPEP citations, e.g. `MPEP Â§ 2265 VI. 45.` should be `MPEP § 2265 VI. 45.`

The corruption is **not** in the PDFs or in downstream processing (our extraction scripts read files as UTF-8 correctly). The issue is introduced when the **OCR tool writes its output to disk**.

---

## Root Cause: Encoding Mismatch at Write Time

### Technical Explanation

1. The OCR engine correctly recognizes `§` (Unicode U+00A7) in the document.
2. In UTF-8, `§` is encoded as the bytes `0xC2 0xA7`.
3. **Bug:** When writing the text file, those UTF-8 bytes are misinterpreted as **Latin-1** (ISO-8859-1) or **Windows-1252**:
   - `0xC2` → decoded as character Â (A-circumflex)
   - `0xA7` → decoded as character § (section sign)
4. The resulting string `"Â§"` is then saved as UTF-8. The file on disk therefore contains the wrong characters baked in.

### Common Culprits

- OCR output encoding set to **ANSI**, **Western European**, **Latin-1**, or **Windows-1252** instead of **UTF-8**
- Default system code page (e.g. Windows CP1252) used when no encoding is explicitly set
- A script or pipeline that reads bytes with one encoding and writes with another
- Tool that assumes single-byte encoding for “extended” characters

---

## Required Fix

The OCR tool (or any script that produces the final text files) must:

1. **Write output files as UTF-8** when saving extracted text.
2. Ensure no *write* step uses Latin-1, Windows-1252, or system-default encoding for files containing symbols like §.

### What to Change in OCR Settings

- Set **output encoding** or **export encoding** to **UTF-8**.
- If the tool has a “Encoding” / “Character set” / “Code page” option, choose **UTF-8**.
- If using a script (e.g. Tesseract wrapper, custom pipeline), ensure `encoding="utf-8"` (or equivalent) when opening files for writing.

### Verification

After changing settings, re-run OCR on a document that contains `§`. The resulting text file should contain:

```
MPEP § 2265 VI. 45.
```

and **not**:

```
MPEP Â§ 2265 VI. 45.
```

---

## Other Characters That May Be Affected

The same UTF-8‑as‑Latin-1 misinterpretation can corrupt:

- `§` → `Â§`
- `–` (en-dash) → `â€` or similar
- `—` (em-dash) → `â€"` or similar
- `"` and `"` (curly quotes) → `â€œ`, `â€`
- `°` (degree) → `Â°`
- `©` → `Â©`
- `®` → `Â®`

If any of these appear wrong in the output, the same fix (use UTF-8 for output) applies.

---

## Summary for the Agent

**Issue:** OCR output files contain mojibake because UTF-8 byte sequences (e.g. for `§`) were misinterpreted as Latin-1/Windows-1252 during the write step, producing characters like `Â§` instead of `§`.

**Location:** The bug is in the OCR tool’s output/export/save step, not in the PDFs or in our extraction scripts.

**Fix:** Set the OCR output encoding to **UTF-8** wherever the extracted text is written to files.
