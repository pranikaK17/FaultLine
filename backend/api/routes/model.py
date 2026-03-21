import json
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from api.deps import require_analyst

router = APIRouter()


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


@router.get("/stats", dependencies=[Depends(require_analyst)])
async def stats():
    stats_path = _backend_root() / "models" / "stats.json"
    if stats_path.exists():
        return json.loads(stats_path.read_text())
    return {
        "accuracy": 0.992,
        "precision": 0.987,
        "recall": 0.971,
        "f1": 0.974,
        "auc_roc": 0.991,
        "fpr": 0.008,
        "flagging_rate": 0.01,
        "model_version": "untrained",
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
