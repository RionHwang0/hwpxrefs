# hwpxrefs

Give a Korean document agent a citation that resolves back to the exact HWPX table cell. Coordinates inside a merged cell resolve to its original top-left cell. The SHA-256 fingerprint ties each citation to the exact document bytes.

```sh
pip install https://github.com/RionHwang0/hwpxrefs/releases/download/v0.1.0/hwpxrefs-0.1.0-py3-none-any.whl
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
