# src/stream_to_bronze.py
from __future__ import annotations

import time
from pathlib import Path
from typing import Set

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw_events"
BRONZE_DIR = BASE_DIR / "data" / "bronze"

BRONZE_DIR.mkdir(parents=True, exist_ok=True)


def process_file(path: Path) -> None:
    """Les én JSON-fil med events og skriv tilsvarende Parquet-fil til bronze."""
    print(f"Processing {path.name} ...")

    # hver linje i json-fila er ett event
    df = pd.read_json(path, lines=True)

    # enkelt renhold: sørg for kolonner og typer
    expected_cols = ["event_time", "customer_id", "product", "event_type", "amount", "channel"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = None

    # skriv én parquet-fil pr batch, samme navn som json-filen, men .parquet
    out_path = BRONZE_DIR / f"{path.stem}.parquet"
    df.to_parquet(out_path, index=False)
    print(f"  -> wrote {out_path.name} ({len(df)} rows)")


def main(poll_interval: float = 2.0) -> None:
    print(f"Watching folder: {RAW_DIR}")
    print(f"Writing bronze files to: {BRONZE_DIR}")
    print("Press Ctrl+C to stop.\n")

    processed: Set[str] = set()

    try:
        while True:
            # finn alle json-filer
            files = sorted(RAW_DIR.glob("events_*.json"))

            # prosesser de som ikke er tatt før
            new_files = [f for f in files if f.name not in processed]

            if new_files:
                print(f"Found {len(new_files)} new file(s).")
            for f in new_files:
                process_file(f)
                processed.add(f.name)

            time.sleep(poll_interval)
    except KeyboardInterrupt:
        print("\nStopped stream_to_bronze.")


if __name__ == "__main__":
    main()
