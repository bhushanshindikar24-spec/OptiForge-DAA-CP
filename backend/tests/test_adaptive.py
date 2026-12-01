from backend.problems import global_registry
from backend.adaptive.selector import global_selector

def test_adaptive_prediction_all_problems():
    problems = global_registry.list_problems()
    for p in problems:
        inst = p.get_default_instance()
        pred = global_selector.extract_and_predict(p, inst)

        assert pred["problem_id"] == p.problem_id
        assert "predicted_best_algorithm" in pred
        assert pred["confidence"] > 0.0
        assert len(pred["extracted_features"]) >= 3
        assert len(pred["compatible_algorithms"]) >= 2
        assert "rationale" in pred
        assert len(pred["rationale"]) > 5
