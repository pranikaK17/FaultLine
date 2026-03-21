import json, os
from fastapi import APIRouter, Depends, Request
from api.deps import require_analyst

router = APIRouter()


@router.get("/stats", dependencies=[Depends(require_analyst)])
async def model_stats(request: Request):
    stats_path = "models/eval_stats.json"
    if os.path.exists(stats_path):
        with open(stats_path) as f:
            return json.load(f)
    return {"message": "Run training/evaluate.py to generate stats", "model_version": "not trained yet"}


@router.get("/features", dependencies=[Depends(require_analyst)])
async def feature_importance(request: Request):
    scorer = request.app.state.scorer
    if scorer.xgb_model is None:
        return {"message": "Model not loaded"}
    importances = scorer.xgb_model.feature_importances_.tolist()
    names_path = "models/feature_names.json"
    if os.path.exists(names_path):
        with open(names_path) as f:
            names = json.load(f)
        return [{"feature": n, "importance": round(v, 4)} for n, v in sorted(zip(names, importances), key=lambda x: -x[1])]
    return importances
