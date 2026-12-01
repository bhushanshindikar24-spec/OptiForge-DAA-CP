import asyncio
import json
import sys
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest
from fastapi.testclient import TestClient

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from backend.main import app
from backend.problems import global_registry
from backend.core.engine import global_engine
from backend.persistence.database import save_experiment
from backend.ai.config import get_ai_settings
from backend.ai.llama_cpp_client import (
    LlamaCppClient,
    AIConnectionError,
    AIModelNotLoadedError,
    AITimeoutError,
    AIMalformedResponseError,
    _extract_json_from_text,
)
from backend.ai.deterministic_selector import (
    NoEligibleAlgorithmError,
    global_hybrid_selector,
)
from backend.ai.problem_interpreter import ProblemInterpreterService
from backend.ai.explanation_service import ExplanationService
from backend.ai.schemas import AIStatusResponse, AnalyzeProblemRequest, ClarifyProblemRequest

client = TestClient(app)


# ==============================================================================
# 1. LLAMA.CPP CLIENT, CONFIG, STATUS, JSON PARSING, TIMEOUT & RETRIES
# ==============================================================================

def test_llama_cpp_status_unavailable():
    async def _run():
        lc = LlamaCppClient(base_url="http://127.0.0.1:8080", model="qwen3-4b")
        mock_async_client = AsyncMock()
        mock_async_client.__aenter__.return_value.get = AsyncMock(
            side_effect=httpx.ConnectError("Connection refused")
        )
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_async_client):
            status = await lc.check_status()
            assert status.ai_provider == "llama_cpp"
            assert status.service_available is False
            assert status.model_available is False
            assert status.status_code == "service_unavailable"
            assert status.configured_model == "qwen3-4b"
            assert any("llama-server" in s for s in status.setup_instructions)

    asyncio.run(_run())


def test_llama_cpp_status_model_missing_loading_and_ready():
    async def _run():
        lc = LlamaCppClient(base_url="http://127.0.0.1:8080", model="qwen3-4b")

        # Case A: llama-server returns 503 while loading weights
        resp_loading = MagicMock()
        resp_loading.status_code = 503
        resp_loading.json.return_value = {"error": {"message": "Loading model"}}
        mock_c_load = AsyncMock()
        mock_c_load.__aenter__.return_value.get = AsyncMock(return_value=resp_loading)
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_c_load):
            st_load = await lc.check_status()
            assert st_load.service_available is True
            assert st_load.model_available is False
            assert st_load.status_code == "model_missing"

        # Case B: llama-server /health 200, /v1/models loaded different model
        h_ok = MagicMock()
        h_ok.status_code = 200
        h_ok.raise_for_status = MagicMock()
        m_wrong = MagicMock()
        m_wrong.status_code = 200
        m_wrong.raise_for_status = MagicMock()
        m_wrong.json.return_value = {"object": "list", "data": [{"id": "llama3-8b-q4_k_m.gguf"}]}
        mock_c_wrong = AsyncMock()
        mock_c_wrong.__aenter__.return_value.get = AsyncMock(side_effect=[h_ok, m_wrong])
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_c_wrong):
            st_wrong = await lc.check_status()
            assert st_wrong.service_available is True
            assert st_wrong.model_available is False
            assert st_wrong.status_code == "model_missing"

        # Case C: GGUF filename matches configured qwen3-4b without explicit alias
        m_gguf = MagicMock()
        m_gguf.status_code = 200
        m_gguf.raise_for_status = MagicMock()
        m_gguf.json.return_value = {"object": "list", "data": [{"id": "models/Qwen3-4B-Q4_K_M.gguf"}]}
        mock_c_ready = AsyncMock()
        mock_c_ready.__aenter__.return_value.get = AsyncMock(side_effect=[h_ok, m_gguf])
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_c_ready):
            st_ready = await lc.check_status()
            assert st_ready.service_available is True
            assert st_ready.model_available is True
            assert st_ready.status_code == "ready"

    asyncio.run(_run())


def test_ai_json_parsing_and_malformed_rejection():
    raw_qwen = """<think>Analyzing hospital budget problem...</think>
```json
{"problem_id": "knapsack", "input_data": {"capacity": 50}}
```"""
    parsed = _extract_json_from_text(raw_qwen)
    assert parsed["problem_id"] == "knapsack"
    assert parsed["input_data"]["capacity"] == 50

    with pytest.raises(AIMalformedResponseError):
        _extract_json_from_text("Plain prose without JSON.")

    with pytest.raises(AIMalformedResponseError):
        _extract_json_from_text('{"problem_id": "knapsack", "input_data": {')


def test_llama_cpp_chat_timeout_retry_and_errors():
    async def _run():
        lc = LlamaCppClient(base_url="http://127.0.0.1:8080", model="qwen3-4b", max_retries=1)

        # 1. HTTP 404 model not loaded
        resp_404 = MagicMock()
        resp_404.status_code = 404
        resp_404.text = "model 'qwen3-4b' not found"
        mock_c404 = AsyncMock()
        mock_c404.__aenter__.return_value.post = AsyncMock(return_value=resp_404)
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_c404):
            with pytest.raises(AIModelNotLoadedError):
                await lc.chat_json("sys", "usr")

        # 2. Malformed OpenAI response retries max_retries=1 times then raises
        resp_bad = MagicMock()
        resp_bad.status_code = 200
        resp_bad.json.return_value = {"choices": [{"message": {"content": "NOT_JSON_AT_ALL"}}]}
        mock_cbad = AsyncMock()
        mock_post_bad = AsyncMock(return_value=resp_bad)
        mock_cbad.__aenter__.return_value.post = mock_post_bad
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_cbad):
            with pytest.raises(AIMalformedResponseError):
                await lc.chat_json("sys", "usr", max_retries=1)
        assert mock_post_bad.await_count == 2

        # 3. Transient ReadTimeout followed by valid JSON response succeeds on retry
        resp_ok = MagicMock()
        resp_ok.status_code = 200
        resp_ok.json.return_value = {"choices": [{"message": {"content": '{"ok": true}'}}]}
        mock_cretry = AsyncMock()
        mock_post_retry = AsyncMock(side_effect=[httpx.ReadTimeout("timeout"), resp_ok])
        mock_cretry.__aenter__.return_value.post = mock_post_retry
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_cretry):
            out = await lc.chat_json("sys", "usr", max_retries=1)
            assert out["ok"] is True
        assert mock_post_retry.await_count == 2

        # 4. Persistent timeout raises AITimeoutError
        mock_cto = AsyncMock()
        mock_cto.__aenter__.return_value.post = AsyncMock(side_effect=httpx.ReadTimeout("still timed out"))
        with patch("backend.ai.llama_cpp_client.httpx.AsyncClient", return_value=mock_cto):
            with pytest.raises(AITimeoutError):
                await lc.chat_json("sys", "usr", max_retries=1)

    asyncio.run(_run())


def test_ai_config_env_overrides_and_disabled(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "llama_cpp")
    monkeypatch.setenv("AI_BASE_URL", "http://127.0.0.1:8085/")
    monkeypatch.setenv("AI_MODEL", "qwen3-4b-custom")
    monkeypatch.setenv("AI_ENABLED", "false")
    monkeypatch.setenv("AI_N_GPU_LAYERS", "16")
    monkeypatch.setenv("AI_CTX_SIZE", "2048")

    cfg = get_ai_settings()
    assert cfg.ai_provider == "llama_cpp"
    assert cfg.ai_base_url == "http://127.0.0.1:8085"
    assert cfg.ai_model == "qwen3-4b-custom"
    assert cfg.ai_enabled is False
    assert cfg.ai_n_gpu_layers == 16
    assert cfg.ai_ctx_size == 2048

    async def _run():
        lc = LlamaCppClient()
        st = await lc.check_status()
        assert st.status_code == "service_unavailable"
        assert st.ai_enabled is False
        with pytest.raises(AIConnectionError):
            await lc.chat_json("sys", "usr")

    asyncio.run(_run())


# ==============================================================================
# 2. FIX 1 — STRICT ALGORITHM ELIGIBILITY & SAFE FALLBACK (NEVER BYPASS)
# ==============================================================================

def test_valid_and_invalid_rf_with_eligible_fallback():
    tsp = global_registry.get_problem("tsp")
    tsp_small = tsp.generate_instance({"num_cities": 6}, seed=42)

    # 1. Valid Random Forest recommendation -> accepted directly without override
    with patch("backend.ai.deterministic_selector.global_selector.extract_and_predict", return_value={
        "problem_id": "tsp",
        "extracted_features": {"num_cities": 6.0},
        "predicted_best_algorithm": "tsp_held_karp",
        "confidence": 0.93,
        "feature_importance": {"num_cities": 0.85},
        "rationale": "RF picked Held-Karp.",
        "fallback_policy_used": False,
    }):
        sel_valid = global_hybrid_selector.select(tsp, tsp_small)
        assert sel_valid.deterministic_override is False
        assert sel_valid.selected_algorithm_id == "tsp_held_karp"
        assert sel_valid.rf_predicted_algorithm == "tsp_held_karp"

    # 2. Invalid Random Forest recommendation on N=20 -> rejected, valid fallback chosen
    tsp_20 = tsp.generate_instance({"num_cities": 20}, seed=42)
    with patch("backend.ai.deterministic_selector.global_selector.extract_and_predict", return_value={
        "problem_id": "tsp",
        "extracted_features": {"num_cities": 20.0},
        "predicted_best_algorithm": "tsp_held_karp",
        "confidence": 0.91,
        "feature_importance": {"num_cities": 0.85},
        "rationale": "RF mistakenly picked Held-Karp for N=20.",
        "fallback_policy_used": False,
    }):
        sel_fb = global_hybrid_selector.select(tsp, tsp_20)
        assert sel_fb.deterministic_override is True
        assert sel_fb.selected_algorithm_id == "tsp_2opt"
        hk = next(c for c in sel_fb.rejected_alternatives if c.algorithm_id == "tsp_held_karp")
        assert hk.eligible is False
        assert "18" in (hk.rejection_reason or "")


def test_no_eligible_algorithms_stops_safely_never_executes_ineligible():
    """Proves Fix 1: when all candidates fail preconditions, no fallback candidate is forced."""
    ks = global_registry.get_problem("knapsack")
    inst = ks.get_default_instance()

    # Case A: All candidates fail check_algorithm_eligibility (mocked precondition exhaustion)
    with patch("backend.ai.deterministic_selector.check_algorithm_eligibility", return_value=(False, "Precondition unsatisfied")):
        with pytest.raises(NoEligibleAlgorithmError) as exc_info:
            global_hybrid_selector.select(ks, inst)
        assert len(exc_info.value.eligibility_checks) == 3
        assert all(not c.eligible for c in exc_info.value.eligibility_checks)

    # Case B: Real precondition failure across all algorithms (empty items / invalid instance in direct selector call)
    bad_inst = {"capacity": 50, "items": []}
    with pytest.raises(NoEligibleAlgorithmError):
        global_hybrid_selector.select(ks, bad_inst)

    # Case C: API /solve stops safely with HTTP 422 NO_ELIGIBLE_ALGORITHM and never runs engine
    with patch("backend.ai.deterministic_selector.check_algorithm_eligibility", return_value=(False, "Global safeguard blocked")), \
         patch("backend.core.engine.global_engine.start", new_callable=AsyncMock) as mock_engine_start:
        res = client.post("/api/general-solver/solve", json={
            "problem_id": "knapsack",
            "instance": inst,
            "auto_explain": False,
        })
        assert res.status_code == 422
        assert res.json()["error_code"] == "NO_ELIGIBLE_ALGORITHM"
        mock_engine_start.assert_not_called()


# ==============================================================================
# 3. FIX 2 — ACCURATE EXACT VS APPROXIMATE VS HEURISTIC VS FEASIBLE CLASSIFICATIONS
# ==============================================================================

def test_accurate_solution_quality_classifications():
    ks_inst = {
        "capacity": 50,
        "items": [
            {"id": 0, "name": "Ventilator", "weight": 10, "value": 60},
            {"id": 1, "name": "Scanner", "weight": 20, "value": 100},
            {"id": 2, "name": "Sterilizer", "weight": 30, "value": 120},
        ],
    }

    # 1. Exact DP completed -> Proven Optimal
    res_dp = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": ks_inst,
        "preferred_algorithm_id": "knapsack_dp",
        "auto_explain": False,
    })
    assert res_dp.status_code == 200
    d_dp = res_dp.json()
    assert d_dp["is_feasible"] is True
    assert d_dp["is_optimal_proven"] is True
    assert d_dp["solution_quality_classification"] == "Proven Optimal"
    assert d_dp["objective_value"] == 220.0

    # 2. Heuristic Greedy -> Heuristic Solution (never claims Proven Optimal!)
    res_gr = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": ks_inst,
        "preferred_algorithm_id": "knapsack_greedy",
        "auto_explain": False,
    })
    assert res_gr.status_code == 200
    d_gr = res_gr.json()
    assert d_gr["is_feasible"] is True
    assert d_gr["is_optimal_proven"] is False
    assert d_gr["solution_quality_classification"] == "Heuristic Solution"

    # 3. Approximation algorithm (FFD Bin Packing) -> Approximate Solution + bound
    bp_inst = {
        "bin_capacity": 10,
        "items": [{"id": 0, "size": 6}, {"id": 1, "size": 5}, {"id": 2, "size": 4}],
    }
    res_bp = client.post("/api/general-solver/solve", json={
        "problem_id": "bin_packing",
        "instance": bp_inst,
        "preferred_algorithm_id": "bin_packing_ffd",
        "auto_explain": False,
    })
    assert res_bp.status_code == 200
    d_bp = res_bp.json()
    assert d_bp["is_feasible"] is True
    assert d_bp["is_optimal_proven"] is False
    assert d_bp["solution_quality_classification"] == "Approximate Solution"
    assert "11/9" in (d_bp["approximation_guarantee"] or "")

    # 4. Exact solver stopped at max_steps=10 without optimality proof -> Feasible Solution
    ks12 = global_registry.get_problem("knapsack").generate_instance({"num_items": 12}, seed=42)
    res_trunc = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": ks12,
        "preferred_algorithm_id": "knapsack_bb",
        "max_steps": 10,
        "auto_explain": False,
    })
    assert res_trunc.status_code == 200
    d_trunc = res_trunc.json()
    assert d_trunc["is_feasible"] is True
    assert d_trunc["is_optimal_proven"] is False
    assert d_trunc["solution_quality_classification"] == "Feasible Solution"

    # 5. Infeasible execution -> No Valid Solution (e.g., 3-SAT UNSAT instance)
    unsat_inst = {
        "variables": [1],
        "clauses": [[1], [-1]],
    }
    res_unsat = client.post("/api/general-solver/solve", json={
        "problem_id": "sat_3sat",
        "instance": unsat_inst,
        "preferred_algorithm_id": "sat_dpll",
        "auto_explain": False,
    })
    assert res_unsat.status_code == 200
    d_unsat = res_unsat.json()
    assert d_unsat["is_feasible"] is False
    assert d_unsat["is_optimal_proven"] is False
    assert d_unsat["solution_quality_classification"] == "No Valid Solution"


# ==============================================================================
# 4. FIX 3 — SECURE & GROUNDED EXPLANATION PROVENANCE
# ==============================================================================

def test_explain_provenance_security_and_ai_offline():
    # Step A: Execute real verified solve
    solve_res = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": {
            "capacity": 50,
            "items": [
                {"id": 0, "name": "Ventilator", "weight": 10, "value": 60},
                {"id": 1, "name": "Scanner", "weight": 20, "value": 100},
                {"id": 2, "name": "Sterilizer", "weight": 30, "value": 120},
            ],
        },
        "preferred_algorithm_id": "knapsack_dp",
        "auto_explain": False,
    })
    assert solve_res.status_code == 200
    exp_id = solve_res.json()["experiment_id"]

    # 1. Valid execution ID with mocked Qwen3 explanation -> succeeds and uses authoritative payload
    with patch("backend.ai.llama_cpp_client.global_llama_cpp_client.chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = {
            "summary": "Dynamic Programming proved an optimal benefit of 220.0 within the 50 budget.",
            "decision_breakdown": ["Selected Scanner and Sterilizer."],
            "complexity_note": "Theoretical O(N * W) measured in sub-millisecond runtime.",
            "limitations_and_alternatives": ["Branch & Bound works for float weights."],
        }
        exp_res = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "problem_description": "Hospital purchase budget 50",
        })
        assert exp_res.status_code == 200
        exp_data = exp_res.json()
        assert exp_data["provenance_verified"] is True
        assert exp_data["explanation_available"] is True
        assert "220.0" in exp_data["summary"]
        # Verify authoritative backend payload reached Qwen3
        sent_prompt = mock_chat.call_args[0][1]
        assert "Proven Optimal" in sent_prompt
        assert '"objective_value": 220' in sent_prompt

    # 2. Unknown execution ID -> rejected HTTP 404
    res_unknown = client.post("/api/general-solver/explain", json={
        "experiment_id": "unknown_exec_999",
    })
    assert res_unknown.status_code == 404

    # 3. Altered objective_value -> rejected HTTP 422
    res_tampered_obj = client.post("/api/general-solver/explain", json={
        "experiment_id": exp_id,
        "objective_value": 99999.0,
    })
    assert res_tampered_obj.status_code == 422

    # 4. Altered problem_id -> rejected HTTP 422
    res_tampered_pid = client.post("/api/general-solver/explain", json={
        "experiment_id": exp_id,
        "problem_id": "tsp",
    })
    assert res_tampered_pid.status_code == 422

    # 5. Altered solution -> rejected HTTP 422
    res_tampered_sol = client.post("/api/general-solver/explain", json={
        "experiment_id": exp_id,
        "solution": [1, 1, 1],
    })
    assert res_tampered_sol.status_code == 422

    # 6. Incomplete / cancelled execution status -> rejected HTTP 409
    pending_exp = global_engine.create_experiment(
        problem=global_registry.get_problem("knapsack"),
        algorithm=global_registry.get_algorithm("knapsack", "knapsack_dp"),
        instance=global_registry.get_problem("knapsack").get_default_instance(),
    )
    res_incomplete = client.post("/api/general-solver/explain", json={
        "experiment_id": pending_exp.experiment_id,
    })
    assert res_incomplete.status_code == 409

    # 5. Altered optimality/classification claim on heuristic solve -> rejected HTTP 422
    heuristic_solve = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": {
            "capacity": 50,
            "items": [
                {"id": 0, "name": "Ventilator", "weight": 10, "value": 60},
                {"id": 1, "name": "Scanner", "weight": 20, "value": 100},
                {"id": 2, "name": "Sterilizer", "weight": 30, "value": 120},
            ],
        },
        "preferred_algorithm_id": "knapsack_greedy",
        "auto_explain": False,
    })
    h_exp_id = heuristic_solve.json()["experiment_id"]
    res_fake_opt = client.post("/api/general-solver/explain", json={
        "experiment_id": h_exp_id,
        "is_optimal": True,
    })
    assert res_fake_opt.status_code == 422

    # 6. Failed validation (infeasible solve) -> /explain rejects with HTTP 422
    unsat_solve = client.post("/api/general-solver/solve", json={
        "problem_id": "sat_3sat",
        "instance": {"variables": [1], "clauses": [[1], [-1]]},
        "preferred_algorithm_id": "sat_dpll",
        "auto_explain": False,
    })
    unsat_exp_id = unsat_solve.json()["experiment_id"]
    res_infeas_exp = client.post("/api/general-solver/explain", json={
        "experiment_id": unsat_exp_id,
    })
    assert res_infeas_exp.status_code == 422

    # 7. llama.cpp server unavailable during explanation -> returns explanation_available=False cleanly, valid solve unaffected
    with patch("backend.ai.llama_cpp_client.global_llama_cpp_client.chat_json", side_effect=AIConnectionError("llama-server down")):
        res_off = client.post("/api/general-solver/explain", json={"experiment_id": exp_id})
        assert res_off.status_code == 200
        assert res_off.json()["provenance_verified"] is True
        assert res_off.json()["explanation_available"] is False


# ==============================================================================
# 5. CLARIFICATION, ANTI-HALLUCINATION & UNSUPPORTED WORKFLOWS
# ==============================================================================

def test_missing_info_anti_hallucination_and_clarification():
    async def _run():
        mock_client = MagicMock()
        mock_client.chat_json = AsyncMock(return_value={
            "problem_title": "Hospital Purchase",
            "problem_description": "Purchase equipment within budget.",
            "domain": "Healthcare",
            "problem_id": "knapsack",
            "problem_type": "0/1 Knapsack",
            "objective": "Maximize benefit",
            "optimization_type": "maximize",
            "input_data": {
                "capacity": 100,
                "items": [{"id": 0, "name": "Hallucinated Item", "weight": 25, "value": 50}],
            },
            "missing_information": [],
            "clarification_questions": [],
        })
        interp = ProblemInterpreterService(ai_client=mock_client)
        res1 = await interp.analyze_problem(AnalyzeProblemRequest(
            problem_text="A hospital has a limited budget and needs medical equipment to maximize benefit."
        ))
        assert res1.analysis_status == "clarification_required"
        assert res1.formulation.input_data == {}

        mock_client.chat_json = AsyncMock(return_value={
            "problem_title": "Hospital Purchase",
            "problem_description": "Budget 50 with 3 equipment options.",
            "domain": "Healthcare",
            "problem_id": "knapsack",
            "problem_type": "0/1 Knapsack",
            "objective": "Maximize benefit",
            "optimization_type": "maximize",
            "input_data": {
                "capacity": 50,
                "items": [
                    {"id": 0, "name": "Ventilator", "weight": 10, "value": 60},
                    {"id": 1, "name": "Scanner", "weight": 20, "value": 100},
                    {"id": 2, "name": "Sterilizer", "weight": 30, "value": 120},
                ],
            },
            "missing_information": [],
            "clarification_questions": [],
        })
        res2 = await interp.clarify_problem(ClarifyProblemRequest(
            session_id=res1.session_id,
            answers={"capacity": "50", "items": "Ventilator 10/60, Scanner 20/100, Sterilizer 30/120"},
        ))
        assert res2.analysis_status == "ready_to_solve"
        assert res2.adapter_validation["is_valid"] is True

    asyncio.run(_run())


def test_unsupported_problem_handling():
    async def _run():
        mock_client = MagicMock()
        mock_client.chat_json = AsyncMock(return_value={
            "problem_id": "unsupported",
            "problem_title": "Portfolio Variance Minimization",
            "unsupported_reason": "Continuous quadratic optimization is outside supported discrete adapters.",
            "recommended_adapter_needed": "Quadratic Programming Adapter",
        })
        interp = ProblemInterpreterService(ai_client=mock_client)
        res = await interp.analyze_problem(AnalyzeProblemRequest(
            problem_text="Minimize continuous portfolio variance subject to target expected return."
        ))
        assert res.analysis_status == "unsupported_problem"
        assert res.supported is False

    asyncio.run(_run())


def test_knapsack_mutual_exclusivity_and_unit_scale_audit():
    async def _run():
        # 1. LLM hallucinates "All projects are mutually exclusive" even though prompt does not request it -> stripped cleanly
        mc1 = MagicMock()
        mc1.chat_json = AsyncMock(return_value={
            "problem_title": "Project Selection",
            "problem_description": "Maximize return within budget 50.",
            "domain": "Finance",
            "problem_id": "knapsack",
            "problem_type": "0/1 Knapsack",
            "objective": "Maximize return",
            "optimization_type": "maximize",
            "constraints": {"hard_constraints": ["Total cost <= 50", "All projects are mutually exclusive"]},
            "assumptions": ["All projects are mutually exclusive and cannot be partially funded."],
            "input_data": {
                "capacity": 50,
                "items": [
                    {"id": 0, "name": "Alpha", "weight": 20, "value": 100},
                    {"id": 1, "name": "Beta", "weight": 10, "value": 60},
                ],
            },
            "missing_information": [],
            "clarification_questions": [],
        })
        interp = ProblemInterpreterService(ai_client=mc1)
        res1 = await interp.analyze_problem(AnalyzeProblemRequest(
            problem_text="Select IT projects within budget 50: Alpha cost 20 return 100, Beta cost 10 return 60."
        ))
        assert res1.analysis_status == "ready_to_solve"
        assert not any("mutually exclusive" in a.lower() for a in res1.formulation.assumptions)
        assert not any("mutually exclusive" in c.lower() for c in res1.formulation.constraints.get("hard_constraints", []))

        # 2. Extreme capacity vs item weight unit mismatch (50,000,000 vs 20) -> caught for clarification
        mc2 = MagicMock()
        mc2.chat_json = AsyncMock(return_value={
            "problem_title": "Unit Mismatch",
            "problem_description": "Budget 50 million vs unscaled costs.",
            "domain": "Finance",
            "problem_id": "knapsack",
            "problem_type": "0/1 Knapsack",
            "objective": "Maximize return",
            "optimization_type": "maximize",
            "input_data": {
                "capacity": 50000000,
                "items": [{"id": 0, "name": "Alpha", "weight": 20, "value": 100}],
            },
            "missing_information": [],
            "clarification_questions": [],
        })
        res2 = await ProblemInterpreterService(ai_client=mc2).analyze_problem(AnalyzeProblemRequest(
            problem_text="Budget is 50 million. Alpha cost 20 return 100."
        ))
        assert res2.analysis_status == "clarification_required"
        assert any("unit scale" in m.lower() for m in res2.formulation.missing_information)

        # 3. User explicitly requires mutual exclusivity -> preserved & flagged rather than solved unconstrained
        mc3 = MagicMock()
        mc3.chat_json = AsyncMock(return_value={
            "problem_title": "Exclusive Projects",
            "problem_description": "Projects X and Y are mutually exclusive.",
            "domain": "Finance",
            "problem_id": "knapsack",
            "problem_type": "0/1 Knapsack",
            "objective": "Maximize value",
            "optimization_type": "maximize",
            "input_data": {
                "capacity": 50,
                "items": [
                    {"id": 0, "name": "X", "weight": 20, "value": 100},
                    {"id": 1, "name": "Y", "weight": 20, "value": 90},
                ],
            },
            "missing_information": [],
            "clarification_questions": [],
        })
        res3 = await ProblemInterpreterService(ai_client=mc3).analyze_problem(AnalyzeProblemRequest(
            problem_text="Budget 50: X cost 20 value 100, Y cost 20 value 90. X and Y are mutually exclusive."
        ))
        assert res3.analysis_status == "clarification_required"
        assert any("mutually exclusive" in q.question.lower() for q in res3.formulation.clarification_questions)

    asyncio.run(_run())


def test_edge_cases_zero_negative_types_sessions_and_limits():
    # 1. Zero capacity and zero weight/value handled safely
    r_zero = client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": {"capacity": 0, "items": [{"id": 0, "weight": 0, "value": 0}, {"id": 1, "weight": 5, "value": 10}]},
        "auto_explain": False,
    })
    assert r_zero.status_code == 200
    assert r_zero.json()["is_feasible"] is True
    assert r_zero.json()["objective_value"] == 0.0

    # 2. Facility opening_cost = 0
    r_fac_zero = client.post("/api/general-solver/solve", json={
        "problem_id": "facility_location",
        "instance": {
            "facilities": [{"id": 0, "name": "FreeHub", "x": 0, "y": 0, "opening_cost": 0}],
            "customers": [{"id": 0, "name": "C0", "x": 3, "y": 4}],
        },
        "auto_explain": False,
    })
    assert r_fac_zero.status_code == 200
    assert r_fac_zero.json()["is_feasible"] is True
    assert r_fac_zero.json()["objective_value"] == 5.0

    # 3. Negative & non-numeric invalid types return clean HTTP 400 (never 500)
    assert client.post("/api/general-solver/solve", json={
        "problem_id": "knapsack",
        "instance": {"capacity": "fifty", "items": [{"id": 0, "weight": 10, "value": 20}]},
        "auto_explain": False,
    }).status_code == 400
    assert client.post("/api/general-solver/solve", json={
        "problem_id": "tsp",
        "instance": {"cities": ["CityA", "CityB"]},
        "auto_explain": False,
    }).status_code == 400
    assert client.post("/api/general-solver/solve", json={
        "problem_id": "job_shop",
        "instance": {"num_machines": "two", "jobs": []},
        "auto_explain": False,
    }).status_code == 400
    assert client.post("/api/general-solver/solve", json={
        "problem_id": "facility_location",
        "instance": {"facilities": [{"id": 0, "x": 0, "y": 0, "opening_cost": -5}], "customers": [{"id": 0, "x": 1, "y": 1}]},
        "auto_explain": False,
    }).status_code == 400
    assert client.post("/api/benchmarks", json={
        "problem_id": "knapsack",
        "algorithm_ids": ["knapsack_dp"],
        "instance": {"capacity": -10, "items": [{"id": 0, "weight": 5, "value": 10}]},
        "trials": 1,
    }).status_code == 400

    # 4. Invalid session_id with no problem_text on /clarify -> clean 400
    r_bad_clar = client.post("/api/general-solver/clarify", json={
        "session_id": "nonexistent_session_xyz",
        "answers": {"budget": "50"},
    })
    assert r_bad_clar.status_code == 400

    # 5. AI timeout -> clean HTTP 503
    from backend.ai.llama_cpp_client import AITimeoutError
    with patch("backend.ai.problem_interpreter.global_problem_interpreter.analyze_problem", side_effect=AITimeoutError("Timeout test")):
        assert client.post("/api/general-solver/analyze", json={"problem_text": "Solve knapsack"}).status_code == 503

    # 6. Large input resource safeguards (TSP N=25 -> heuristic; Knapsack N=50 -> greedy; Graph V=18 -> greedy)
    tsp25 = global_registry.get_problem("tsp").generate_instance({"num_cities": 25}, seed=7)
    r_tsp25 = client.post("/api/general-solver/solve", json={"problem_id": "tsp", "instance": tsp25, "auto_explain": False})
    assert r_tsp25.status_code == 200
    assert r_tsp25.json()["selection"]["selected_algorithm_id"] in {"tsp_2opt", "tsp_nn"}
    assert r_tsp25.json()["solution_quality_classification"] == "Heuristic Solution"

    # N=50 with capacity=10000 -> N*W=500,000 exceeds DP 250,000 cap AND N>35 exceeds B&B cap -> Greedy selected
    ks50_large = global_registry.get_problem("knapsack").generate_instance({"num_items": 50, "max_weight": 500, "capacity": 10000}, seed=7)
    r_ks50 = client.post("/api/general-solver/solve", json={"problem_id": "knapsack", "instance": ks50_large, "auto_explain": False})
    assert r_ks50.status_code == 200
    assert r_ks50.json()["selection"]["selected_algorithm_id"] == "knapsack_greedy"
    assert r_ks50.json()["solution_quality_classification"] == "Heuristic Solution"

    # 7. Bin packing extreme unit-scale mismatch detected for clarification
    async def _run_bp_mismatch():
        mc = MagicMock()
        mc.chat_json = AsyncMock(return_value={
            "problem_title": "Bin Unit Mismatch",
            "problem_description": "Pack items",
            "domain": "Logistics",
            "problem_id": "bin_packing",
            "problem_type": "Bin Packing",
            "objective": "Minimize bins",
            "optimization_type": "minimize",
            "input_data": {"bin_capacity": 1000000, "items": [{"id": 0, "size": 5}, {"id": 1, "size": 10}]},
            "missing_information": [],
            "clarification_questions": [],
        })
        r = await ProblemInterpreterService(ai_client=mc).analyze_problem(AnalyzeProblemRequest(
            problem_text="Capacity 1 million and items 5 and 10."
        ))
        assert r.analysis_status == "clarification_required"
        assert any("unit scale" in m.lower() for m in r.formulation.missing_information)

    asyncio.run(_run_bp_mismatch())


# ==============================================================================
# 6. ALL TEN PROBLEM FAMILIES END-TO-END VERIFICATION MATRIX
# ==============================================================================

TEN_FAMILY_SCENARIOS = [
    (
        "knapsack",
        "Hospital budget is 50; Ventilator cost 10 value 60, MRI cost 20 value 100, Sterilizer cost 30 value 120.",
        {
            "capacity": 50,
            "items": [
                {"id": 0, "name": "Ventilator", "weight": 10, "value": 60},
                {"id": 1, "name": "MRI", "weight": 20, "value": 100},
                {"id": 2, "name": "Sterilizer", "weight": 30, "value": 120},
            ],
        },
        "maximize",
    ),
    (
        "tsp",
        "Visit cities A(0,0), B(0,10), C(10,10), D(10,0) and return to start A minimizing distance.",
        {
            "cities": [
                {"id": 0, "name": "A", "x": 0.0, "y": 0.0},
                {"id": 1, "name": "B", "x": 0.0, "y": 10.0},
                {"id": 2, "name": "C", "x": 10.0, "y": 10.0},
                {"id": 3, "name": "D", "x": 10.0, "y": 0.0},
            ],
            "start_city": 0,
        },
        "minimize",
    ),
    (
        "graph_coloring",
        "Schedule exams Math, Physics, Chem with conflicts Math-Physics, Physics-Chem using minimum slots.",
        {
            "vertices": ["Math", "Physics", "Chem"],
            "edges": [["Math", "Physics"], ["Physics", "Chem"]],
        },
        "minimize",
    ),
    (
        "bin_packing",
        "Pack items sized 6, 5, 4 into containers of capacity 10 using minimum containers.",
        {
            "bin_capacity": 10,
            "items": [{"id": 0, "size": 6}, {"id": 1, "size": 5}, {"id": 2, "size": 4}],
        },
        "minimize",
    ),
    (
        "max_independent_set",
        "Pick maximum non-conflicting vertices among V0, V1, V2, V3 with edges 0-1, 1-2, 2-3.",
        {
            "vertices": [{"id": 0, "label": "V0"}, {"id": 1, "label": "V1"}, {"id": 2, "label": "V2"}, {"id": 3, "label": "V3"}],
            "edges": [[0, 1], [1, 2], [2, 3]],
        },
        "maximize",
    ),
    (
        "min_vertex_cover",
        "Monitor every edge 0-1, 1-2, 2-3 using fewest vertices among V0, V1, V2, V3.",
        {
            "vertices": [{"id": 0, "label": "V0"}, {"id": 1, "label": "V1"}, {"id": 2, "label": "V2"}, {"id": 3, "label": "V3"}],
            "edges": [[0, 1], [1, 2], [2, 3]],
        },
        "minimize",
    ),
    (
        "set_cover",
        "Cover universe e1, e2, e3 using minimum-cost subsets S0(cost 3: e1,e2) and S1(cost 2: e2,e3).",
        {
            "universe": ["e1", "e2", "e3"],
            "sets": [
                {"id": 0, "name": "S0", "cost": 3, "elements": ["e1", "e2"]},
                {"id": 1, "name": "S1", "cost": 2, "elements": ["e2", "e3"]},
            ],
        },
        "minimize",
    ),
    (
        "sat_3sat",
        "Satisfy Boolean 3-SAT variables 1,2,3 with clauses (1 or 2 or 3) and (-1 or 2 or -3).",
        {
            "variables": [1, 2, 3],
            "clauses": [[1, 2, 3], [-1, 2, -3]],
        },
        "maximize",
    ),
    (
        "job_shop",
        "Schedule 2 jobs across 2 machines: Job 0 (M0=3, M1=2), Job 1 (M1=4, M0=1) minimizing makespan.",
        {
            "num_machines": 2,
            "jobs": [
                {"id": 0, "name": "Job 0", "operations": [{"machine": 0, "duration": 3}, {"machine": 1, "duration": 2}]},
                {"id": 1, "name": "Job 1", "operations": [{"machine": 1, "duration": 4}, {"machine": 0, "duration": 1}]},
            ],
        },
        "minimize",
    ),
    (
        "facility_location",
        "Open among Facility 0(0,0 cost 10) and Facility 1(100,0 cost 15) to serve Customer 0(1,0).",
        {
            "facilities": [
                {"id": 0, "name": "F0", "x": 0, "y": 0, "opening_cost": 10},
                {"id": 1, "name": "F1", "x": 100, "y": 0, "opening_cost": 15},
            ],
            "customers": [{"id": 0, "name": "C0", "x": 1, "y": 0}],
        },
        "minimize",
    ),
]


@pytest.mark.parametrize("pid,prompt_text,raw_input,opt_type", TEN_FAMILY_SCENARIOS)
def test_ten_problem_family_hybrid_pipeline(pid, prompt_text, raw_input, opt_type):
    """Verifies missing-data clarification, interpreter mapping, adapter validation, RF+eligibility selection, engine solve, validation, and provenance explain for all 10 families."""
    async def _run_missing_clarification():
        mock_oc = MagicMock()
        mock_oc.chat_json = AsyncMock(return_value={
            "problem_title": f"Incomplete {pid}",
            "problem_description": "Solve optimization problem without concrete parameters.",
            "domain": "Operations Research",
            "problem_id": pid,
            "problem_type": pid,
            "objective": f"{opt_type} objective",
            "optimization_type": opt_type,
            "input_data": {},
            "missing_information": ["instance data"],
            "clarification_questions": [],
        })
        interp = ProblemInterpreterService(ai_client=mock_oc)
        return await interp.analyze_problem(
            AnalyzeProblemRequest(problem_text="Please optimize my planning challenge cleanly.")
        )

    clarify_res = asyncio.run(_run_missing_clarification())
    assert clarify_res.analysis_status == "clarification_required"
    assert len(clarify_res.formulation.clarification_questions) >= 1

    async def _run_analyze():
        mock_oc = MagicMock()
        mock_oc.chat_json = AsyncMock(return_value={
            "problem_title": f"Test {pid}",
            "problem_description": prompt_text,
            "domain": "Operations Research",
            "problem_id": pid,
            "problem_type": pid,
            "objective": f"{opt_type} objective",
            "optimization_type": opt_type,
            "input_data": raw_input,
            "missing_information": [],
            "clarification_questions": [],
        })
        interp = ProblemInterpreterService(ai_client=mock_oc)
        return await interp.analyze_problem(AnalyzeProblemRequest(problem_text=prompt_text))

    analyze_res = asyncio.run(_run_analyze())
    assert analyze_res.analysis_status == "ready_to_solve"
    assert analyze_res.adapter_validation["is_valid"] is True
    assert analyze_res.selection_preview is not None

    with patch("backend.ai.llama_cpp_client.global_llama_cpp_client.chat_json", new_callable=AsyncMock) as mock_chat:
        mock_chat.return_value = {
            "summary": f"Verified {pid} execution summary.",
            "decision_breakdown": ["Computed real solution"],
            "complexity_note": "Theoretical vs measured comparison",
            "limitations_and_alternatives": ["Alternative solvers available"],
        }
        solve_res = client.post("/api/general-solver/solve", json={
            "session_id": analyze_res.session_id,
            "problem_id": pid,
            "instance": analyze_res.formulation.input_data,
            "run_comparison": True,
            "auto_explain": True,
            "problem_text": prompt_text,
        })
        assert solve_res.status_code == 200
        sdata = solve_res.json()
        assert sdata["is_feasible"] is True
        assert sdata["solution_quality_classification"] in {
            "Proven Optimal",
            "Feasible Solution",
            "Approximate Solution",
            "Heuristic Solution",
        }
        assert sdata["explanation"]["provenance_verified"] is True
        assert sdata["explanation"]["explanation_available"] is True

        # Independently verify provenance via /explain on stored record
        exp_verify = client.post("/api/general-solver/explain", json={
            "experiment_id": sdata["experiment_id"],
            "problem_id": pid,
            "objective_value": sdata["objective_value"],
            "solution": sdata["solution"],
        })
        assert exp_verify.status_code == 200
        assert exp_verify.json()["provenance_verified"] is True


def test_api_offline_regression_and_status_routes():
    with patch("backend.api.routes_general_solver.global_llama_cpp_client.check_status", new_callable=AsyncMock) as mock_st:
        mock_st.return_value = AIStatusResponse(
            ai_provider="llama_cpp",
            ai_enabled=True,
            service_available=False,
            model_available=False,
            configured_model="qwen3-4b",
            base_url="http://127.0.0.1:8080",
            status_code="service_unavailable",
            message="llama.cpp server offline",
            setup_instructions=["llama-server -m ./models/Qwen3-4B-Q4_K_M.gguf --host 127.0.0.1 --port 8080"],
        )
        res = client.get("/api/ai/status")
        assert res.status_code == 200
        assert res.json()["service_available"] is False
        assert res.json()["ai_provider"] == "llama_cpp"

    with patch("backend.ai.problem_interpreter.global_problem_interpreter.analyze_problem", side_effect=AIConnectionError("Offline")):
        assert client.post("/api/general-solver/analyze", json={"problem_text": "Knapsack budget 50"}).status_code == 503

    with patch("backend.ai.problem_interpreter.global_problem_interpreter.analyze_problem", side_effect=AIMalformedResponseError("Bad JSON")):
        assert client.post("/api/general-solver/analyze", json={"problem_text": "Knapsack budget 50"}).status_code == 502

    # Existing OptiForge endpoints must continue operating seamlessly when llama.cpp is offline
    assert client.get("/api/health").status_code == 200
    assert len(client.get("/api/problems").json()) == 10
    assert client.get("/api/adaptive/info").status_code == 200


def test_human_centric_explanation_summaries_all_ten_families():
    from backend.ai.explanation_service import _build_default_key_metrics, _summarize_solution_for_prompt
    from backend.ai.llama_cpp_client import AITimeoutError

    assert AITimeoutError is not None  # smoke import
    cases = [
        ("knapsack", {"capacity": 50, "items": [{"id": 0, "name": "MRI", "weight": 20, "value": 100}]}, [1], 100.0, {}),
        ("tsp", {"cities": [{"id": 0, "name": "Depot", "x": 0, "y": 0}, {"id": 1, "name": "Stop A", "x": 3, "y": 4}]}, [0, 1], 10.0, {}),
        ("graph_coloring", {"vertices": [{"id": 0, "label": "Math"}, {"id": 1, "label": "Bio"}], "edges": [[0, 1]]}, {"0": 0, "1": 1}, 2.0, {"is_valid_coloring": True}),
        ("bin_packing", {"bin_capacity": 10, "items": [{"id": 0, "name": "Box", "size": 6}]}, [[0]], 1.0, {}),
        ("max_independent_set", {"vertices": [{"id": 0, "label": "S0"}, {"id": 1, "label": "S1"}], "edges": [[0, 1]]}, [0], 1.0, {}),
        ("min_vertex_cover", {"vertices": [{"id": 0, "label": "N0"}, {"id": 1, "label": "N1"}], "edges": [[0, 1]]}, [0], 1.0, {}),
        ("set_cover", {"universe": ["e1", "e2"], "sets": [{"id": 0, "name": "Team A", "cost": 5, "elements": ["e1", "e2"]}]}, [0], 5.0, {}),
        ("sat_3sat", {"variables": [1, 2], "clauses": [[1, 2]]}, {1: True, 2: False}, 1.0, {"is_satisfying_assignment": True, "satisfied_clauses": 1}),
        ("job_shop", {"num_machines": 1, "jobs": [{"id": 0, "name": "J0", "operations": [{"machine": 0, "duration": 4}]}]}, [{"job_id": 0, "op_index": 0, "machine": 0, "start_time": 0, "end_time": 4, "duration": 4}], 4.0, {}),
        ("facility_location", {"facilities": [{"id": 0, "name": "Location 2", "x": 50, "y": 50, "opening_cost": 40}], "customers": [{"id": 0, "name": "Area A", "x": 50, "y": 50}]}, [0], 40.0, {}),
    ]
    for pid, inst, sol, obj, vdet in cases:
        summary = _summarize_solution_for_prompt(pid, inst, sol, obj, vdet)
        assert isinstance(summary, dict) and len(summary) >= 3, f"Empty summary for {pid}"
        metrics = _build_default_key_metrics(pid, obj, True, summary)
        assert len(metrics) >= 2, f"Missing key metrics for {pid}"


def test_multilingual_explanation_translation_and_failure_handling():
    from backend.ai.llama_cpp_client import AITimeoutError

    ambulance_instance = {
        "facilities": [
            {"id": 0, "name": "Location 1", "x": 10, "y": 10, "opening_cost": 50},
            {"id": 1, "name": "Location 2", "x": 50, "y": 50, "opening_cost": 40},
            {"id": 2, "name": "Location 3", "x": 90, "y": 20, "opening_cost": 55},
        ],
        "customers": [
            {"id": 0, "name": "Area A", "x": 50, "y": 50},
            {"id": 1, "name": "Area B", "x": 50, "y": 50},
        ],
    }
    solve_res = client.post("/api/general-solver/solve", json={
        "problem_id": "facility_location",
        "instance": ambulance_instance,
        "auto_explain": False,
        "problem_text": "Open ambulance stations to serve Area A and Area B at minimum total cost.",
    })
    assert solve_res.status_code == 200
    sdata = solve_res.json()
    exp_id = sdata["experiment_id"]
    exact_obj = sdata["objective_value"]
    assert exact_obj == 40.0
    assert sdata["is_feasible"] is True

    # Clear cached explanations for clean test isolation
    from backend.ai.explanation_service import global_explanation_service
    global_explanation_service._english_cache.pop(exp_id, None)
    for l in ("en", "hi", "mr", "hinglish"):
        global_explanation_service._localized_cache.pop((exp_id, l), None)

    en_payload = {
        "your_answer": "Open one ambulance station at Location 2 to serve Area A and Area B at a total cost of 40.",
        "recommended_solution": {
            "summary_points": ["Open Location 2 (opening cost 40) and close Location 1 and Location 3.", "Assign Area A and Area B to Location 2 with 0 service distance."],
            "key_metrics": [
                {"label": "Stations Opened", "value": "1 of 3"},
                {"label": "Total Cost", "value": "40"},
            ],
        },
        "why_this_solution": "Location 2 has the lowest opening cost (40) and sits right beside both emergency areas.",
        "what_this_means": "You cover every emergency area with minimal budget and zero unnecessary stations.",
        "important_things_to_know": ["All constraints are satisfied (Feasible). Heuristic algorithm used — global optimality is not mathematically proven."],
        "next_steps": ["Confirm ambulance parking and road access at Location 2."],
        "complexity_note": "Greedy Add ran cleanly in sub-millisecond time.",
    }
    hi_payload = {
        "your_answer": "Area A और Area B को सेवा देने के लिए Location 2 पर एक एम्बुलेंस स्टेशन खोलें, जिसकी कुल लागत 40 है।",
        "recommended_solution": {
            "summary_points": ["Location 2 (लागत 40) खोलें और Location 1 व Location 3 बंद रखें।"],
            "key_metrics": [
                {"label": "खोले गए स्टेशन", "value": "1 / 3"},
                {"label": "कुल लागत", "value": "40"},
            ],
        },
        "why_this_solution": "Location 2 की शुरुआती लागत सबसे कम (40) है और यह दोनों क्षेत्रों के पास है।",
        "what_this_means": "इससे कम बजट में दोनों आपातकालीन क्षेत्रों को पूरा कवर मिलता है।",
        "important_things_to_know": ["सभी शर्तें पूरी हैं (Feasible), लेकिन यह Heuristic Solution है और पूर्ण इष्टतमता सिद्ध नहीं है।"],
        "next_steps": ["Location 2 पर एम्बुलेंस पार्किंग और सड़क मार्ग की जांच करें।"],
        "complexity_note": "Greedy Add सब-मिलीसेकंड में पूरा हुआ।",
    }
    mr_payload = {
        "your_answer": "Area A आणि Area B ला सेवा देण्यासाठी Location 2 येथे एक रुग्णवाहिका केंद्र सुरू करा; एकूण खर्च 40 आहे.",
        "recommended_solution": {
            "summary_points": ["Location 2 (खर्च 40) सुरू करा आणि Location 1 व Location 3 बंद ठेवा."],
            "key_metrics": [
                {"label": "सुरू केलेली केंद्रे", "value": "1 / 3"},
                {"label": "एकूण खर्च", "value": "40"},
            ],
        },
        "why_this_solution": "Location 2 चा खर्च सर्वात कमी (40) आहे आणि ते दोन्ही भागांच्या जवळ आहे.",
        "what_this_means": "कमी खर्चात सर्व आपत्कालीन भागांना त्वरित सेवा मिळते.",
        "important_things_to_know": ["सर्व अटी पूर्ण आहेत (Feasible), पण हा Heuristic Solution आहे."],
        "next_steps": ["Location 2 येथे पार्किंग व रस्ते सुविधा तपासा."],
        "complexity_note": "Greedy Add जलद पूर्ण झाले.",
    }
    hinglish_payload = {
        "your_answer": "Area A aur Area B ko serve karne ke liye Location 2 par ek ambulance station kholiye; total cost 40 hai.",
        "recommended_solution": {
            "summary_points": ["Location 2 (cost 40) open karein aur Location 1, Location 3 band rakhein."],
            "key_metrics": [
                {"label": "Opened Stations", "value": "1 / 3"},
                {"label": "Total Cost", "value": "40"},
            ],
        },
        "why_this_solution": "Location 2 ki opening cost sabse kam (40) hai aur dono areas ke paas hai.",
        "what_this_means": "Kam kharch mein sabhi emergency areas ko full coverage milta hai.",
        "important_things_to_know": ["Saare constraints satisfied hain (Feasible), lekin yeh Heuristic Solution hai."],
        "next_steps": ["Location 2 par ambulance parking aur road access verify karein."],
        "complexity_note": "Greedy Add sub-millisecond mein complete hua.",
    }

    with patch("backend.ai.llama_cpp_client.global_llama_cpp_client.chat_json", new_callable=AsyncMock) as mock_chat:
        # 1. Incomplete English output -> fails gracefully without crashing
        mock_chat.return_value = {"your_answer": ""}
        res_empty = client.post("/api/general-solver/explain", json={"experiment_id": exp_id, "language": "en"})
        assert res_empty.status_code == 200
        assert res_empty.json()["explanation_available"] is False

        # 2. Full English explanation
        mock_chat.return_value = en_payload
        res_en = client.post("/api/general-solver/explain", json={"experiment_id": exp_id, "language": "en"})
        assert res_en.status_code == 200
        en_data = res_en.json()
        assert en_data["explanation_available"] is True
        assert en_data["language"] == "en"
        assert "Location 2" in en_data["your_answer"]
        assert "40" in en_data["your_answer"]

        # 3. Hindi, Marathi, Hinglish translations preserve 40 and reuse canonical English
        for lang_code, payload in [("hi", hi_payload), ("mr", mr_payload), ("hinglish", hinglish_payload)]:
            mock_chat.reset_mock()
            mock_chat.return_value = payload
            res_loc = client.post("/api/general-solver/explain", json={"experiment_id": exp_id, "language": lang_code})
            assert res_loc.status_code == 200
            ldata = res_loc.json()
            assert ldata["explanation_available"] is True, ldata
            assert ldata["language"] == lang_code
            assert ldata["translated_from"] == "en"
            assert "40" in ldata["your_answer"]
            assert mock_chat.call_count == 1
            # Cached second request for same language -> 0 extra LLM calls
            res_cached = client.post("/api/general-solver/explain", json={"experiment_id": exp_id, "language": lang_code})
            assert res_cached.status_code == 200
            assert mock_chat.call_count == 1

    # 4. Translation failure cases on non-cached refresh: script mismatch, altered objective number, and timeout
    with patch("backend.ai.llama_cpp_client.global_llama_cpp_client.chat_json", new_callable=AsyncMock) as mock_chat:
        # Bad Hindi (English text without Devanagari)
        mock_chat.return_value = en_payload
        res_bad_hi = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "language": "hi",
            "source_explanation": en_data,
            "force_refresh": True,
        })
        assert res_bad_hi.status_code == 200
        assert res_bad_hi.json()["explanation_available"] is False
        assert res_bad_hi.json()["translation_failed"] is True

        # Mixed non-Devanagari Indic script (e.g. Gujarati) in Marathi -> rejected gracefully
        bad_mr_guj = dict(mr_payload)
        bad_mr_guj["your_answer"] = "Location 2 પર एक केंद्र शुरू करें लागत 40."
        mock_chat.return_value = bad_mr_guj
        global_explanation_service._localized_cache.pop((exp_id, "mr"), None)
        res_bad_mr = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "language": "mr",
            "source_explanation": en_data,
        })
        assert res_bad_mr.status_code == 200
        assert res_bad_mr.json()["explanation_available"] is False
        assert res_bad_mr.json()["translation_failed"] is True

        # Plain English returned for Hinglish -> rejected gracefully
        global_explanation_service._localized_cache.pop((exp_id, "hinglish"), None)
        res_bad_hg = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "language": "hinglish",
            "source_explanation": en_data,
        })
        assert res_bad_hg.status_code == 200
        assert res_bad_hg.json()["explanation_available"] is False
        assert res_bad_hg.json()["translation_failed"] is True

        # Altered objective number in Hinglish (999 instead of 40)
        bad_num_payload = dict(hinglish_payload)
        bad_num_payload["your_answer"] = "Location 2 open karein total cost 999 hai."
        bad_num_payload["recommended_solution"] = {
            "summary_points": ["Location 2 cost 999."],
            "key_metrics": [{"label": "Total Cost", "value": "999"}],
        }
        mock_chat.return_value = bad_num_payload
        global_explanation_service._localized_cache.pop((exp_id, "hinglish"), None)
        res_bad_num = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "language": "hinglish",
            "source_explanation": en_data,
        })
        assert res_bad_num.status_code == 200
        assert res_bad_num.json()["explanation_available"] is False
        assert res_bad_num.json()["translation_failed"] is True

        # Translation timeout -> graceful failure preserving availability=False without HTTP 500
        mock_chat.side_effect = AITimeoutError("Timed out waiting for Qwen3")
        global_explanation_service._localized_cache.pop((exp_id, "mr"), None)
        res_timeout = client.post("/api/general-solver/explain", json={
            "experiment_id": exp_id,
            "language": "mr",
            "source_explanation": en_data,
        })
        assert res_timeout.status_code == 200
        assert res_timeout.json()["explanation_available"] is False
        assert res_timeout.json()["translation_failed"] is True
