"""Read versioned cell references from local Hancom HWPX documents."""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from zipfile import ZipFile

from defusedxml import ElementTree as ET

PARA = "{http://www.hancom.co.kr/hwpml/2011/paragraph}"
SECTION = re.compile(r"Contents/section(\d+)\.xml")


@dataclass(frozen=True)
class Cell:
    sha256: str
    section: int
    table: int
    row: int
    column: int
    row_span: int
    column_span: int
    text: str

    @property
    def reference(self):
        return f"hwpx:{self.sha256}/{self.section}/{self.table}/{self.row}/{self.column}"

    def as_dict(self):
        return {**asdict(self), "reference": self.reference}


def _paragraphs(node):
    """Yield each paragraph owned by this cell, skipping nested tables."""
    for child in node:
        if child.tag == PARA + "tbl":
            continue
        if child.tag == PARA + "p":
            yield child
        else:
            yield from _paragraphs(child)


def _text(node):
    for child in node:
        if child.tag == PARA + "tbl":
            continue
        if child.tag == PARA + "t":
            if child.text:
                yield child.text
            for item in child:
                if item.tag == PARA + "lineBreak":
                    yield "\n"
                elif item.tag == PARA + "tab":
                    yield "\t"
                if item.tail:
                    yield item.tail
        else:
            yield from _text(child)


def _parse(section, number, table, digest):
    for tr in table.findall(PARA + "tr"):
        for tc in tr.findall(PARA + "tc"):
            addr, span = tc.find(PARA + "cellAddr"), tc.find(PARA + "cellSpan")
            if addr is None:
                raise ValueError("HWPX cell is missing its cellAddr element")
            row, col = int(addr.attrib["rowAddr"]), int(addr.attrib["colAddr"])
            height = int(span.get("rowSpan", "1")) if span is not None else 1
            width = int(span.get("colSpan", "1")) if span is not None else 1
            if min(row, col) < 0 or min(width, height) < 1:
                raise ValueError("Invalid HWPX cell address or span")
            text = "\n".join("".join(_text(p)) for p in _paragraphs(tc))
            yield Cell(digest, section, number, row + 1, col + 1, height, width, text)


class Document:
    def __init__(self, sha256, tables):
        self.sha256 = sha256
        self._tables = tables

    @classmethod
    def open(cls, path: str | Path):
        """Read sections without extracting files. Tables are numbered in XML order."""
        with open(path, "rb") as stream:
            h = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(block)
            digest = h.hexdigest()
            stream.seek(0)
            with ZipFile(stream) as archive:
                parts = []
                for entry in archive.infolist():
                    match = SECTION.fullmatch(entry.filename)
                    if match:
                        parts.append((int(match[1]), entry))
                if not parts:
                    raise ValueError("No HWPX section part was found")
                if len({index for index, _ in parts}) != len(parts):
                    raise ValueError("Duplicate section number")
                if sum(entry.file_size for _, entry in parts) > 64 * 1024 * 1024:
                    raise ValueError("HWPX section XML exceeds 64 MiB")
                tables = {}
                for section, entry in sorted(parts, key=lambda pair: pair[0]):
                    root = ET.fromstring(archive.read(entry))
                    for table, node in enumerate(root.iter(PARA + "tbl"), 1):
                        tables[section, table] = tuple(_parse(section, table, node, digest))
        return cls(digest, tables)

    def cells(self):
        """Iterate original cells exactly once, including cells in nested tables."""
        for table in self._tables.values():
            yield from table

    def find(self, text: str):
        """Case-insensitive literal substring search returning every matching origin."""
        if not text:
            raise ValueError("Search text must be nonempty")
        term = text.casefold()
        return (cell for cell in self.cells() if term in cell.text.casefold())

    def cell_at(self, section: int, table: int, row: int, column: int) -> Cell:
        """Resolve a visual grid position to its original (possibly merged) cell."""
        matches = [c for c in self._tables.get((section, table), ())
                   if c.row <= row < c.row + c.row_span and c.column <= column < c.column + c.column_span]
        if not matches:
            raise KeyError((section, table, row, column))
        if len(matches) > 1:
            raise ValueError("Overlapping cell spans at the requested position")
        return matches[0]

    def resolve(self, reference: str) -> Cell:
        """Resolve a reference only against the exact bytes that produced it."""
        match = re.fullmatch(r"hwpx:([a-f0-9]{64})/(\d+)/(\d+)/(\d+)/(\d+)", reference)
        if not match or match[1] != self.sha256:
            raise ValueError("Invalid reference or document fingerprint mismatch")
        return self.cell_at(*(int(part) for part in match.groups()[1:]))
