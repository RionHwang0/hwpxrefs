"""Check separately transcribed coordinates in five fingerprinted government HWPX files."""
import argparse
import hashlib
import json
from pathlib import Path

from hwpxrefs import Document


def compare(folder):
    gold = json.loads(Path(__file__).with_name("public_cells.json").read_text(encoding="utf8"))
    origins = positions = 0
    for record in gold:
        path = folder / record["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Source differs: {path.name}")
        doc = Document.open(path)
        for table, row, col, height, width, text in record["cells"]:
            cell = doc.cell_at(0, table, row, col)
            actual = (cell.row, cell.column, cell.row_span, cell.column_span, "".join(cell.text.split()))
            if actual != (row, col, height, width, "".join(text.split())) or doc.resolve(cell.reference) != cell:
                raise ValueError(f"Incorrect origin: {path.name} {table}/{row}/{col}")
            origins += 1
            for r in range(row, row + height):
                for c in range(col, col + width):
                    if doc.cell_at(0, table, r, c) != cell:
                        raise ValueError(f"Incorrect covered coordinate: {path.name} {table}/{r}/{c}")
                    positions += 1
    return {"documents": len(gold), "origins": origins, "positions": positions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(compare(parser.parse_args().folder)))
