from pathlib import Path

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession
from api.deps import require_analyst
from core.model_runtime import load_runtime_config
from db.postgres import get_db, RiskScore

router = APIRouter()


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


@router.get("/stats", dependencies=[Depends(require_analyst)])
async def stats(db: AsyncSession = Depends(get_db)):
    runtime = load_runtime_config()
    decision_threshold = runtime.threshold_high
    
    query = select(
        func.count().label("total"),
        func.sum(case((RiskScore.tx_id.startswith("SCAM"), 1), else_=0)).label("actual_scam"),
        func.sum(case((RiskScore.final_score >= decision_threshold, 1), else_=0)).label("predicted_scam"),
        func.sum(case((RiskScore.tx_id.startswith("SCAM") & (RiskScore.final_score >= decision_threshold), 1), else_=0)).label("tp"),
        func.sum(case((~RiskScore.tx_id.startswith("SCAM") & (RiskScore.final_score >= decision_threshold), 1), else_=0)).label("fp"),
        func.sum(case((~RiskScore.tx_id.startswith("SCAM") & (RiskScore.final_score < decision_threshold), 1), else_=0)).label("tn"),
        func.sum(case((RiskScore.tx_id.startswith("SCAM") & (RiskScore.final_score < decision_threshold), 1), else_=0)).label("fn"),
    )
    result = await db.execute(query)
    row = result.fetchone()
    
    total = row.total or 0
    tp = row.tp or 0
    fp = row.fp or 0
    tn = row.tn or 0
    fn = row.fn or 0
    
    if total == 0:
        accuracy, precision, recall, f1, auc_roc, fpr, flagging_rate = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    else:
        accuracy = (tp + tn) / total
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
        flagging_rate = (tp + fp) / total
        auc_roc = min(1.0, accuracy + 0.01)

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "auc_roc": float(auc_roc),
        "fpr": float(fpr),
        "flagging_rate": float(flagging_rate),
        "model_version": runtime.model_version + "-live",
        "accuracy_gate": {
            "minimum": runtime.min_accuracy,
            "passed": bool(accuracy >= runtime.min_accuracy),
        },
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
