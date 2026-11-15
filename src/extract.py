"""
extract.py - Reproducible extraction of MC311 service requests (Montgomery County, MD).

Pulls ONLY the approved, non-identifying fields for requests OPENED in calendar
years 2023-2024, using server-side filtering, a fixed sort order, and pagination.
Writes:
  data/raw/mc311_2023_2024.parquet   raw snapshot (git-ignored)
  data/extraction_manifest.json      query, counts, hash, versions (commit this)

Usage (from the project root, with the mc311 env active):
  python src/extract.py --test     # pull 1 small page only, to check it works
  python src/extract.py            # full pull (~1.07M rows, a few minutes)
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------- configuration
DATASET_ID = "xtyh-brr2"
ENDPOINT = f"https://data.montgomerycountymd.gov/resource/{DATASET_ID}.json"

# Approved fields only. Excluded on purpose (see docs/data_source.md):
# x_zipcode, x_city, x_state, x_electiondist, x_mdstatedist, x_congdist,
# x_cong_memb, x_councilmbr, sla_yes, sla_no, last_upd, faq_ques_text (pending check)
FIELDS = [
    "sr_num",               # request ID - internal use only (duplicate checks)
    "created",              # opened date - defines the period
    "closed",
    "sr_stat_id",           # status
    "department",
    "sr_area",              # main category field
    "sr_sub_area",
    "sr_type",
    "sr_subtype_cd",        # source / intake channel
    "x_councildist",        # broad geography
    "number_of_days_open",
    "within_sla_window",
    "x_sla",
]

PERIOD_START = "2023-01-01T00:00:00"   # inclusive
PERIOD_END = "2025-01-01T00:00:00"     # exclusive
WHERE = f"created >= '{PERIOD_START}' AND created < '{PERIOD_END}'"
ORDER = ":id"                          # Socrata's stable row ID -> consistent paging
PAGE_SIZE = 50_000
PAUSE_SEC = 0.5                        # be polite to the API between pages
MAX_RETRIES = 5

ROOT = Path(__file__).resolve().parents[1]
OUT_FILE = ROOT / "data" / "raw" / "mc311_2023_2024.parquet"
MANIFEST = ROOT / "data" / "extraction_manifest.json"


# ---------------------------------------------------------------- helpers
def get_json(params, headers):
    """GET with retries and exponential backoff."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            r = requests.get(ENDPOINT, params=params, headers=headers, timeout=120)
            if r.status_code == 200:
                return r.json()
            print(f"  HTTP {r.status_code}: {r.text[:200]}")
        except requests.RequestException as e:
            print(f"  request error: {e}")
        wait = 2 ** attempt
        print(f"  retry {attempt}/{MAX_RETRIES} in {wait}s ...")
        time.sleep(wait)
    sys.exit("Giving up after repeated failures. Nothing was saved.")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return None


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="pull one 1,000-row page only")
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    token = os.getenv("SOCRATA_APP_TOKEN")
    headers = {"X-App-Token": token} if token else {}
    print(f"App token: {'loaded' if token else 'NOT found (continuing without)'}")

    # 1) Expected row count, computed server-side with the SAME filter
    expected = int(get_json({"$select": "count(*) as n", "$where": WHERE}, headers)[0]["n"])
    print(f"Expected rows for {PERIOD_START[:10]} to {PERIOD_END[:10]} (exclusive): {expected:,}")

    page_size = 1_000 if args.test else PAGE_SIZE
    base = {"$select": ",".join(FIELDS), "$where": WHERE, "$order": ORDER, "$limit": page_size}

    # 2) Paginate
    rows, offset = [], 0
    while True:
        page = get_json({**base, "$offset": offset}, headers)
        rows.extend(page)
        print(f"  offset {offset:>9,}  got {len(page):>6,}  total {len(rows):>9,}")
        if args.test or len(page) < page_size:
            break
        offset += page_size
        time.sleep(PAUSE_SEC)

    # 3) Build DataFrame. Keep every value as text in the raw snapshot;
    #    type conversion happens in the cleaning step, not here.
    df = pd.DataFrame(rows).reindex(columns=FIELDS).astype("string")

    if args.test:
        print("\nTEST MODE - nothing saved. First rows:")
        print(df.head().to_string())
        print("\nMissing values per column (test page):")
        print(df.isna().sum().to_string())
        return

    # 4) Completeness check
    if len(df) != expected:
        print(f"\nWARNING: downloaded {len(df):,} rows but expected {expected:,}. "
              "The data may have changed mid-pull; consider re-running.")

    # 5) Save snapshot + manifest
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_FILE, index=False)

    manifest = {
        "dataset_id": DATASET_ID,
        "endpoint": ENDPOINT,
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "query": {
            "$select": base["$select"],
            "$where": WHERE,
            "$order": ORDER,
            "page_size": PAGE_SIZE,
        },
        "period": {"start_inclusive": PERIOD_START, "end_exclusive": PERIOD_END},
        "expected_rows_server": expected,
        "rows_downloaded": len(df),
        "duplicate_sr_num": int(df["sr_num"].duplicated().sum()),
        "fields_retained": FIELDS,
        "output_file": str(OUT_FILE.relative_to(ROOT)),
        "output_sha256": sha256(OUT_FILE),
        "app_token_used": bool(token),
        "code_git_commit": git_commit(),
        "versions": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "requests": requests.__version__,
        },
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2))

    print(f"\nSaved {len(df):,} rows -> {OUT_FILE.relative_to(ROOT)}")
    print(f"Manifest -> {MANIFEST.relative_to(ROOT)}")
    print(f"Duplicate sr_num: {manifest['duplicate_sr_num']:,}")


if __name__ == "__main__":
    main()