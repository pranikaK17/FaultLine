from __future__ import annotations

from datetime import datetime
from hashlib import sha1

import httpx

from config import settings


class FIUClient:
    async def submit(self, report_data: dict) -> str:
        # Development-safe default: when endpoint/key is absent, return a deterministic mock ACK.
        if not settings.FIU_IND_API_KEY or "localhost" in settings.FIU_IND_API_URL:
            seed = f"{report_data.get('report_type','UNK')}:{report_data.get('tx_id','na')}:{datetime.utcnow().isoformat()}"
            return f"FIU-ACK-{sha1(seed.encode()).hexdigest()[:10].upper()}"

        headers = {"Authorization": f"Bearer {settings.FIU_IND_API_KEY}"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(f"{settings.FIU_IND_API_URL}/submit", json=report_data, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data.get("acknowledgement_id", "FIU-ACK-UNKNOWN")

    async def check_status(self, report_id: str) -> str:
        if not settings.FIU_IND_API_KEY or "localhost" in settings.FIU_IND_API_URL:
            return "submitted"
        headers = {"Authorization": f"Bearer {settings.FIU_IND_API_KEY}"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{settings.FIU_IND_API_URL}/status/{report_id}", headers=headers)
            response.raise_for_status()
            return response.json().get("status", "unknown")
