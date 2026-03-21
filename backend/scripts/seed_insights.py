import asyncio
import httpx
import random
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

API = os.getenv("FAULTLINE_API", "http://localhost:8000")
AUTO_START_API = os.getenv("FAULTLINE_AUTO_START_API", "1") == "1"
BACKEND_DIR = Path(__file__).resolve().parents[1]


async def _ensure_api_available(client: httpx.AsyncClient, quiet: bool = False) -> bool:
    try:
        resp = await client.get(f"{API}/health")
        resp.raise_for_status()
        return True
    except httpx.HTTPError as exc:
        if not quiet:
            print("Could not reach the backend API.")
            print(f"Checked endpoint: {API}/health")
            print(f"Reason: {exc}")
            print("Start the API first: uvicorn api.main:app --reload --port 8000")
        return False


async def _wait_for_api(client: httpx.AsyncClient, retries: int = 20, delay: float = 0.75) -> bool:
    for _ in range(retries):
        if await _ensure_api_available(client, quiet=True):
            return True
        await asyncio.sleep(delay)
    return False

async def seed_insights():
    print("Seeding normal baseline transactions (1% threshold logic)...")
    api_process = None
    async with httpx.AsyncClient(timeout=30.0) as client:
        if not await _ensure_api_available(client):
            if not AUTO_START_API:
                return

            print("Attempting to auto-start backend API...")
            api_process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                cwd=BACKEND_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            if not await _wait_for_api(client):
                print("Auto-start failed. Ensure PostgreSQL and Redis are running, then retry.")
                if api_process and api_process.poll() is None:
                    api_process.terminate()
                return

            print("Backend API started.")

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
            response = await client.post(f"{API}/score", json=payload)
            response.raise_for_status()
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
            response = await client.post(f"{API}/score", json=payload)
            response.raise_for_status()
            print(f"  Sent anomaly: {scenario['note']}")

    if api_process and api_process.poll() is None:
        api_process.terminate()

    print("\n✓ Seeded 208 transactions. Dashboard should now show a 3-4% flagging rate (USP).")

if __name__ == "__main__":
    try:
        asyncio.run(seed_insights())
    except httpx.HTTPError as exc:
        print(f"Seeding failed due to API error: {exc}")
