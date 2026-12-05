"""Check HWPX source references against hwp-parser-bench synthetic JSON."""
import argparse
import json
from pathlib import Path

from hwpxrefs import Document


def compare(folder):
    totals = dict(files=0, tables=0, origins=0, positions=0)
    for path in sorted(folder.glob("*.hwpx")):
        doc = Document.open(path)
        manifest = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        tables = [block for block in manifest["blocks"] if block["type"] == "table"]
        origins = 0
        for n, table in enumerate(tables, 1):
            for gold in table["cells"]:
                row, col = gold["row"] + 1, gold["col"] + 1
                cell = doc.cell_at(0, n, row, col)
                expected = (row, col, gold["rowspan"], gold["colspan"], gold["text"].split())
                observed = (cell.row, cell.column, cell.row_span, cell.column_span, cell.text.split())
                if observed != expected or doc.resolve(cell.reference) != cell:
                    raise ValueError(f"{path.name}: incorrect origin at table {n}, row {row}, column {col}")
                for r in range(row, row + cell.row_span):
                    for c in range(col, col + cell.column_span):
                        if doc.cell_at(0, n, r, c) != cell:
                            raise ValueError(f"{path.name}: incorrect merged position at {n}/{r}/{c}")
                        totals["positions"] += 1
                origins += 1
        if len(list(doc.cells())) != origins:
            raise ValueError(f"{path.name}: unexpected number of source cells")
        totals["files"] += 1
        totals["tables"] += len(tables)
        totals["origins"] += origins
    if not totals["files"]:
        raise ValueError("No .hwpx fixtures found")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="hwp-parser-bench/corpus/synthetic")
    print(json.dumps(compare(parser.parse_args().folder)))
