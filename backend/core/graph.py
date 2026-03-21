from __future__ import annotations

from db.neo4j_client import get_graph_score


class GraphAnalyzer:
    async def score(self, recipient_id: str) -> dict:
        return await get_graph_score(recipient_id)
