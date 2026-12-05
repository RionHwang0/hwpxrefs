# hwpxrefs

Give a Korean document agent a citation that resolves back to the exact HWPX table cell. Coordinates inside a merged cell resolve to its original top-left cell. The SHA-256 fingerprint ties each citation to the exact document bytes.

```sh
pip install hwpxrefs
hwpxrefs report.hwpx --find '예산'
hwpxrefs report.hwpx --cell 0 1 2 3
```

```python
from hwpxrefs import Document

doc = Document.open("report.hwpx")
for hit in doc.find("예산"):
    print(hit.text, hit.reference)
    assert doc.resolve(hit.reference) == hit
```

The section number comes from the HWPX part name (usually section 0). Tables are numbered from 1 in XML preorder within each section. Rows and columns also start at 1. Each hit includes its row span, column span and original text. Nested tables have their own number and their text is kept out of parent cells. Paragraphs and explicit line breaks are preserved. The CLI writes one JSON object per hit. A lookup against a changed document fails fingerprint verification.

This reads XML-based HWPX archives locally and requires no office suite or model. Binary HWP and rendered page coordinates are outside its scope.

## Reproduce the cell reference check

Version 0.1.0 resolved all 422 tested grid positions to the expected 404 original cells across 32 tables in 12 [synthetic HWPX fixtures](https://github.com/RionHwang0/hwp-parser-bench/tree/9ca96c43300b2eb05b421ee18e2fc2ce0bcfc552/corpus/synthetic). For each origin the check compares the coordinates, both spans and text, then reopens its fingerprinted reference. It normalizes whitespace in the text comparison because the reference JSON joins paragraphs with spaces.

```sh
git clone https://github.com/RionHwang0/hwp-parser-bench
git -C hwp-parser-bench checkout 9ca96c43300b2eb05b421ee18e2fc2ce0bcfc552
python benchmarks/check_cells.py hwp-parser-bench/corpus/synthetic
```

## Coordinates in government documents

Five public Korean government HWPX documents contain 14 sampled source cells covering 30 grid positions, including merged headers, vertically split text, and two separately numbered nested tables. The check passed at every sampled position with version 0.1.0. Labels were transcribed from the source HWPX XML separately from the parser. Text comparison removes whitespace introduced by line breaks. The [fixture manifest](benchmarks/public_cells.json) includes the source URL, SHA-256 and expected coordinates for each file. To repeat, save the five downloads with the manifest filenames in one directory and run:

```sh
python benchmarks/check_public.py path/to/files
```
