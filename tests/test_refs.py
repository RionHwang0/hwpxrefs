from zipfile import ZipFile
import pytest
from hwpxrefs import Document


def paragraph(text):
    return f"<hp:p><hp:run><hp:t>{text}</hp:t></hp:run></hp:p>"


def table(body, span=1):
    return (f'<hp:tbl><hp:tr><hp:tc><hp:subList>{body}</hp:subList>'
            f'<hp:cellAddr rowAddr="0" colAddr="0"/><hp:cellSpan rowSpan="1" colSpan="{span}"/>'
            '</hp:tc></hp:tr></hp:tbl>')


def write(path, text):
    inner = table(paragraph(text))
    outer = table(paragraph("예산<hp:lineBreak/>2025") + "<hp:p><hp:run>" + inner + "</hp:run></hp:p>", 2)
    with ZipFile(path, "w") as f:
        f.writestr("Contents/section0.xml", '<root xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">' + outer + "</root>")
    return Document.open(path)


def test_nested_and_merged(tmp_path):
    doc = write(tmp_path / "a.hwpx", "서울")
    origin = doc.cell_at(0, 1, 1, 2)
    assert origin.column == 1 and origin.column_span == 2
    assert "예산\n2025" in origin.text and "서울" not in origin.text
    hit, = doc.find("서울")
    assert doc.resolve(hit.reference) == doc.cell_at(0, 2, 1, 1)
    assert len(list(doc.cells())) == 2
    with pytest.raises(KeyError):
        doc.cell_at(0, 2, 3, 1)
    other = write(tmp_path / "b.hwpx", "부산")
    with pytest.raises(ValueError, match="fingerprint"):
        other.resolve(hit.reference)
