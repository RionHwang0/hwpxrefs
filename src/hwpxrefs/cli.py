"""Look up versioned HWPX source cells as JSON."""
import argparse
import json
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError

from . import Document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--find", metavar="TEXT")
    group.add_argument("--cell", type=int, nargs=4, metavar=("SECTION", "TABLE", "ROW", "COL"))
    group.add_argument("--resolve", metavar="REFERENCE")
    args = parser.parse_args()
    try:
        doc = Document.open(args.file)
        if args.cell is not None:
            cells = [doc.cell_at(*args.cell)]
        elif args.resolve is not None:
            cells = [doc.resolve(args.resolve)]
        else:
            cells = doc.find(args.find)
        for cell in cells:
            print(json.dumps(cell.as_dict(), ensure_ascii=False))
    except (OSError, KeyError, ValueError, BadZipFile, ParseError) as exc:
        parser.exit(2, f"{exc}\n")
