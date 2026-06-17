#!/usr/bin/env python3
"""
Automated Data Asset Metadata Extraction and Cataloging Tool

Loads a public dataset, extracts key metadata attributes, and generates
a structured catalog entry in JSON, YAML, and Markdown formats.

Usage:
    python3 catalog.py
    python3 catalog.py --url <csv_url> --name <dataset_name>
    python3 catalog.py --file <local_path> --name <dataset_name>
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests
import yaml


# ── Default public dataset ──────────────────────────────────────────────────
DEFAULT_URL = (
    "https://raw.githubusercontent.com/datasciencedojo/datasets/master/titanic.csv"
)
DEFAULT_NAME = "Titanic Passenger Dataset"
DEFAULT_SOURCE = "datasciencedojo/datasets (GitHub)"

# Threshold: columns with ≤ this many unique values are treated as categorical
CATEGORICAL_UNIQUE_THRESHOLD = 50


# ── Loaders ─────────────────────────────────────────────────────────────────

def load_from_url(url: str) -> pd.DataFrame:
    """Download a CSV/JSON/Parquet file from a URL and return a DataFrame."""
    print(f"[INFO] Downloading dataset from:\n       {url}")
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()

    lower = url.split("?")[0].lower()
    if lower.endswith(".parquet"):
        import io
        return pd.read_parquet(io.BytesIO(resp.content))
    elif lower.endswith(".json") or lower.endswith(".geojson"):
        return pd.read_json(io.StringIO(resp.text))
    else:
        import io
        return pd.read_csv(io.StringIO(resp.text))


def load_from_file(path: str) -> pd.DataFrame:
    """Load a local CSV/JSON/Parquet file and return a DataFrame."""
    print(f"[INFO] Loading local file: {path}")
    lower = path.lower()
    if lower.endswith(".parquet"):
        return pd.read_parquet(path)
    elif lower.endswith(".json"):
        return pd.read_json(path)
    else:
        return pd.read_csv(path)


# ── Metadata extraction ─────────────────────────────────────────────────────

def extract_column_metadata(df: pd.DataFrame) -> list[dict[str, Any]]:
    """
    For every column, compute:
    - name, dtype, null_count, null_pct
    - min/max for numeric columns
    - unique_count + top_values for low-cardinality (categorical) columns
    """
    columns = []
    row_count = len(df)

    for col in df.columns:
        series = df[col]
        null_count = int(series.isna().sum())
        null_pct = round(null_count / row_count * 100, 2) if row_count else 0.0
        unique_count = int(series.nunique(dropna=True))

        entry: dict[str, Any] = {
            "name": col,
            "dtype": str(series.dtype),
            "null_count": null_count,
            "null_pct": null_pct,
            "unique_count": unique_count,
            "is_nullable": null_count > 0,
        }

        # Numeric stats
        if pd.api.types.is_numeric_dtype(series):
            entry["min"] = _safe_scalar(series.min())
            entry["max"] = _safe_scalar(series.max())
            entry["mean"] = _safe_scalar(round(series.mean(), 4))
            entry["std"] = _safe_scalar(round(series.std(), 4))

        # Categorical / low-cardinality stats
        if unique_count <= CATEGORICAL_UNIQUE_THRESHOLD:
            top = (
                series.value_counts(dropna=True)
                .head(10)
                .rename_axis("value")
                .reset_index(name="count")
            )
            entry["top_values"] = [
                {"value": str(r["value"]), "count": int(r["count"])}
                for _, r in top.iterrows()
            ]

        columns.append(entry)

    return columns


def _safe_scalar(val: Any) -> Any:
    """Convert numpy scalars to plain Python types for JSON serialisation."""
    if pd.isna(val):
        return None
    if hasattr(val, "item"):
        return val.item()
    return val


def build_catalog_entry(
    df: pd.DataFrame,
    dataset_name: str,
    source: str,
    source_url: str,
) -> dict[str, Any]:
    """Assemble the full catalog schema dict."""
    return {
        "catalog_entry": {
            "name": dataset_name,
            "source": source,
            "source_url": source_url,
            "extracted_at": datetime.now(timezone.utc).isoformat(),
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": extract_column_metadata(df),
        }
    }


# ── Serialisers ─────────────────────────────────────────────────────────────

def write_json(catalog: dict, path: str) -> None:
    with open(path, "w") as f:
        json.dump(catalog, f, indent=2)
    print(f"[OUT]  JSON  → {path}")


def write_yaml(catalog: dict, path: str) -> None:
    with open(path, "w") as f:
        yaml.dump(catalog, f, default_flow_style=False, allow_unicode=True)
    print(f"[OUT]  YAML  → {path}")


def write_markdown(catalog: dict, path: str) -> None:
    entry = catalog["catalog_entry"]

    lines = [
        f"# Data Catalog Entry: {entry['name']}",
        "",
        f"| Field | Value |",
        f"|-------|-------|",
        f"| **Source** | {entry['source']} |",
        f"| **Source URL** | {entry['source_url']} |",
        f"| **Extracted At** | {entry['extracted_at']} |",
        f"| **Row Count** | {entry['row_count']:,} |",
        f"| **Column Count** | {entry['column_count']} |",
        "",
        "## Column Profiles",
        "",
    ]

    for col in entry["columns"]:
        lines.append(f"### `{col['name']}`")
        lines.append("")
        lines.append("| Attribute | Value |")
        lines.append("|-----------|-------|")
        lines.append(f"| Data Type | `{col['dtype']}` |")
        lines.append(f"| Null Count | {col['null_count']} ({col['null_pct']}%) |")
        lines.append(f"| Is Nullable | {col['is_nullable']} |")
        lines.append(f"| Unique Values | {col['unique_count']} |")
        if "min" in col:
            lines.append(f"| Min | {col['min']} |")
            lines.append(f"| Max | {col['max']} |")
            lines.append(f"| Mean | {col['mean']} |")
            lines.append(f"| Std Dev | {col['std']} |")
        if "top_values" in col:
            top_str = ", ".join(
                f"{t['value']} ({t['count']})" for t in col["top_values"][:5]
            )
            lines.append(f"| Top Values | {top_str} |")
        lines.append("")

    with open(path, "w") as f:
        f.write("\n".join(lines))
    print(f"[OUT]  MD    → {path}")


# ── CLI ──────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract metadata from a dataset and generate catalog files."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--url", default=DEFAULT_URL, help="URL of the dataset")
    group.add_argument("--file", help="Path to a local dataset file")
    parser.add_argument("--name", default=DEFAULT_NAME, help="Human-readable dataset name")
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="Source description")
    parser.add_argument(
        "--out-dir", default="output", help="Directory for generated catalog files"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    # Load
    if args.file:
        df = load_from_file(args.file)
        source_url = os.path.abspath(args.file)
    else:
        df = load_from_url(args.url)
        source_url = args.url

    print(f"[INFO] Loaded {len(df):,} rows × {len(df.columns)} columns")

    # Extract
    catalog = build_catalog_entry(df, args.name, args.source, source_url)

    # Write outputs
    base = os.path.join(args.out_dir, "catalog")
    write_json(catalog, f"{base}.json")
    write_yaml(catalog, f"{base}.yaml")
    write_markdown(catalog, f"{base}.md")

    print("\n[DONE] Catalog generation complete.")


if __name__ == "__main__":
    main()
