import json
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from api.deps import require_analyst
from core.model_runtime import load_runtime_config

router = APIRouter()


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


@router.get("/stats", dependencies=[Depends(require_analyst)])
async def stats():
    runtime = load_runtime_config()
    stats_path = _backend_root() / "models" / "stats.json"
    if stats_path.exists():
        stats = json.loads(stats_path.read_text())
        stats["runtime_config"] = {
            "feature_count": runtime.feature_count,
            "thresholds": {
                "medium": runtime.threshold_medium,
                "high": runtime.threshold_high,
                "critical": runtime.threshold_critical,
                "str": runtime.threshold_str,
            },
            "weights": {
                "rule": runtime.weight_rule,
                "iso": runtime.weight_iso,
                "xgb": runtime.weight_xgb,
            },
        }
        return stats
    return {
        "model_version": runtime.model_version,
        "status": "missing_stats_artifact",
        "runtime_config": {
            "feature_count": runtime.feature_count,
            "thresholds": {
                "medium": runtime.threshold_medium,
                "high": runtime.threshold_high,
                "critical": runtime.threshold_critical,
                "str": runtime.threshold_str,
            },
            "weights": {
                "rule": runtime.weight_rule,
                "iso": runtime.weight_iso,
                "xgb": runtime.weight_xgb,
            },
        },
    }


@router.get("/features", dependencies=[Depends(require_analyst)])
async def features(request: Request):
    scorer = getattr(request.app.state, "scorer", None)
    if not scorer or scorer.xgb is None:
        return {"features": []}
    importances = scorer.xgb.feature_importances_
    names = getattr(scorer, "feature_names", [f"f{i}" for i in range(len(importances))])
    ranking = sorted(
        [{"name": names[i], "importance": float(importances[i])} for i in range(len(importances))],
        key=lambda x: x["importance"],
        reverse=True,
    )
    return {"features": ranking[:20]}


@router.get("/versions", dependencies=[Depends(require_analyst)])
async def versions(request: Request):
    scorer = getattr(request.app.state, "scorer", None)
    version = scorer.model_version if scorer else "unavailable"
    return {"versions": [{"version": version, "status": "active"}]}
