"""Tests for the price-file parser. Run with pytest or directly."""

import gzip
from pathlib import Path

from il_supermarket_prices import parse, to_rows

SAMPLE = Path(__file__).with_name("sample_pricefull.xml")


def test_parse_sample():
    pf = parse(SAMPLE)
    assert pf.chain_id == "7290058140886"
    assert pf.store_id == "001"
    assert len(pf.items) == 2

    milk, tomatoes = pf.items
    assert milk.barcode == "7290000000001"
    assert milk.price == 7.90
    assert milk.unit == "liter"
    assert milk.is_weighted is False
    assert tomatoes.unit == "kg"
    assert tomatoes.is_weighted is True


def test_parse_gzipped():
    data = gzip.compress(SAMPLE.read_bytes())
    pf = parse(data)
    assert len(pf.items) == 2


def test_rows_carry_chain_and_store():
    rows = list(to_rows(parse(SAMPLE)))
    assert rows[0]["chain_id"] == "7290058140886"
    assert rows[0]["store_id"] == "001"


if __name__ == "__main__":
    test_parse_sample()
    test_parse_gzipped()
    test_rows_carry_chain_and_store()
    print("all tests passed")
