from __future__ import annotations

import random
from datetime import datetime, timedelta

import httpx

API = "http://localhost:8000/score"


def _tx(i: int) -> dict:
    now = datetime.utcnow() - timedelta(minutes=i * 3)
    high = i % 4 == 0
    return {
        "tx_id": f"DEMO-TX-{i:04d}",
        "bank_id": "0000001",
        "account_id": f"ACC-{1000+i}",
        "recipient_id": f"RCPT-{i%7}",
        "amount_paise": random.randint(20000, 7000000) if high else random.randint(1000, 250000),
        "tx_type": random.choice(["UPI", "NEFT", "IMPS", "CASH_WITHDRAWAL"]),
        "upi_category": random.choice(["groceries", "utilities", "transfer", "others"]),
        "tx_timestamp": now.isoformat(),
        "hour_of_day": now.hour,
        "ip_country": random.choice(["IN", "IN", "IN", "IR"]),
        "device_fingerprint": f"dev-{i%3}",
        "note": random.choice(["", "utility bill", "kyc update required", "transfer"]),
        "account_balance_paise": random.randint(100000, 12000000),
        "is_international": bool(i % 9 == 0),
    }


def run() -> None:
    with httpx.Client(timeout=20.0) as client:
        for i in range(20):
            res = client.post(API, json=_tx(i))
            print(i, res.status_code)
    print("Seed completed")


if __name__ == "__main__":
    run()
