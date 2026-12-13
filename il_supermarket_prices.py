"""Parser for Israeli supermarket price-transparency files.

By law, Israeli supermarket chains publish daily price files in a standard
XML format (``PriceFull`` / ``Price``), usually gzipped. The schema is the
same across chains (Shufersal, Rami Levy, Victory, Yochananof, Osher Ad,
etc.) but the files are awkward to work with directly: Hebrew text, prices
as strings, unit-of-measure codes, and one file per store per day.

This module turns a price file into plain Python dicts, and the bundled CLI
converts files to CSV or JSON:

    python -m il_supermarket_prices PriceFull7290058140886-001-20260101.gz -o prices.csv
    python -m il_supermarket_prices prices.xml --format json -o prices.json

No third-party dependencies; Python 3.9+.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import IO, Iterable, Optional, Union

__version__ = "0.1.0"

# Unit-of-measure codes used in the transparency files (UnitOfMeasure tag).
UNITS = {
    "1": "unit",
    "2": "kg",
    "3": "liter",
    "4": "meter",
    "5": "sqm",
    "6": "100g",
    "7": "100ml",
}


@dataclass
class PriceItem:
    barcode: str
    name: str
    price: float
    unit: str
    quantity: float
    unit_price: Optional[float]
    manufacturer: str
    country: str
    is_weighted: bool
    updated_at: str


@dataclass
class PriceFile:
    chain_id: str
    store_id: str
    sub_chain_id: str
    items: list


def _text(el: ET.Element, tag: str) -> str:
    child = el.find(tag)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _float(value: str) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_item(el: ET.Element) -> PriceItem:
    unit_code = _text(el, "UnitOfMeasure")
    return PriceItem(
        barcode=_text(el, "ItemCode"),
        name=_text(el, "ItemName"),
        price=_float(_text(el, "ItemPrice")) or 0.0,
        unit=UNITS.get(unit_code, unit_code),
        quantity=_float(_text(el, "Quantity")) or 0.0,
        unit_price=_float(_text(el, "UnitOfMeasurePrice")),
        manufacturer=_text(el, "ManufacturerName"),
        country=_text(el, "ManufactureCountry"),
        is_weighted=_text(el, "bIsWeighted") == "1",
        updated_at=_text(el, "PriceUpdateDate"),
    )


def parse(stream: Union[IO[bytes], bytes, str, Path]) -> PriceFile:
    """Parse a PriceFull/Price XML document from a path, bytes or stream.

    Gzipped input is detected by magic bytes, so ``.gz`` files work as-is.
    """
    if isinstance(stream, (str, Path)):
        data = Path(stream).read_bytes()
    elif isinstance(stream, (bytes, bytearray)):
        data = bytes(stream)
    else:
        data = stream.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)

    root = ET.fromstring(data)
    items_el = root.find("Items")
    items = [parse_item(el) for el in items_el.findall("Item")] if items_el is not None else []
    return PriceFile(
        chain_id=_text(root, "ChainId"),
        store_id=_text(root, "StoreId"),
        sub_chain_id=_text(root, "SubChainId"),
        items=items,
    )


def to_rows(price_file: PriceFile) -> Iterable[dict]:
    for item in price_file.items:
        row = asdict(item)
        row["chain_id"] = price_file.chain_id
        row["store_id"] = price_file.store_id
        yield row


def write_csv(rows: Iterable[dict], out: IO[str]) -> None:
    rows = list(rows)
    if not rows:
        return
    writer = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="il-supermarket-prices",
        description="Convert Israeli supermarket price-transparency XML files to CSV or JSON.",
    )
    ap.add_argument("input", help="PriceFull/Price XML file, optionally gzipped")
    ap.add_argument("-o", "--output", help="Output file (default: stdout)")
    ap.add_argument("--format", choices=["csv", "json"], default="csv")
    args = ap.parse_args(argv)

    price_file = parse(args.input)
    rows = list(to_rows(price_file))

    if args.format == "json":
        text = json.dumps(rows, ensure_ascii=False, indent=2)
    else:
        buf = io.StringIO()
        write_csv(rows, buf)
        text = buf.getvalue()

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    print(
        f"chain={price_file.chain_id} store={price_file.store_id} items={len(rows)}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
