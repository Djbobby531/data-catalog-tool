# Data Asset Metadata Extraction & Cataloging Tool

A reusable Python script that loads any public or local dataset (CSV, JSON, Parquet), extracts comprehensive metadata, and generates a structured data catalog entry in **JSON**, **YAML**, and **Markdown** formats — supporting data governance and discoverability workflows.

---

## Features

| Feature | Details |
|---------|---------|
| Multi-format ingestion | CSV · JSON · Parquet (URL or local file) |
| Column profiling | dtype · null count · null % · unique count · nullability flag |
| Numeric statistics | min · max · mean · standard deviation |
| Categorical profiling | top-10 value frequencies for low-cardinality columns |
| Catalog outputs | `catalog.json` · `catalog.yaml` · `catalog.md` |
| CLI interface | `--url`, `--file`, `--name`, `--source`, `--out-dir` flags |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run with the default dataset (Titanic CSV)

```bash
python3 catalog.py
```

Outputs are written to `output/`:

```
output/
├── catalog.json
├── catalog.yaml
└── catalog.md
```

### 3. Run against any public CSV URL

```bash
python3 catalog.py \
  --url "https://data.cityofchicago.org/api/views/85ca-t3if/rows.csv?accessType=DOWNLOAD" \
  --name "Chicago Taxi Trips" \
  --source "City of Chicago Open Data Portal"
```

### 4. Run against a local file

```bash
python3 catalog.py --file my_data.parquet --name "My Dataset"
```

---

## CLI Reference

```
usage: catalog.py [-h] [--url URL | --file FILE]
                  [--name NAME] [--source SOURCE] [--out-dir OUT_DIR]

options:
  --url       URL of the remote dataset (default: Titanic CSV)
  --file      Path to a local CSV / JSON / Parquet file
  --name      Human-readable dataset name
  --source    Description of the data source
  --out-dir   Output directory for catalog files (default: output/)
```

---

## Catalog Schema

```json
{
  "catalog_entry": {
    "name": "Dataset Name",
    "source": "Source description",
    "source_url": "https://...",
    "extracted_at": "2026-06-17T00:00:00+00:00",
    "row_count": 891,
    "column_count": 12,
    "columns": [
      {
        "name": "Age",
        "dtype": "float64",
        "null_count": 177,
        "null_pct": 19.87,
        "unique_count": 88,
        "is_nullable": true,
        "min": 0.42,
        "max": 80.0,
        "mean": 29.6991,
        "std": 14.5265
      }
    ]
  }
}
```

---

## Default Dataset

The default dataset is the **Titanic Passenger Dataset** sourced from [datasciencedojo/datasets](https://github.com/datasciencedojo/datasets) — a well-known public CSV with diverse data types (numeric, categorical, boolean-like) ideal for demonstrating metadata extraction.

---

## Project Structure

```
data-catalog-tool/
├── catalog.py          # Main extraction & cataloging script
├── requirements.txt    # Python dependencies
├── output/
│   ├── catalog.json    # Machine-readable catalog entry
│   ├── catalog.yaml    # Human-readable catalog entry
│   └── catalog.md      # Markdown report
└── README.md
```

---

## Extending the Tool

- **Add a new format**: implement `write_<format>(catalog, path)` and call it in `main()`.
- **Add a new data source**: implement a `load_from_<source>()` function returning a `pd.DataFrame`.
- **Adjust cardinality threshold**: change `CATEGORICAL_UNIQUE_THRESHOLD` in `catalog.py`.
