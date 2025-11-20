from __future__ import annotations

import json
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Literal

import numpy as np

# Konfig
EVENT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw_events"
EVENT_DIR.mkdir(parents=True, exist_ok=True)

CUSTOMER_IDS = list(range(1001, 1051))  # 50 customers
PRODUCTS = ["Mobile", "Broadband", "TV", "CloudStorage"]
EVENT_TYPES: list[Literal["login", "purchase", "cancel", "support"]] = [
    "login",
    "purchase",
    "cancel",
    "support",
]


def generate_event() -> dict:
    customer_id = random.choice(CUSTOMER_IDS)
    product = random.choice(PRODUCTS)
    event_type = random.choices(
        EVENT_TYPES,
        weights=[0.5, 0.25, 0.05, 0.20],  # flere logins enn cancels
        k=1,
    )[0]

    amount = 0.0
    if event_type == "purchase":
        amount = float(np.round(random.uniform(100, 1500), 2))

    return {
        "event_time": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "customer_id": customer_id,
        "product": product,
        "event_type": event_type,
        "amount": amount,
        "channel": random.choice(["web", "app", "phone"]),
    }


def main():
    print(f"Writing events to: {EVENT_DIR}")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            # lag en liten batch med events og skriv til én fil
            batch = [generate_event() for _ in range(random.randint(5, 20))]
            ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
            out_path = EVENT_DIR / f"events_{ts}.json"

            with out_path.open("w", encoding="utf-8") as f:
                for ev in batch:
                    f.write(json.dumps(ev) + "\n")

            print(f"Wrote {len(batch)} events to {out_path.name}")
            time.sleep(random.uniform(1.0, 3.0))  # liten pause mellom batcher
    except KeyboardInterrupt:
        print("\nStopped event generator.")


if __name__ == "__main__":
    main()
