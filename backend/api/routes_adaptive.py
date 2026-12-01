from fastapi import APIRouter, HTTPException
from typing import Any, Dict
from backend.problems import global_registry
from backend.adaptive.selector import global_selector
from backend.core.models import AdaptivePredictRequest, AdaptivePredictResponse

router = APIRouter(prefix="/api/adaptive", tags=["adaptive"])

@router.post("/predict", response_model=AdaptivePredictResponse)
def predict_algorithm(req: AdaptivePredictRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")

    res = global_selector.extract_and_predict(p, req.instance)
    return AdaptivePredictResponse(
        problem_id=res["problem_id"],
        extracted_features=res["extracted_features"],
        predicted_best_algorithm=res["predicted_best_algorithm"],
        confidence=res["confidence"],
        feature_importance=res["feature_importance"],
        rationale=res["rationale"],
        fallback_policy_used=res["fallback_policy_used"]
    )

@router.get("/info")
def get_adaptive_architecture_info():
    return {
        "title": "OptiForge Adaptive Algorithm Selection Architecture",
        "description": "Instance-space feature extraction coupled with scikit-learn Random Forest model predicting runtime-optimal or objective-optimal algorithms with calibrated probabilities.",
        "baselines": [
            {
                "name": "Always Greedy",
                "description": "Fixed baseline that unconditionally picks the fastest greedy heuristic."
            },
            {
                "name": "Always Exact",
                "description": "Fixed baseline attempting branch & bound or dynamic programming regardless of instance scale."
            },
            {
                "name": "Training Set Majority",
                "description": "Selects the single algorithm with highest historical win-rate on offline training data."
            },
            {
                "name": "Adaptive Random Forest",
                "description": "Supervised model learning decision boundaries over graph density, capacity ratios, and state space dimensions."
            }
        ]
    }
