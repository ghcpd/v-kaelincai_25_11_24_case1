import csv
import os
import random
import string
from typing import Optional

SCHEMA = [
    "id",
    "timestamp",
    "category",
    "value",
    "meta_json"
]

CATEGORIES = ["alpha", "beta", "gamma", "delta"]

def _random_string(n=8):
    return ''.join(random.choice(string.ascii_letters) for _ in range(n))


def _random_row(row_id: int, mixed_types: bool = False):
    ts = f"2025-01-01T00:00:{row_id%60:02d}Z"
    category = random.choice(CATEGORIES)
    value = random.random() * 100
    meta = {"source": _random_string(4), "nested": {"depth": 2, "flag": row_id % 2 == 0}}
    if mixed_types:
        # Introduce type anomalies
        if row_id % 5 == 0:
            value = _random_string(5)
        if row_id % 7 == 0:
            category = row_id  # make it int
    return {
        "id": row_id,
        "timestamp": ts,
        "category": category,
        "value": value,
        "meta_json": meta,
    }


def generate_csv(path: str, rows: int, malformed: bool = False, mixed_types: bool = False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=SCHEMA)
        writer.writeheader()
        for i in range(rows):
            row = _random_row(i, mixed_types=mixed_types)
            if malformed and i % 10 == 0:
                # Write malformed line (missing columns or bad quoting)
                f.write(f"{i},BAD_LINE\n")
                continue
            # Serialize meta_json with potential nesting
            meta_json = row['meta_json']
            row = dict(row)
            row['meta_json'] = str(meta_json)
            writer.writerow(row)
    return path


def estimate_rows_for_size_mb(size_mb: float, avg_row_bytes: int = 200) -> int:
    # Rough estimate: size_mb * 1024*1024 / bytes_per_row
    return int(size_mb * 1024 * 1024 / avg_row_bytes)


def generate_for_scenario(scenario: dict, base_dir: str, filename: Optional[str] = None):
    rows = estimate_rows_for_size_mb(scenario.get('csv_size_mb', 1))
    fname = filename or f"{scenario['id']}.csv"
    path = os.path.join(base_dir, fname)
    malformed = 'malformed' in scenario.get('edge_case_flags', []) or 'schema' in scenario.get('edge_case_flags', [])
    mixed_types = 'mixed-types' in scenario.get('edge_case_flags', [])
    return generate_csv(path, rows=rows, malformed=malformed, mixed_types=mixed_types)
