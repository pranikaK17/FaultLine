from __future__ import annotations

from typing import Any

from neo4j import AsyncGraphDatabase

from config import settings

_driver = None


async def init_neo4j() -> None:
    global _driver
    try:
        _driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
        await _driver.verify_connectivity()
    except Exception:
        _driver = None


async def close_neo4j() -> None:
    global _driver
    if _driver is not None:
        await _driver.close()
    _driver = None


def _graph_bonus(centrality: float, mule: float, loop_detected: bool, community: float) -> int:
    bonus = 0
    if centrality > 0.7:
        bonus += 20
    if mule > 0.5:
        bonus += 15
    if loop_detected:
        bonus += 10
    if community > 0.6:
        bonus += 5
    return min(bonus, 30)


async def get_graph_score(recipient_id: str) -> dict[str, Any]:
    if _driver is None:
        return {
            "recipient_centrality": 0.0,
            "recipient_mule_score": 0.0,
            "loop_detected": False,
            "community_risk_score": 0.0,
            "graph_bonus": 0,
        }

    query = """
    MATCH (r:Recipient {recipient_id: $recipient_id})
    OPTIONAL MATCH (r)-[:IN_COMMUNITY]->(c:Community)
    RETURN
      coalesce(r.centrality, 0.0) AS centrality,
      coalesce(r.mule_score, 0.0) AS mule_score,
      coalesce(r.loop_detected, false) AS loop_detected,
      coalesce(c.risk_score, 0.0) AS community_risk
    LIMIT 1
    """
    try:
        async with _driver.session() as session:
            result = await session.run(query, recipient_id=recipient_id)
            record = await result.single()
            if record is None:
                return {
                    "recipient_centrality": 0.0,
                    "recipient_mule_score": 0.0,
                    "loop_detected": False,
                    "community_risk_score": 0.0,
                    "graph_bonus": 0,
                }
            centrality = float(record["centrality"] or 0.0)
            mule = float(record["mule_score"] or 0.0)
            loop_detected = bool(record["loop_detected"])
            community = float(record["community_risk"] or 0.0)
            return {
                "recipient_centrality": centrality,
                "recipient_mule_score": mule,
                "loop_detected": loop_detected,
                "community_risk_score": community,
                "graph_bonus": _graph_bonus(centrality, mule, loop_detected, community),
            }
    except Exception:
        return {
            "recipient_centrality": 0.0,
            "recipient_mule_score": 0.0,
            "loop_detected": False,
            "community_risk_score": 0.0,
            "graph_bonus": 0,
        }
