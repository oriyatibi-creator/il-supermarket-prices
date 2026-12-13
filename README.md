# il-supermarket-prices

Parser and CLI for Israeli supermarket price-transparency files.

By law, Israeli supermarket chains publish daily price files in a standard
XML format (`PriceFull` / `Price`), usually gzipped — one file per store
per day. The schema is shared across chains (Shufersal, Rami Levy, Victory,
Yochananof, Osher Ad, and others), but the raw files are awkward: Hebrew
text, prices as strings, numeric unit-of-measure codes.

This project turns those files into clean CSV or JSON, with no third-party
dependencies (Python 3.9+ standard library only).

## Usage

```bash
# Convert a gzipped PriceFull file to CSV
python -m il_supermarket_prices PriceFull7290058140886-001-20260101.gz -o prices.csv

# Or to JSON
python -m il_supermarket_prices prices.xml --format json -o prices.json
```

As a library:

```python
from il_supermarket_prices import parse

price_file = parse("PriceFull7290058140886-001-20260101.gz")
print(price_file.chain_id, price_file.store_id, len(price_file.items))
for item in price_file.items[:5]:
    print(item.barcode, item.name, item.price, item.unit)
```

## Output fields

| Field | Meaning |
|---|---|
| `barcode` | Item barcode (`ItemCode`) |
| `name` | Product name in Hebrew (`ItemName`) |
| `price` | Shelf price in ILS (`ItemPrice`) |
| `unit` | Unit of measure, decoded (`kg`, `liter`, `100g`, ...) |
| `quantity` | Package quantity in that unit |
| `unit_price` | Price per unit of measure, when published |
| `manufacturer` | Manufacturer name |
| `country` | Country of manufacture |
| `is_weighted` | Sold by weight |
| `updated_at` | Price update timestamp |
| `chain_id`, `store_id` | Chain and store the file belongs to |

## Tests

```bash
python -m pytest
# or without pytest:
python test_parser.py
```

## License

MIT
