"""Seeds 20 demo transactions and 5 demo alerts for local development."""
"""
Seeds 20 demo transactions covering all 4 risk levels.
Run after the API is started: python scripts/seed_demo_data.py
1. Start the API: uvicorn api.main:app --reload --port 8000
2. Create a user in psql, get a token from POST /auth/login
3. Set TOKEN below, then run this script
"""
import asyncio, httpx, random
from datetime import datetime, timedelta

API   = "http://localhost:8000"
TOKEN = "REPLACE_WITH_YOUR_TOKEN"   # paste access_token from POST /auth/login

SCENARIOS = [
    # ── LOW ──
    {"amount_paise":   85_000, "tx_type": "UPI",              "upi_category": "groceries",    "hour": 11, "note": "BigBasket order"},
    {"amount_paise":   42_000, "tx_type": "UPI",              "upi_category": "utilities",    "hour": 29, "note": "Electricity bill"},
    {"amount_paise":   15_000, "tx_type": "IMPS",             "upi_category": None,           "hour": 14, "note": None},
    {"amount_paise":  230_000, "tx_type": "NEFT",             "upi_category": None,           "hour": 10, "note": None},
    {"amount_paise":    6_000, "tx_type": "UPI",              "upi_category": "transportation","hour":  8, "note": "Ola ride"},
    # ── MEDIUM ──
    {"amount_paise":2_500_000, "tx_type": "NEFT",             "upi_category": None,           "hour": 22, "note": None},
    {"amount_paise":  180_000, "tx_type": "UPI",              "upi_category": "transfer",     "hour": 23, "note": None},
    {"amount_paise":  950_000, "tx_type": "CASH_DEPOSIT",     "upi_category": None,           "hour": 15, "note": None},
    {"amount_paise":  500_000, "tx_type": "IMPS",             "upi_category": None,           "hour": 21, "note": None},
    {"amount_paise":  320_000, "tx_type": "UPI",              "upi_category": "others",       "hour": 20, "note": None},
    # ── HIGH ──
    {"amount_paise":4_500_000, "tx_type": "RTGS",             "upi_category": None,           "hour":  2, "note": None},
    {"amount_paise":  980_000, "tx_type": "CASH_DEPOSIT",     "upi_category": None,           "hour": 18, "note": None},
    {"amount_paise":1_200_000, "tx_type": "NEFT",             "upi_category": None,           "hour":  1, "note": None},
    {"amount_paise":  750_000, "tx_type": "UPI",              "upi_category": "transfer",     "hour":  3, "note": None, "ip": "KP"},
    {"amount_paise":2_800_000, "tx_type": "IMPS",             "upi_category": None,           "hour": 23, "note": None},
    # ── CRITICAL ──
    {"amount_paise":9_900_000, "tx_type": "CASH_WITHDRAWAL",  "upi_category": None,           "hour":  3, "note": "KYC update required verify account"},
    {"amount_paise":15_000_000,"tx_type": "INTERNATIONAL_WIRE","upi_category": None,          "hour":  2, "note": None, "ip": "IR", "intl": True},
    {"amount_paise":9_500_000, "tx_type": "CASH_DEPOSIT",     "upi_category": None,           "hour":  4, "note": "otp share account block now"},
    {"amount_paise":8_500_000, "tx_type": "CASH_DEPOSIT",     "upi_category": None,           "hour":  1, "note": "Prize lottery winner claim"},
    {"amount_paise":12_000_000,"tx_type": "RTGS",             "upi_category": None,           "hour":  3, "note": None, "ip": "KP"},
]


async def seed():
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    now = datetime.utcnow()

    async with httpx.AsyncClient(timeout=10.0) as client:
        for i, s in enumerate(SCENARIOS):
            payload = {
                "tx_id":               f"DEMO-{i+1:03d}-{random.randint(1000,9999)}",
                "bank_id":             "DEMO_BANK_001",
                "account_id":          f"ACC{random.randint(10000,99999)}",
                "recipient_id":        f"REC{random.randint(10000,99999)}",
                "amount_paise":        s["amount_paise"],
                "tx_type":             s["tx_type"],
                "upi_category":        s.get("upi_category"),
                "tx_timestamp":        (now - timedelta(hours=random.randint(0,6))).isoformat(),
                "hour_of_day":         s["hour"] % 24,
                "ip_country":          s.get("ip", "IN"),
                "device_fingerprint":  f"dev-{random.randint(1000,9999)}",
                "note":                s.get("note"),
                "account_balance_paise": random.randint(500_000, 10_000_000),
                "is_international":    s.get("intl", False),
            }
            try:
                r = await client.post(f"{API}/score", json=payload, headers=headers)
                res = r.json()
                level = res.get("risk_level", "?")
                score = res.get("final_score", "?")
                print(f"  {payload['tx_id']}  score={score}  level={level}")
            except Exception as e:
                print(f"  {payload['tx_id']}  ERROR: {e}")

    print("\n✓ Done. Open http://localhost:3000/dashboard")


if __name__ == "__main__":
    if TOKEN == "REPLACE_WITH_YOUR_TOKEN":
        print("Set TOKEN first — get it from POST /auth/login")
    else:
        asyncio.run(seed())
