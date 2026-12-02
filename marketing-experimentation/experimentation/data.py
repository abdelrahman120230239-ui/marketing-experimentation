"""Download the versioned source and validate the user-level extract."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "marketing_AB.csv"
SOURCE_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "faviovaz/marketing-ab-testing?datasetVersionNumber=1"
)
SOURCE_SHA256 = "de6ce8def1a6559e9e5ab364fce07cfe2e84f02dd407c3586eea55743c7e17f2"
ARMS = ["ad", "psa"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COLUMNS = {
    "user id": "user_id",
    "test group": "group",
    "converted": "converted",
    "total ads": "total_ads",
    "most ads day": "peak_day",
    "most ads hour": "peak_hour",
}


def checksum(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def download(destination: Path = DATA) -> Path:
    if destination.exists():
        if checksum(destination.read_bytes()) == SOURCE_SHA256:
            return destination
        raise ValueError(f"{destination} exists with a different checksum. Move it aside first.")
    with urlopen(SOURCE_URL, timeout=60) as response:
        archive_bytes = response.read()
    with ZipFile(io.BytesIO(archive_bytes)) as archive:
        payload = archive.read("marketing_AB.csv")
    if checksum(payload) != SOURCE_SHA256:
        raise ValueError("Downloaded CSV does not match the pinned Kaggle version.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    return destination


def load_data(path: Path = DATA) -> tuple[pd.DataFrame, dict]:
    payload = path.read_bytes()
    raw = pd.read_csv(io.BytesIO(payload), dtype={"user id": "string", "converted": "string"})
    missing_columns = set(COLUMNS) - set(raw)
    if missing_columns:
        raise ValueError(f"Missing required fields: {sorted(missing_columns)}")
    data = raw[list(COLUMNS)].rename(columns=COLUMNS)
    missing = {column: int(count) for column, count in raw.isna().sum().items()}
    repeated_ids = data["user_id"].duplicated(keep=False)
    conflicting_ids = data.groupby("user_id")["group"].nunique().gt(1).sum()
    diagnostics = {
        "source_sha256": checksum(payload),
        "matches_pinned_kaggle_v1": checksum(payload) == SOURCE_SHA256,
        "rows": len(data),
        "distinct_user_ids": int(data["user_id"].nunique()),
        "duplicate_record_rows_beyond_first": int(data.duplicated().sum()),
        "rows_with_repeated_user_id": int(repeated_ids.sum()),
        "user_ids_in_multiple_groups": int(conflicting_ids),
        "missing_by_source_field": missing,
        "invalid_group_rows": int((~data["group"].isin(ARMS)).sum()),
        "invalid_conversion_rows": int((~data["converted"].isin(["True", "False"])).sum()),
        "invalid_weekday_rows": int((~data["peak_day"].isin(DAYS)).sum()),
        "ignored_columns": [column for column in raw if column not in COLUMNS],
    }
    for column, lower, upper in [("total_ads", 0, np.inf), ("peak_hour", 0, 23)]:
        values = pd.to_numeric(data[column], errors="coerce")
        valid = np.isfinite(values) & values.between(lower, upper) & (values % 1 == 0)
        diagnostics[f"invalid_{column}_rows"] = int((~valid).sum())
        data[column] = values
    invalid_required = any(missing[name] for name in COLUMNS)
    invalid_fields = any(value for key, value in diagnostics.items() if key.startswith("invalid_"))
    if invalid_required or invalid_fields or repeated_ids.any() or set(data["group"]) != set(ARMS):
        raise ValueError("Data validation failed. " + json.dumps(diagnostics))
    data["converted"] = data["converted"].eq("True").astype("int8")
    diagnostics["zero_impression_rows"] = int(data["total_ads"].eq(0).sum())
    return data, diagnostics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATA)
    args = parser.parse_args()
    print(download(args.output))
