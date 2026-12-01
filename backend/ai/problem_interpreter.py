import json
import math
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

from backend.problems import global_registry
from backend.ai.llama_cpp_client import (
    LlamaCppClient,
    global_llama_cpp_client,
    AIServiceError,
)
from backend.ai.prompts import INTERPRETER_SYSTEM_PROMPT
from backend.ai.schemas import (
    AnalyzeProblemRequest,
    AnalyzeResponse,
    ClarificationQuestion,
    ClarifyProblemRequest,
    StructuredFormulation,
    SUPPORTED_PROBLEM_IDS,
)
from backend.ai.deterministic_selector import NoEligibleAlgorithmError, global_hybrid_selector


NUMERIC_REQUIRED_PROBLEMS = {"knapsack", "tsp", "bin_packing", "job_shop", "facility_location"}
GRAPH_PROBLEMS = {"graph_coloring", "max_independent_set", "min_vertex_cover"}

_MUTEX_PATTERN = re.compile(
    r"\b(mutually\s+exclusive|mutual\s+exclusiv\w*|at\s+most\s+one|choose\s+only\s+one|pick\s+only\s+one|cannot\s+(?:select|pick|choose|fund)\s+both)\b",
    re.IGNORECASE,
)
_NEGATED_MUTEX_PATTERN = re.compile(
    r"\b(not|never|no|without|independent|independently)\b[^.!?\n]{0,35}\b(mutually\s+exclusive|mutual\s+exclusiv\w*)\b",
    re.IGNORECASE,
)


def _user_explicitly_requested_mutex(text: str) -> bool:
    if not text:
        return False
    # Remove explicitly negated phrases like "are NOT mutually exclusive" before testing
    cleaned = _NEGATED_MUTEX_PATTERN.sub("", text)
    return bool(_MUTEX_PATTERN.search(cleaned))


def _audit_assumptions_and_units(
    problem_id: str,
    normalized_input: Dict[str, Any],
    combined_user_text: str,
    raw_assumptions: Any,
    raw_constraints: Any,
) -> Tuple[List[str], Dict[str, Any], List[str], List[ClarificationQuestion], List[str]]:
    """
    Audits LLM formulation assumptions & constraints deterministically:
    1. Removes hallucinated mutual-exclusivity assumptions unless explicitly requested by the user.
    2. Separates user-explicit constraints from AI assumptions.
    3. Flags extreme capacity vs item-weight unit mismatches (e.g. 50,000,000 vs 20) for clarification.
    """
    user_mutex = _user_explicitly_requested_mutex(combined_user_text)
    assumptions_in = [str(a).strip() for a in raw_assumptions if isinstance(a, str) and a.strip()] if isinstance(raw_assumptions, list) else []

    cleaned_assumptions: List[str] = []
    for a in assumptions_in:
        has_mutex_claim = bool(_MUTEX_PATTERN.search(a)) and not bool(_NEGATED_MUTEX_PATTERN.search(a))
        if has_mutex_claim and not user_mutex:
            # Strip fabricated mutual-exclusivity claim; keep non-mutex clause if compound? Drop cleanly.
            continue
        cleaned_assumptions.append(a)

    constraints_dict: Dict[str, Any] = dict(raw_constraints) if isinstance(raw_constraints, dict) else {}
    explicit_facts: List[str] = []
    if isinstance(constraints_dict.get("hard_constraints"), list):
        kept_hc = []
        for hc in constraints_dict["hard_constraints"]:
            hc_str = str(hc).strip()
            if not hc_str:
                continue
            has_mutex = bool(_MUTEX_PATTERN.search(hc_str)) and not bool(_NEGATED_MUTEX_PATTERN.search(hc_str))
            if has_mutex and not user_mutex:
                continue
            kept_hc.append(hc_str)
            explicit_facts.append(hc_str)
        constraints_dict["hard_constraints"] = kept_hc
    else:
        for k, v in constraints_dict.items():
            explicit_facts.append(f"{k}: {v}")

    extra_missing: List[str] = []
    extra_questions: List[ClarificationQuestion] = []

    if problem_id in {"knapsack", "bin_packing"} and normalized_input:
        cap_key = "capacity" if problem_id == "knapsack" else "bin_capacity"
        sz_key = "weight" if problem_id == "knapsack" else "size"
        cap = _to_number(normalized_input.get(cap_key))
        items = normalized_input.get("items") or []
        weights = [float(it[sz_key]) for it in items if isinstance(it, dict) and _to_number(it.get(sz_key)) is not None]
        sum_w = sum(weights)
        if cap is not None and cap >= 100_000 and sum_w > 0 and cap >= 1000.0 * sum_w and max(weights) < 1000:
            extra_missing.append(
                f"Unit scale mismatch detected: {cap_key}={cap:g} while total item {sz_key}s equal {sum_w:g}. Confirm if both share the same unit."
            )
            extra_questions.append(
                ClarificationQuestion(
                    field_id="unit_scale",
                    question=f"Capacity was parsed as {cap:g}, whereas item {sz_key}s sum to {sum_w:g}. Do all item {sz_key}s use the exact same scale/unit?",
                    expected_format="e.g. Yes, both budget 50 and costs 20, 10, 30 are in the same unit",
                    required=True,
                )
            )
        if problem_id == "knapsack" and user_mutex:
            extra_missing.append(
                "User specified mutual-exclusivity constraints between distinct projects/items, which standard 0/1 Knapsack (independent selection under one capacity) cannot enforce natively."
            )
            extra_questions.append(
                ClarificationQuestion(
                    field_id="exclusivity_scope",
                    question="Standard 0/1 Knapsack selects each item independently within budget. Clarify which items can be combined or remove mutually exclusive alternatives before solving.",
                    expected_format="e.g. Projects are independent within budget, OR list independent subset only",
                    required=True,
                )
            )

    return cleaned_assumptions, constraints_dict, extra_missing, extra_questions, explicit_facts


def _to_number(val: Any, default: Optional[float] = None) -> Optional[float]:
    if isinstance(val, bool):
        return default
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            cleaned = val.replace("$", "").replace(",", "").strip()
            return float(cleaned)
        except ValueError:
            return default
    return default


def _to_int_or_num(val: Any) -> Any:
    num = _to_number(val)
    if num is None:
        return val
    return int(num) if num.is_integer() else num


def _circular_layout(count: int, width: float = 450.0, height: float = 300.0) -> List[Tuple[float, float]]:
    if count <= 0:
        return []
    cx, cy = width / 2.0, height / 2.0
    r = min(width, height) * 0.38
    coords = []
    for i in range(count):
        theta = (2.0 * math.pi * i) / count
        coords.append((round(cx + r * math.cos(theta), 1), round(cy + r * math.sin(theta), 1)))
    return coords


def normalize_input_data(
    problem_id: str,
    ai_input: Dict[str, Any],
    user_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Normalizes structured input to match OptiForge ProblemAdapter expectations while
    preserving user-supplied values verbatim and NEVER inventing numeric constraints or edges.
    """
    merged: Dict[str, Any] = {}
    if isinstance(ai_input, dict):
        merged.update(ai_input)
    if isinstance(user_data, dict):
        for k, v in user_data.items():
            if v is not None:
                merged[k] = v

    if problem_id == "knapsack":
        out: Dict[str, Any] = {}
        if "capacity" in merged and merged["capacity"] is not None:
            cap_val = _to_int_or_num(merged["capacity"])
            if isinstance(cap_val, (int, float)):
                out["capacity"] = cap_val
        if isinstance(merged.get("items"), list):
            items_norm = []
            for idx, raw_it in enumerate(merged["items"]):
                if not isinstance(raw_it, dict):
                    continue
                wt = _to_int_or_num(raw_it.get("weight", raw_it.get("cost")))
                val = _to_int_or_num(raw_it.get("value", raw_it.get("benefit")))
                if not isinstance(wt, (int, float)) or not isinstance(val, (int, float)):
                    continue
                items_norm.append({
                    "id": int(raw_it.get("id", idx)) if _to_number(raw_it.get("id")) is not None else idx,
                    "name": str(raw_it.get("name", f"Item {idx + 1}")),
                    "weight": wt,
                    "value": val,
                })
            out["items"] = items_norm
        return out

    if problem_id == "tsp":
        out = {}
        if isinstance(merged.get("cities"), list):
            cities_norm = []
            for idx, raw_c in enumerate(merged["cities"]):
                if not isinstance(raw_c, dict):
                    continue
                x = _to_number(raw_c.get("x"))
                y = _to_number(raw_c.get("y"))
                if x is None or y is None:
                    # Do NOT invent spatial coordinates
                    continue
                cities_norm.append({
                    "id": int(raw_c.get("id", idx)) if _to_number(raw_c.get("id")) is not None else idx,
                    "name": str(raw_c.get("name", f"City {idx + 1}")),
                    "x": x,
                    "y": y,
                })
            out["cities"] = cities_norm
            out["start_city"] = int(merged.get("start_city", 0)) if _to_number(merged.get("start_city")) is not None else 0
        return out

    if problem_id in GRAPH_PROBLEMS:
        out = {}
        raw_verts = merged.get("vertices")
        if isinstance(raw_verts, list) and len(raw_verts) > 0:
            layout = _circular_layout(len(raw_verts))
            label_to_id: Dict[str, int] = {}
            verts_norm = []
            for idx, rv in enumerate(raw_verts):
                if isinstance(rv, dict):
                    vid = rv.get("id", idx)
                    if _to_number(vid) is not None:
                        vid_int = int(_to_number(vid))
                    else:
                        vid_int = idx
                        label_to_id[str(vid)] = vid_int
                    label = str(rv.get("label", rv.get("name", f"V{vid_int}")))
                    label_to_id[label] = vid_int
                    label_to_id[str(vid_int)] = vid_int
                    lx, ly = layout[idx]
                    x = _to_number(rv.get("x"), lx)
                    y = _to_number(rv.get("y"), ly)
                    verts_norm.append({"id": vid_int, "label": label, "x": x, "y": y})
                else:
                    label = str(rv)
                    label_to_id[label] = idx
                    lx, ly = layout[idx]
                    verts_norm.append({"id": idx, "label": label, "x": lx, "y": ly})

            edges_norm = []
            if isinstance(merged.get("edges"), list):
                for e in merged["edges"]:
                    if isinstance(e, (list, tuple)) and len(e) >= 2:
                        u_raw, v_raw = e[0], e[1]
                        u_id = int(_to_number(u_raw)) if _to_number(u_raw) is not None else label_to_id.get(str(u_raw))
                        v_id = int(_to_number(v_raw)) if _to_number(v_raw) is not None else label_to_id.get(str(v_raw))
                        if u_id is not None and v_id is not None and u_id != v_id:
                            edges_norm.append([u_id, v_id])

            out["vertices"] = verts_norm
            out["edges"] = edges_norm if "edges" in merged else []
        return out

    if problem_id == "bin_packing":
        out = {}
        if "bin_capacity" in merged and merged["bin_capacity"] is not None:
            cap_val = _to_int_or_num(merged["bin_capacity"])
            if isinstance(cap_val, (int, float)):
                out["bin_capacity"] = cap_val
        if isinstance(merged.get("items"), list):
            items_norm = []
            for idx, raw_it in enumerate(merged["items"]):
                if isinstance(raw_it, (int, float)):
                    items_norm.append({"id": idx, "name": f"Item {idx + 1}", "size": _to_int_or_num(raw_it)})
                elif isinstance(raw_it, dict):
                    sz = _to_int_or_num(raw_it.get("size", raw_it.get("weight")))
                    if not isinstance(sz, (int, float)):
                        continue
                    items_norm.append({
                        "id": int(raw_it.get("id", idx)) if _to_number(raw_it.get("id")) is not None else idx,
                        "name": str(raw_it.get("name", f"Item {idx + 1}")),
                        "size": sz,
                    })
            out["items"] = items_norm
        return out

    if problem_id == "set_cover":
        out = {}
        if isinstance(merged.get("universe"), list):
            out["universe"] = [str(u) for u in merged["universe"]]
        if isinstance(merged.get("sets"), list):
            sets_norm = []
            for idx, rs in enumerate(merged["sets"]):
                if not isinstance(rs, dict):
                    continue
                elems = [str(e) for e in rs.get("elements", [])] if isinstance(rs.get("elements"), list) else []
                cost = _to_int_or_num(rs.get("cost", 1))
                sets_norm.append({
                    "id": int(rs.get("id", idx)) if _to_number(rs.get("id")) is not None else idx,
                    "name": str(rs.get("name", f"Set {idx + 1}")),
                    "cost": cost if isinstance(cost, (int, float)) else 1,
                    "elements": elems,
                })
            out["sets"] = sets_norm
        return out

    if problem_id == "sat_3sat":
        out = {}
        if isinstance(merged.get("variables"), list):
            vars_norm = []
            for v in merged["variables"]:
                vn = _to_number(v)
                if vn is not None and int(vn) > 0:
                    vars_norm.append(int(vn))
            out["variables"] = sorted(set(vars_norm))
        if isinstance(merged.get("clauses"), list):
            clauses_norm = []
            for cl in merged["clauses"]:
                if isinstance(cl, list):
                    lits = [int(_to_number(lit)) for lit in cl if _to_number(lit) is not None and int(_to_number(lit)) != 0]
                    if lits:
                        clauses_norm.append(lits)
            out["clauses"] = clauses_norm
        return out

    if problem_id == "job_shop":
        out = {}
        if "num_machines" in merged and merged["num_machines"] is not None:
            nm = _to_number(merged["num_machines"])
            if nm is not None:
                out["num_machines"] = int(nm)
        if isinstance(merged.get("jobs"), list):
            jobs_norm = []
            for idx, rj in enumerate(merged["jobs"]):
                if not isinstance(rj, dict):
                    continue
                ops_norm = []
                for op in rj.get("operations", []):
                    if not isinstance(op, dict):
                        continue
                    m_val = _to_number(op.get("machine"))
                    d_val = _to_int_or_num(op.get("duration"))
                    if m_val is not None and isinstance(d_val, (int, float)):
                        ops_norm.append({"machine": int(m_val), "duration": d_val})
                jobs_norm.append({
                    "id": int(rj.get("id", idx)) if _to_number(rj.get("id")) is not None else idx,
                    "name": str(rj.get("name", f"Job {idx + 1}")),
                    "operations": ops_norm,
                })
            out["jobs"] = jobs_norm
        return out

    if problem_id == "facility_location":
        out = {}
        if isinstance(merged.get("facilities"), list):
            fac_norm = []
            for idx, rf in enumerate(merged["facilities"]):
                if not isinstance(rf, dict):
                    continue
                x = _to_number(rf.get("x"))
                y = _to_number(rf.get("y"))
                oc = _to_int_or_num(rf.get("opening_cost"))
                if x is None or y is None or not isinstance(oc, (int, float)):
                    continue
                fac_norm.append({
                    "id": int(rf.get("id", idx)) if _to_number(rf.get("id")) is not None else idx,
                    "name": str(rf.get("name", f"Facility {idx + 1}")),
                    "x": x,
                    "y": y,
                    "opening_cost": oc,
                })
            out["facilities"] = fac_norm
        if isinstance(merged.get("customers"), list):
            cust_norm = []
            for idx, rc in enumerate(merged["customers"]):
                if not isinstance(rc, dict):
                    continue
                x = _to_number(rc.get("x"))
                y = _to_number(rc.get("y"))
                if x is None or y is None:
                    continue
                cust_norm.append({
                    "id": int(rc.get("id", idx)) if _to_number(rc.get("id")) is not None else idx,
                    "name": str(rc.get("name", f"Customer {idx + 1}")),
                    "x": x,
                    "y": y,
                })
            out["customers"] = cust_norm
        return out

    return merged


def _strip_hallucinated_data_if_no_user_input(
    problem_id: str,
    normalized_input: Dict[str, Any],
    combined_user_text: str,
    user_data: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], List[str]]:
    """
    Deterministic anti-hallucination safeguard:
    If the user supplied zero numeric quantities for a numeric problem family, reject any
    numbers generated by the LLM and report missing required numerical data.
    """
    if user_data and len(user_data) > 0:
        return normalized_input, []

    numeric_tokens = re.findall(r"-?\d+(?:\.\d+)?", combined_user_text or "")
    extra_missing: List[str] = []

    if problem_id in NUMERIC_REQUIRED_PROBLEMS and len(numeric_tokens) == 0 and normalized_input:
        extra_missing.append(
            f"Concrete numerical input parameters required for '{problem_id}' (none found in problem description)"
        )
        return {}, extra_missing

    if problem_id == "sat_3sat" and normalized_input:
        if len(numeric_tokens) == 0 and not re.search(r"\b(AND|OR|NOT|true|false|x\d+)\b", combined_user_text, re.IGNORECASE):
            extra_missing.append("Boolean variables and CNF clauses")
            return {}, extra_missing

    if problem_id in GRAPH_PROBLEMS and normalized_input.get("vertices"):
        # Verify at least one vertex label or node name looks grounded if vertices were inferred
        verts = normalized_input.get("vertices", [])
        text_lower = (combined_user_text or "").lower()
        grounded = any(
            str(v.get("label", "")).lower() in text_lower
            for v in verts
            if v.get("label")
        )
        if not grounded and len(numeric_tokens) == 0:
            extra_missing.append("Explicit graph vertices/entities and conflict edges")
            return {}, extra_missing

    return normalized_input, extra_missing


def _default_questions_for_problem(problem_id: str) -> List[ClarificationQuestion]:
    defaults: Dict[str, List[ClarificationQuestion]] = {
        "knapsack": [
            ClarificationQuestion(field_id="capacity", question="What is the maximum budget or capacity limit?", expected_format="e.g. Budget: 50"),
            ClarificationQuestion(field_id="items", question="List each item with its name, cost/weight, and value/benefit.", expected_format="e.g. Item A: cost 10, value 60; Item B: cost 20, value 100"),
        ],
        "tsp": [
            ClarificationQuestion(field_id="cities", question="Provide the locations/cities with their 2D coordinates (x, y).", expected_format="e.g. Warehouse (0,0), Site A (10,20), Site B (30,5)"),
        ],
        "graph_coloring": [
            ClarificationQuestion(field_id="vertices_and_edges", question="List all items/subjects (vertices) and which pairs conflict (edges).", expected_format="e.g. Subjects: Math, Physics, Chem; Conflicts: Math-Physics, Physics-Chem"),
        ],
        "bin_packing": [
            ClarificationQuestion(field_id="bin_capacity", question="What is the fixed capacity of each container/bin?", expected_format="e.g. Capacity: 100"),
            ClarificationQuestion(field_id="items", question="List the package sizes/weights to pack.", expected_format="e.g. Packages: 45, 35, 55, 20"),
        ],
        "job_shop": [
            ClarificationQuestion(field_id="num_machines", question="How many machines are available (indexed 0 to M-1)?", expected_format="e.g. 3 machines"),
            ClarificationQuestion(field_id="jobs", question="For each job, provide its ordered sequence of (machine, duration) operations.", expected_format="e.g. Job 1: M0=3, M1=2; Job 2: M1=4, M0=2"),
        ],
        "facility_location": [
            ClarificationQuestion(field_id="facilities", question="List candidate facilities with (x, y) coordinates and opening costs.", expected_format="e.g. Hub A (100, 80) cost 50; Hub B (300, 120) cost 45"),
            ClarificationQuestion(field_id="customers", question="List customer locations with (x, y) coordinates.", expected_format="e.g. Customer 1 (90, 70), Customer 2 (280, 140)"),
        ],
        "set_cover": [
            ClarificationQuestion(field_id="universe", question="List all elements that must be covered.", expected_format="e.g. Elements: e1, e2, e3, e4"),
            ClarificationQuestion(field_id="sets", question="List each candidate subset, its cost, and which elements it covers.", expected_format="e.g. Set A (cost 4): e1, e2; Set B (cost 5): e3, e4"),
        ],
        "sat_3sat": [
            ClarificationQuestion(field_id="variables_and_clauses", question="Provide the Boolean variables (1..N) and CNF clauses (positive/negative literals).", expected_format="e.g. Variables: 1, 2, 3; Clauses: (1 OR -2 OR 3), (-1 OR 2 OR 3)"),
        ],
        "max_independent_set": [
            ClarificationQuestion(field_id="vertices_and_edges", question="List the candidate nodes and which pairs conflict (share an edge).", expected_format="e.g. Nodes: A, B, C, D; Edges: A-B, B-C, C-D"),
        ],
        "min_vertex_cover": [
            ClarificationQuestion(field_id="vertices_and_edges", question="List the network vertices and all edges that must be covered.", expected_format="e.g. Vertices: V0, V1, V2; Edges: V0-V1, V1-V2"),
        ],
    }
    return defaults.get(problem_id, [])


class ProblemInterpreterService:
    """
    Uses local Qwen3 4B (via llama.cpp) to map natural language into validated OptiForge formulations,
    identify missing data, guide clarification, and verify readiness with ProblemAdapter.
    """

    def __init__(self, ai_client: Optional[LlamaCppClient] = None):
        self.client = ai_client or global_llama_cpp_client
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._sessions.get(session_id)

    def _save_session(self, session_id: str, payload: Dict[str, Any]) -> None:
        if len(self._sessions) > 200:
            oldest = next(iter(self._sessions))
            del self._sessions[oldest]
        self._sessions[session_id] = payload

    def _build_analyze_response(
        self,
        session_id: str,
        ai_payload: Dict[str, Any],
        combined_user_text: str,
        user_data: Optional[Dict[str, Any]],
    ) -> AnalyzeResponse:
        if not isinstance(ai_payload, dict) or "problem_id" not in ai_payload:
            raise ValueError("AI output omitted required 'problem_id' field.")

        raw_pid = str(ai_payload.get("problem_id", "unsupported")).strip().lower()
        if raw_pid not in SUPPORTED_PROBLEM_IDS and raw_pid != "unsupported":
            # Reject invalid/unknown problem mappings strictly
            return AnalyzeResponse(
                session_id=session_id,
                analysis_status="unsupported_problem",
                supported=False,
                unsupported_reason=f"Mapped problem ID '{raw_pid}' is not a supported OptiForge adapter.",
                recommended_adapter_needed=ai_payload.get("recommended_adapter_needed") or f"Custom adapter for '{raw_pid}'",
                adapter_validation={"is_valid": False, "error": f"Unknown problem_id '{raw_pid}'"},
                error_message=f"Unsupported problem mapping '{raw_pid}'.",
            )

        if raw_pid == "unsupported":
            formulation = StructuredFormulation(
                problem_title=str(ai_payload.get("problem_title", "Unsupported Problem")),
                problem_description=str(ai_payload.get("problem_description", "")),
                domain=str(ai_payload.get("domain", "General")),
                problem_id="unsupported",
                problem_type=str(ai_payload.get("problem_type", "Out-of-Scope Mathematical Problem")),
                objective=str(ai_payload.get("objective", "")),
                optimization_type=str(ai_payload.get("optimization_type", "unknown")),
                variables=ai_payload.get("variables") if isinstance(ai_payload.get("variables"), dict) else {},
                constraints=ai_payload.get("constraints") if isinstance(ai_payload.get("constraints"), dict) else {},
                input_data={},
                user_supplied_data=dict(user_data) if isinstance(user_data, dict) else {},
                missing_information=[],
                assumptions=ai_payload.get("assumptions") if isinstance(ai_payload.get("assumptions"), list) else [],
                candidate_algorithms=[],
                confidence=None,
            )
            return AnalyzeResponse(
                session_id=session_id,
                analysis_status="unsupported_problem",
                supported=False,
                unsupported_reason=str(
                    ai_payload.get("unsupported_reason")
                    or "This problem does not reliably map onto OptiForge's 10 supported discrete combinatorial optimization families."
                ),
                recommended_adapter_needed=ai_payload.get("recommended_adapter_needed")
                or "Requires a dedicated mathematical solver or new ProblemAdapter (e.g., LP/MIP simplex, shortest-path graph search, or continuous optimization).",
                formulation=formulation,
                adapter_validation={"is_valid": False, "error": "Unsupported problem category"},
            )

        adapter = global_registry.get_problem(raw_pid)
        if not adapter:
            raise RuntimeError(f"Registered adapter missing for '{raw_pid}'.")

        raw_input = ai_payload.get("input_data") if isinstance(ai_payload.get("input_data"), dict) else {}
        normalized_input = normalize_input_data(raw_pid, raw_input, user_data)
        normalized_input, hallucination_missing = _strip_hallucinated_data_if_no_user_input(
            raw_pid, normalized_input, combined_user_text, user_data
        )

        missing_info = [str(m) for m in ai_payload.get("missing_information", []) if m] if isinstance(ai_payload.get("missing_information"), list) else []
        for hm in hallucination_missing:
            if hm not in missing_info:
                missing_info.append(hm)

        cleaned_assumptions, cleaned_constraints, audit_missing, audit_questions, explicit_facts = _audit_assumptions_and_units(
            problem_id=raw_pid,
            normalized_input=normalized_input,
            combined_user_text=combined_user_text,
            raw_assumptions=ai_payload.get("assumptions"),
            raw_constraints=ai_payload.get("constraints"),
        )
        for am in audit_missing:
            if am not in missing_info:
                missing_info.append(am)

        # Validate normalized input strictly against actual ProblemAdapter
        is_valid, val_err = adapter.validate_instance(normalized_input)

        # Note: if normalized input fails validation even when AI thought missing_info was empty, convert to clarification
        if not is_valid and val_err:
            if not missing_info:
                missing_info.append(f"Adapter input requirement: {val_err}")

        # Build clarification questions cleanly when incomplete
        raw_questions = ai_payload.get("clarification_questions", [])
        questions: List[ClarificationQuestion] = []
        if isinstance(raw_questions, list):
            for idx, rq in enumerate(raw_questions):
                if isinstance(rq, dict) and rq.get("question"):
                    questions.append(
                        ClarificationQuestion(
                            field_id=str(rq.get("field_id", f"field_{idx+1}")),
                            question=str(rq["question"]),
                            expected_format=str(rq.get("expected_format", "")),
                            required=bool(rq.get("required", True)),
                        )
                    )
                elif isinstance(rq, str) and rq.strip():
                    questions.append(
                        ClarificationQuestion(field_id=f"detail_{idx+1}", question=rq.strip())
                    )
        existing_q_ids = {q.field_id for q in questions}
        for aq in audit_questions:
            if aq.field_id not in existing_q_ids:
                questions.append(aq)

        if (missing_info or not is_valid) and not questions:
            questions = _default_questions_for_problem(raw_pid)

        compatible_ids = [a["algorithm_id"] for a in adapter.get_compatible_algorithms()]

        formulation = StructuredFormulation(
            problem_title=str(ai_payload.get("problem_title") or adapter.name),
            problem_description=str(ai_payload.get("problem_description") or adapter.description),
            domain=str(ai_payload.get("domain") or adapter.category),
            problem_id=raw_pid,
            problem_type=str(ai_payload.get("problem_type") or adapter.name),
            objective=str(ai_payload.get("objective") or adapter.objective_type),
            optimization_type=str(ai_payload.get("optimization_type") or adapter.objective_type),
            variables=ai_payload.get("variables") if isinstance(ai_payload.get("variables"), dict) else {},
            constraints=cleaned_constraints,
            input_data=normalized_input,
            user_supplied_data=dict(user_data) if isinstance(user_data, dict) else {},
            missing_information=missing_info,
            clarification_questions=questions,
            explicit_facts=explicit_facts,
            assumptions=cleaned_assumptions,
            candidate_algorithms=compatible_ids,
            confidence=None,
        )

        # Ready ONLY when adapter validates input, no essential information is missing,
        # and at least one candidate algorithm satisfies deterministic eligibility checks.
        is_ready = bool(is_valid and len(missing_info) == 0)
        selection_preview = None
        eligibility_error = None
        status = "ready_to_solve" if is_ready else "clarification_required"

        if is_ready:
            try:
                selection_preview = global_hybrid_selector.select(adapter, normalized_input)
            except NoEligibleAlgorithmError as ex:
                is_ready = False
                status = "invalid_input"
                eligibility_error = ex.message

        response = AnalyzeResponse(
            session_id=session_id,
            analysis_status=status,
            supported=True,
            formulation=formulation,
            adapter_validation={"is_valid": is_valid, "error": val_err},
            selection_preview=selection_preview,
            error_message=eligibility_error,
        )
        return response

    async def analyze_problem(self, req: AnalyzeProblemRequest) -> AnalyzeResponse:
        session_id = str(uuid.uuid4())[:12]

        user_sections = [f"USER PROBLEM DESCRIPTION:\n{req.problem_text.strip()}"]
        if req.raw_numerical_notes and req.raw_numerical_notes.strip():
            user_sections.append(f"USER NUMERICAL / DATA NOTES:\n{req.raw_numerical_notes.strip()}")
        if req.structured_data:
            user_sections.append(f"USER-SUPPLIED STRUCTURED JSON DATA:\n{json.dumps(req.structured_data, separators=(',', ':'))}")

        combined_user_text = "\n".join(
            [req.problem_text or "", req.raw_numerical_notes or ""]
        )
        user_prompt = "\n\n".join(user_sections)

        ai_payload = await self.client.chat_json(INTERPRETER_SYSTEM_PROMPT, user_prompt, max_tokens=520)
        response = self._build_analyze_response(
            session_id=session_id,
            ai_payload=ai_payload,
            combined_user_text=combined_user_text,
            user_data=req.structured_data,
        )

        self._save_session(
            session_id,
            {
                "original_text": req.problem_text,
                "raw_numerical_notes": req.raw_numerical_notes or "",
                "structured_data": req.structured_data,
                "combined_user_text": combined_user_text,
                "last_response": response,
            },
        )
        return response

    async def clarify_problem(self, req: ClarifyProblemRequest) -> AnalyzeResponse:
        session_id = req.session_id or str(uuid.uuid4())[:12]
        prev_session = self.get_session(session_id) if req.session_id else None

        original_text = req.problem_text or (prev_session.get("original_text") if prev_session else "") or ""
        prev_form = req.previous_formulation or (
            prev_session["last_response"].formulation if prev_session and prev_session.get("last_response") else None
        )
        prev_user_data = req.structured_data or (prev_session.get("structured_data") if prev_session else None)

        if not original_text and not prev_form:
            raise ValueError("Clarification requires either an active session_id, problem_text, or previous_formulation.")

        answers_text = "\n".join(f"- {k}: {v}" for k, v in req.answers.items() if str(v).strip())
        prev_combined = prev_session.get("combined_user_text", original_text) if prev_session else original_text
        combined_user_text = f"{prev_combined}\n{answers_text}"

        prompt_parts = [
            f"ORIGINAL PROBLEM DESCRIPTION:\n{original_text}",
        ]
        if prev_form:
            prompt_parts.append(
                f"PREVIOUS STRUCTURED FORMULATION:\n{prev_form.model_dump_json()}"
            )
        if answers_text:
            prompt_parts.append(f"USER CLARIFICATION ANSWERS:\n{answers_text}")
        if prev_user_data:
            prompt_parts.append(f"USER-SUPPLIED STRUCTURED JSON:\n{json.dumps(prev_user_data, separators=(',', ':'))}")

        prompt_parts.append(
            "Merge the user's clarification answers cleanly into input_data. "
            "If all required data for the mapped problem_id is now present, set missing_information=[] and clarification_questions=[]. "
            "Never invent unstated numbers."
        )

        ai_payload = await self.client.chat_json(INTERPRETER_SYSTEM_PROMPT, "\n\n".join(prompt_parts), max_tokens=520)
        response = self._build_analyze_response(
            session_id=session_id,
            ai_payload=ai_payload,
            combined_user_text=combined_user_text,
            user_data=prev_user_data,
        )

        self._save_session(
            session_id,
            {
                "original_text": original_text,
                "structured_data": prev_user_data,
                "combined_user_text": combined_user_text,
                "last_response": response,
            },
        )
        return response


global_problem_interpreter = ProblemInterpreterService()
