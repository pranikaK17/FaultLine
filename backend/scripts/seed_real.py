import asyncio
import httpx
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from pathlib import Path

API = "http://localhost:8000"
RAW_DATA = Path("../data/raw/upi_transactions_2023.csv")

VALID_CATEGORIES = ["groceries", "utilities", "transportation", "entertainment", "healthcare", "education", "transfer", "others"]

async def seed():
    print(f"Reading data from {RAW_DATA}...")
    df = pd.read_csv(RAW_DATA)
    df = df.dropna(subset=["Withdrawal", "Deposit"], how="all")
    df = df.head(50)
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for i, row in df.iterrows():
            amount = float(row["Withdrawal"]) if row["Withdrawal"] > 0 else float(row["Deposit"])
            cat = str(row["Category"]).lower() if pd.notna(row["Category"]) else "others"
            if cat not in VALID_CATEGORIES:
                cat = "others"
            
            payload = {
                "tx_id": str(row["RefNo"]) if pd.notna(row["RefNo"]) else f"UPI-{random.randint(100000, 999999)}",
                "bank_id": "SBI",
                "account_id": "ACC123456",
                "recipient_id": f"REC-{random.randint(1000, 9999)}",
                "amount_paise": int(amount * 100),
                "tx_type": "UPI",
                "upi_category": cat,
                "tx_timestamp": (datetime.now() - timedelta(minutes=random.randint(0, 120))).isoformat(),
                "hour_of_day": datetime.now().hour,
                "ip_country": "IN",
                "device_fingerprint": f"dev-{random.randint(1000, 9999)}",
                "note": f"Real-world data import: {row['Category']}",
                "account_balance_paise": int(float(row["Balance"]) * 100) if pd.notna(row["Balance"]) else 500000,
                "is_international": False
            }
            
            try:
                r = await client.post(f"{API}/score", json=payload)
                if r.status_code == 200:
                    res = r.json()
                    print(f"  Scored {payload['tx_id']}: {res['risk_level']} (Score: {res['final_score']})")
                else:
                    print(f"  Failed {payload['tx_id']}: {r.status_code} - {r.text}")
            except Exception as e:
                print(f"  Error {payload['tx_id']}: {e}")

    print("\n✓ Seeded 50 real transactions. Check http://localhost:3000/dashboard")

if __name__ == "__main__":
    asyncio.run(seed())
