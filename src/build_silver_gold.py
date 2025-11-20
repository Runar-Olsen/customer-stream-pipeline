# src/build_silver_gold.py
from __future__ import annotations

from pathlib import Path
from typing import List

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
BRONZE_DIR = BASE_DIR / "data" / "bronze"
SILVER_DIR = BASE_DIR / "data" / "silver"
GOLD_DIR = BASE_DIR / "data" / "gold"


def read_bronze_events() -> pd.DataFrame:
    """Les alle parquet-filer fra bronze-laget og slå dem sammen til én DataFrame."""
    if not BRONZE_DIR.exists():
        raise FileNotFoundError(f"Bronze directory not found: {BRONZE_DIR}")

    files: List[Path] = sorted(BRONZE_DIR.glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No parquet files found in {BRONZE_DIR}. Run stream_to_bronze first.")

    dfs = []
    for f in files:
        print(f"Reading {f.name}")
        dfs.append(pd.read_parquet(f))

    df = pd.concat(dfs, ignore_index=True)
    return df


def build_silver(df: pd.DataFrame) -> pd.DataFrame:
    """Renset event-tabell (Silver)."""
    # sørg for at alle kolonner finnes
    expected_cols = ["event_time", "customer_id", "product", "event_type", "amount", "channel"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = None

    # parse event_time til datetime
    df["event_time"] = pd.to_datetime(df["event_time"], errors="coerce", utc=True)
    df = df.dropna(subset=["event_time"])

    # legg til event_date som ren dato (str) for enklere grupperinger
    df["event_date"] = df["event_time"].dt.date.astype(str)

    # rydd typer der det er naturlig
    df["customer_id"] = df["customer_id"].astype("Int64")
    df["product"] = df["product"].astype("string")
    df["event_type"] = df["event_type"].astype("string")
    df["channel"] = df["channel"].astype("string")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)

    # sorter litt for lesbarhet
    df = df.sort_values(["event_time", "customer_id"]).reset_index(drop=True)

    return df


def save_silver(df_silver: pd.DataFrame) -> None:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_parquet = SILVER_DIR / "events_silver.parquet"
    out_csv = SILVER_DIR / "events_silver.csv"

    df_silver.to_parquet(out_parquet, index=False)
    df_silver.to_csv(out_csv, index=False)
    print(f"Saved silver events to:\n  {out_parquet}\n  {out_csv}")


def build_gold(df_silver: pd.DataFrame) -> None:
    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Antall events per dag og event_type
    daily_events = (
        df_silver.groupby(["event_date", "event_type"])
        .size()
        .reset_index(name="event_count")
        .sort_values(["event_date", "event_type"])
    )

    daily_events.to_csv(GOLD_DIR / "daily_events_by_type.csv", index=False)
    print(f"Saved gold table: daily_events_by_type.csv")

    # 2) Omsetning per produkt per dag (bare purchase-events)
    purchases = df_silver[df_silver["event_type"] == "purchase"].copy()
    revenue_by_product = (
        purchases.groupby(["event_date", "product"])["amount"]
        .sum()
        .reset_index(name="total_revenue")
        .sort_values(["event_date", "product"])
    )

    revenue_by_product.to_csv(GOLD_DIR / "daily_revenue_by_product.csv", index=False)
    print(f"Saved gold table: daily_revenue_by_product.csv")

    # 3) Kundeadferd: event counts per customer
    customer_activity = (
        df_silver.groupby(["customer_id", "event_type"])
        .size()
        .unstack(fill_value=0)
        .reset_index()
    )

    customer_activity.to_csv(GOLD_DIR / "customer_activity_pivot.csv", index=False)
    print(f"Saved gold table: customer_activity_pivot.csv")


def main():
    print(f"Reading bronze from: {BRONZE_DIR}")
    df_bronze = read_bronze_events()

    print(f"Loaded {len(df_bronze)} rows from bronze.")

    print("Building silver layer...")
    df_silver = build_silver(df_bronze)
    print(f"Silver rows: {len(df_silver)}")

    save_silver(df_silver)

    print("Building gold layer...")
    build_gold(df_silver)

    print("Done building silver & gold.")


if __name__ == "__main__":
    main()
