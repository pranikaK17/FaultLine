import asyncio
import httpx
import random
from datetime import datetime, timedelta

API = "http://localhost:8000"

async def seed_insights():
    print("Seeding normal baseline transactions (1% threshold logic)...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. 200 Normal Transactions (Low Risk)
        for i in range(200):
            amount = random.uniform(10, 5000)
            payload = {
                "tx_id": f"NORMAL-{random.randint(100000, 999999)}",
                "bank_id": "SBI",
                "account_id": f"ACC-{random.randint(100, 110)}",
                "recipient_id": f"REC-{random.randint(1000, 9999)}",
                "amount_paise": int(amount * 100),
                "tx_type": "UPI",
                "upi_category": random.choice(["groceries", "utilities", "transportation"]),
                "tx_timestamp": (datetime.now() - timedelta(minutes=random.randint(0, 1440))).isoformat(),
                "hour_of_day": random.randint(9, 21), # Regular hours
                "ip_country": "IN",
                "device_fingerprint": f"dev-{random.randint(1000, 1050)}",
                "note": "Payment",
                "account_balance_paise": random.randint(1000000, 5000000),
                "is_international": False
            }
            await client.post(f"{API}/score", json=payload)
            if i % 50 == 0: print(f"  Sent {i} normal tx...")

        # 2. 8 Highly Suspicious Transactions (Critical Risk)
        scam_scenarios = [
            {"note": "KYC UPDATE URGENT", "amount": 95000, "hour": 3},
            {"note": "VERIFY ACCOUNT NOW", "amount": 145000, "hour": 4},
            {"note": "Reward Claim", "amount": 80000, "hour": 2},
            {"note": "Unusual Transfer", "amount": 190000, "hour": 23},
            {"note": "Emergency Medical Funds", "amount": 250000, "hour": 1},
        ]
        
        print("Seeding high-risk anomalies...")
        for i, scenario in enumerate(scam_scenarios):
            payload = {
                "tx_id": f"SCAM-{random.randint(1000, 9999)}",
                "bank_id": "SBI",
                "account_id": "ACC-DRAIN-001",
                "recipient_id": "REC-MULE-999",
                "amount_paise": int(scenario["amount"] * 100),
                "tx_type": "UPI",
                "upi_category": "transfer",
                "tx_timestamp": (datetime.now() - timedelta(minutes=random.randint(10, 60))).isoformat(),
                "hour_of_day": scenario["hour"],
                "ip_country": "IN",
                "device_fingerprint": "dev-unknown-os",
                "note": scenario["note"],
                "account_balance_paise": 100000, # Low balance vs high amount
                "is_international": False
            }
            await client.post(f"{API}/score", json=payload)
            print(f"  Sent anomaly: {scenario['note']}")

    print("\n✓ Seeded 208 transactions. Dashboard should now show a 3-4% flagging rate (USP).")

if __name__ == "__main__":
    asyncio.run(seed_insights())
