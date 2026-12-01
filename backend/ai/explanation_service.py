import json
import re
from typing import Any, Dict, List, Optional, Tuple

from backend.ai.llama_cpp_client import (
    LlamaCppClient,
    AIServiceError,
    global_llama_cpp_client,
)
from backend.ai.prompts import (
    EXPLANATION_SYSTEM_PROMPT,
    EXPLANATION_TRANSLATION_SYSTEM_PROMPT,
    TRANSLATION_SYSTEM_PROMPTS,
)
from backend.ai.schemas import (
    ExplainGeneralSolutionResponse,
    ExplanationKeyMetric,
    ExplanationLanguage,
    RecommendedSolutionDetail,
)
from backend.problems.facility_location import get_total_fl_cost


LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "hi": "Hindi (Devanagari script, natural everyday language)",
    "mr": "Marathi (Devanagari script, natural everyday language)",
    "hinglish": "Hinglish (natural Hindi written in Roman/English letters)",
}

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_OTHER_INDIC_RE = re.compile(r"[\u0980-\u0D7F]")
_HINGLISH_MARKERS_RE = re.compile(
    r"\b(hai|hain|ko|ka|ki|ke|mein|me|par|aur|se|liye|sabhi|sabse|kam|zyada|chahiye|milega|milegi|kholein|kholiye|kholna|kholo|karna|karein|kare|karo|karke|hoga|hogi|yeh|woh|nahi|apna|aapka|aapko|iska|jiska|lekin|kyunki|isliye|toh|bhi|pehle|baad|chuno|chunein|jaayein|jaana|rasta|doori|kharch|laagat|samay|behtar|saare|saari|saath|shuru|tak|sahi|aage|dono|poore|poori|hote|hue|wapas|rakhein|bachat|bachega|kiya|gaya|wala|wale|wali)\b",
    re.I,
)

_METRIC_LABEL_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "Selected Items": {"hi": "चुने गए आइटम", "mr": "निवडलेल्या वस्तू", "hinglish": "Chune Gaye Items"},
    "Capacity Used": {"hi": "उपयोग की गई क्षमता", "mr": "वापरलेली क्षमता", "hinglish": "Capacity Used"},
    "Total Value": {"hi": "कुल मूल्य", "mr": "एकूण मूल्य", "hinglish": "Kul Value"},
    "Stops Covered": {"hi": "तय किए गए स्टॉप", "mr": "पूर्ण केलेले थांबे", "hinglish": "Stops Covered"},
    "Cities Visited": {"hi": "तय किए गए शहर", "mr": "भेटी दिलेली शहरे", "hinglish": "Cities Visited"},
    "Total Distance": {"hi": "कुल दूरी", "mr": "एकूण अंतर", "hinglish": "Kul Doori (Distance)"},
    "Route Distance": {"hi": "कुल रूट दूरी", "mr": "एकूण मार्ग अंतर", "hinglish": "Kul Route Doori"},
    "Facilities Opened": {"hi": "खोले गए केंद्र", "mr": "सुरू केलेली केंद्रे", "hinglish": "Khole Gaye Stations"},
    "Stations Opened": {"hi": "खोले गए स्टेशन", "mr": "सुरू केलेली स्थानके", "hinglish": "Khole Gaye Stations"},
    "Areas / Customers Served": {"hi": "सेवा प्राप्त क्षेत्र", "mr": "सेवा दिलेले भाग", "hinglish": "Cover Kiye Gaye Areas"},
    "Total Cost (Opening + Service)": {"hi": "कुल लागत (शुरुआती + सेवा)", "mr": "एकूण खर्च (सुरुवात + सेवा)", "hinglish": "Kul Kharch (Total Cost)"},
    "Total Cost": {"hi": "कुल लागत", "mr": "एकूण खर्च", "hinglish": "Kul Kharch (Total Cost)"},
    "Bins Used": {"hi": "उपयोग किए गए डिब्बे", "mr": "वापरलेले डबे", "hinglish": "Bins Used"},
    "Bin Capacity": {"hi": "डिब्बे की क्षमता", "mr": "डब्याची क्षमता", "hinglish": "Har Bin Ki Capacity"},
    "Colors / Slots Needed": {"hi": "आवश्यक रंग / स्लॉट", "mr": "आवश्यक रंग / स्लॉट", "hinglish": "Zaroori Colors / Slots"},
    "Entities Scheduled": {"hi": "निर्धारित इकाइयाँ", "mr": "नियोजित घटक", "hinglish": "Scheduled Entities"},
    "Groups Selected": {"hi": "चुने गए समूह", "mr": "निवडलेले गट", "hinglish": "Chune Gaye Groups"},
    "Elements Covered": {"hi": "कवर किए गए तत्व", "mr": "कव्हर केलेले घटक", "hinglish": "Cover Kiye Elements"},
    "Total Completion Time": {"hi": "कुल समाप्ति समय", "mr": "एकूण पूर्ण वेळ", "hinglish": "Kul Completion Time"},
    "Jobs / Machines": {"hi": "कार्य / मशीनें", "mr": "कामे / यंत्रे", "hinglish": "Jobs / Machines"},
    "Rules Satisfied": {"hi": "संतुष्ट नियम", "mr": "पूर्ण झालेले नियम", "hinglish": "Satisfied Rules"},
    "Selected Entities": {"hi": "चयनित इकाइयाँ", "mr": "निवडलेले घटक", "hinglish": "Chune Gaye Nodes"},
    "Objective Value": {"hi": "लक्ष्य मान", "mr": "उद्दिष्ट मूल्य", "hinglish": "Objective Value"},
    "Constraints Satisfied": {"hi": "सभी नियम संतुष्ट", "mr": "सर्व अटी पूर्ण", "hinglish": "Saare Rules Satisfied"},
}


def _localize_key_metrics(
    metrics: List[ExplanationKeyMetric],
    lang: ExplanationLanguage,
) -> List[ExplanationKeyMetric]:
    if lang == "en":
        return metrics
    out: List[ExplanationKeyMetric] = []
    for m in metrics:
        mapped_label = _METRIC_LABEL_TRANSLATIONS.get(m.label, {}).get(lang, m.label)
        val = m.value
        if val == "Yes":
            val = {"hi": "हाँ", "mr": "होय", "hinglish": "Haan"}.get(lang, val)
        elif val == "No":
            val = {"hi": "नहीं", "mr": "नाही", "hinglish": "Nahi"}.get(lang, val)
        elif "round trip" in val:
            rep = {"hi": "राउंड ट्रिप", "mr": "परतीचा प्रवास", "hinglish": "round trip"}.get(lang, "round trip")
            val = val.replace("cities (round trip)", rep).replace("round trip", rep)
        out.append(ExplanationKeyMetric(label=mapped_label, value=val))
    return out


def _build_localized_domain_sections(
    *,
    lang: ExplanationLanguage,
    objective_value: float,
    is_feasible: bool,
    is_optimal_proven: bool,
    solution_quality_classification: str,
    selected_algorithm_name: str,
    solution_summary: Any,
    source: ExplainGeneralSolutionResponse,
) -> Dict[str, Any]:
    """Deterministic 0ms verified localized points for B, D, E, F so LLM only translates concise q,a,w."""
    obj_str = _format_num(objective_value)
    src_points = source.recommended_solution.summary_points or source.decision_breakdown or []
    first_detail = ""
    if isinstance(solution_summary, dict):
        if "named_route_returning_to_start" in solution_summary:
            route = " -> ".join(str(x) for x in (solution_summary.get("named_route_returning_to_start") or []))
            first_detail = route
        elif "selected_items" in solution_summary:
            names = [str(it.get("name", "")) for it in (solution_summary.get("selected_items") or []) if it.get("name")]
            first_detail = ", ".join(names[:8])
        elif "opened_facilities" in solution_summary:
            names = [str(f.get("name", "")) for f in (solution_summary.get("opened_facilities") or []) if f.get("name")]
            first_detail = ", ".join(names[:6])

    if lang == "hi":
        summary_pts = [
            f"सत्यापित परिणाम मान: {obj_str}" + (f" ({first_detail})" if first_detail else ""),
        ]
        what_means = f"सभी नियमों का पालन करते हुए {obj_str} का सर्वश्रेष्ठ व्यावहारिक परिणाम प्राप्त हुआ।"
        important = [
            f"स्थिति: {'सभी नियम पूर्ण (Feasible)' if is_feasible else 'अपूर्ण (Infeasible)'} — {solution_quality_classification} ({selected_algorithm_name})।",
            "परिणाम पूरी तरह दिए गए संख्यात्मक डेटा और सीमाओं पर आधारित है।",
        ]
        next_steps = [
            "ऊपर दिए गए चरण-दर-चरण 3D/2D दृश्य और गणितीय तालिका की जांच करें।",
            "इस समाधान को साझा करने के लिए PDF या JSON रिपोर्ट डाउनलोड करें।",
        ]
    elif lang == "mr":
        summary_pts = [
            f"पडताळलेले उद्दिष्ट मूल्य: {obj_str}" + (f" ({first_detail})" if first_detail else ""),
        ]
        what_means = f"सर्व अटी पूर्ण करून {obj_str} हा सर्वोत्तम व्यावहारिक परिणाम मिळाला आहे."
        important = [
            f"स्थिती: {'सर्व अटी पूर्ण (Feasible)' if is_feasible else 'अपूर्ण (Infeasible)'} — {solution_quality_classification} ({selected_algorithm_name}).",
            "हा निकाल पूर्णपणे दिलेल्या डेटा आणि मर्यादांवर आधारित आहे.",
        ]
        next_steps = [
            "वरील पायरी-पायरीने 3D/2D दृश्य आणि गणितीय तक्ता तपासा.",
            "हा अहवाल जतन करण्यासाठी PDF किंवा JSON फॉरमॅट डाउनलोड करा.",
        ]
    elif lang == "hinglish":
        summary_pts = [
            f"Verified result score: {obj_str}" + (f" ({first_detail})" if first_detail else "") + " hai.",
        ]
        what_means = f"Saari sharton ko poora karte hue {obj_str} ka sabse behtar practical result mila hai."
        important = [
            f"Status: {'Saare rules satisfied hain (Feasible)' if is_feasible else 'Constraints poore nahi hain'} — {solution_quality_classification} ({selected_algorithm_name}).",
            "Yeh result aapke diye gaye exact numbers aur limits ke hisab se nikala gaya hai.",
        ]
        next_steps = [
            "Upar 3D/2D step-by-step replay aur math calculation table ek baar check karein.",
            "Share karne ke liye niche PDF ya JSON report download kar lein.",
        ]
    else:
        summary_pts = src_points
        what_means = source.what_this_means
        important = source.important_things_to_know or source.limitations_and_alternatives
        next_steps = source.next_steps

    return {
        "summary_points": summary_pts,
        "what_this_means": what_means,
        "important_things_to_know": important,
        "next_steps": next_steps,
        "why_fallback": (
            f"Yeh chuna hua solution sabhi rules poore karte hue {obj_str} ka sabse behtar result deta hai."
            if lang == "hinglish"
            else ""
        ),
    }
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_CURRENCY_CONTEXT_RE = re.compile(r"(\$|usd|eur|inr|rs\.?|₹|€|£|dollar|rupee)", re.I)


def _strip_unwanted_currency(text: str, allow_currency: bool) -> str:
    if allow_currency or not text:
        return text
    return re.sub(r"\$(?=\d)", "", text)


def _format_num(val: Any) -> str:
    try:
        f = float(val)
        if f.is_integer():
            return str(int(f))
        return f"{f:.2f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return str(val)


def _extract_numeric_values(text_chunks: List[str]) -> List[float]:
    vals: List[float] = []
    for chunk in text_chunks:
        for match in _NUMBER_RE.findall(chunk or ""):
            try:
                vals.append(float(match))
            except ValueError:
                continue
    return vals


def _summarize_solution_for_prompt(
    problem_id: str,
    instance: Optional[Dict[str, Any]],
    solution: Any,
    objective_value: float,
    validation_details: Optional[Dict[str, Any]] = None,
) -> Any:
    """Builds a compact domain-grounded factual summary across all 10 problem families without mutating values."""
    details = validation_details or {}
    if not instance or not isinstance(instance, dict):
        return solution

    if problem_id == "knapsack" and isinstance(solution, list):
        items = instance.get("items", [])
        picked = []
        skipped = []
        total_weight = 0.0
        total_value = 0.0
        for idx, bit in enumerate(solution):
            if idx < len(items):
                item = items[idx]
                if bit:
                    picked.append(item)
                    total_weight += float(item.get("weight", 0))
                    total_value += float(item.get("value", 0))
                else:
                    skipped.append(item.get("name", f"Item {idx}"))
        return {
            "selected_items": picked[:30],
            "skipped_items": skipped[:20],
            "selected_count": len(picked),
            "total_items": len(items),
            "total_weight_used": round(total_weight, 4),
            "capacity": instance.get("capacity"),
            "total_value_achieved": round(total_value, 4),
        }

    if problem_id == "tsp" and isinstance(solution, list):
        cities = instance.get("cities", [])
        city_map = {c.get("id", i): c.get("name", f"City {i}") for i, c in enumerate(cities)}
        named_route = [city_map.get(cid, str(cid)) for cid in solution]
        start_name = named_route[0] if named_route else None
        if named_route:
            named_route.append(named_route[0])
        return {
            "visiting_order_indices": solution,
            "named_route_returning_to_start": named_route,
            "start_location": start_name,
            "returns_to_start": bool(named_route),
            "num_cities_visited": len(cities),
            "total_route_distance": round(float(objective_value), 4),
        }

    if problem_id == "graph_coloring" and isinstance(solution, dict):
        vertices = instance.get("vertices", [])
        v_labels = {str(v.get("id")): v.get("label") or f"Node {v.get('id')}" for v in vertices}
        color_groups: Dict[str, List[str]] = {}
        for k, col in solution.items():
            grp_key = f"Color/Slot {int(col) + 1 if isinstance(col, int) and col >= 0 else col}"
            color_groups.setdefault(grp_key, []).append(v_labels.get(str(k), str(k)))
        return {
            "colors_required": len(color_groups),
            "color_or_slot_groups": color_groups,
            "total_entities": len(vertices),
            "total_conflict_edges": len(instance.get("edges", [])),
            "conflict_free": bool(details.get("is_valid_coloring", True)),
        }

    if problem_id == "bin_packing" and isinstance(solution, list):
        items = instance.get("items", [])
        bins_named = []
        for b_idx, bin_items in enumerate(solution):
            resolved = [items[i] for i in bin_items if 0 <= i < len(items)]
            used = sum(float(it.get("size", 0)) for it in resolved)
            bins_named.append({
                "bin_number": b_idx + 1,
                "items": resolved,
                "used_capacity": round(used, 4),
            })
        return {
            "bins_required": len(bins_named),
            "bin_capacity": instance.get("bin_capacity"),
            "total_items": len(items),
            "bins": bins_named[:20],
        }

    if problem_id == "max_independent_set" and isinstance(solution, list):
        vertices = instance.get("vertices", [])
        selected_set = set(solution)
        v_labels = {v.get("id"): v.get("label") or f"Entity {v.get('id')}" for v in vertices}
        return {
            "selected_compatible_entities": [v_labels.get(vid, str(vid)) for vid in solution],
            "excluded_entities": [v_labels.get(v.get("id"), str(v.get("id"))) for v in vertices if v.get("id") not in selected_set][:20],
            "selected_count": len(selected_set),
            "total_entities": len(vertices),
            "total_conflicts": len(instance.get("edges", [])),
        }

    if problem_id == "min_vertex_cover" and isinstance(solution, list):
        vertices = instance.get("vertices", [])
        edges = instance.get("edges", [])
        v_labels = {v.get("id"): v.get("label") or f"Vertex {v.get('id')}" for v in vertices}
        covered_edges = [f"{v_labels.get(u, u)} - {v_labels.get(v, v)}" for u, v in edges[:30]]
        return {
            "selected_cover_vertices": [v_labels.get(vid, str(vid)) for vid in solution],
            "selected_count": len(set(solution)),
            "total_vertices": len(vertices),
            "connections_covered": covered_edges,
            "total_connections": len(edges),
        }

    if problem_id == "set_cover" and isinstance(solution, list):
        sets = instance.get("sets", [])
        picked_sets = []
        total_cost = 0.0
        covered_elems = set()
        for idx in solution:
            if 0 <= idx < len(sets):
                s = sets[idx]
                picked_sets.append({
                    "id": s.get("id", idx),
                    "name": s.get("name", f"Set {idx}"),
                    "cost": s.get("cost", 1.0),
                    "elements": s.get("elements", []),
                })
                total_cost += float(s.get("cost", 1.0))
                covered_elems.update(s.get("elements", []))
        universe = instance.get("universe", [])
        return {
            "selected_groups": picked_sets[:25],
            "selected_count": len(picked_sets),
            "total_available_groups": len(sets),
            "total_cost": round(total_cost, 4),
            "covered_elements_count": len(covered_elems & set(universe)),
            "universe_size": len(universe),
        }

    if problem_id == "sat_3sat" and isinstance(solution, dict):
        assign_list = [
            {"variable": k, "value": "True" if v else "False"}
            for k, v in sorted(solution.items(), key=lambda kv: int(kv[0]) if str(kv[0]).lstrip("-").isdigit() else str(kv[0]))
        ]
        clauses = instance.get("clauses", [])
        return {
            "all_conditions_satisfied": bool(details.get("is_satisfying_assignment", False)),
            "satisfied_clauses": details.get("satisfied_clauses", int(objective_value)),
            "total_clauses": len(clauses),
            "variable_assignments": assign_list[:30],
        }

    if problem_id == "job_shop" and isinstance(solution, list):
        jobs = {j.get("id", i): j.get("name", f"Job {j.get('id', i)}") for i, j in enumerate(instance.get("jobs", []))}
        by_machine: Dict[str, List[Dict[str, Any]]] = {}
        job_finish: Dict[str, float] = {}
        for op in sorted(solution, key=lambda x: (x.get("machine", 0), x.get("start_time", 0))):
            m_key = f"Machine {op.get('machine')}"
            j_name = jobs.get(op.get("job_id"), f"Job {op.get('job_id')}")
            by_machine.setdefault(m_key, []).append({
                "job": j_name,
                "operation": op.get("op_index"),
                "start": op.get("start_time"),
                "end": op.get("end_time"),
                "duration": op.get("duration"),
            })
            end_t = float(op.get("end_time", 0))
            if end_t > job_finish.get(j_name, 0.0):
                job_finish[j_name] = end_t
        return {
            "total_completion_time_makespan": round(float(objective_value), 4),
            "num_machines": instance.get("num_machines"),
            "num_jobs": len(instance.get("jobs", [])),
            "machine_schedules": by_machine,
            "job_completion_times": job_finish,
        }

    if problem_id == "facility_location" and isinstance(solution, list):
        facilities = instance.get("facilities", [])
        customers = instance.get("customers", [])
        open_set = {int(f) for f in solution if isinstance(f, int) and 0 <= int(f) < len(facilities)}
        tot, op_c, serv_c, assignments = get_total_fl_cost(open_set, facilities, customers)
        fac_to_custs: Dict[int, List[str]] = {f_idx: [] for f_idx in open_set}
        cust_allocs = []
        for c in customers:
            assigned_idx = assignments.get(c.get("id"))
            if assigned_idx is not None and 0 <= assigned_idx < len(facilities):
                c_name = c.get("name") or f"Customer {c.get('id')}"
                f_name = facilities[assigned_idx].get("name") or f"Facility {assigned_idx}"
                fac_to_custs.setdefault(assigned_idx, []).append(c_name)
                cust_allocs.append({"customer": c_name, "served_by": f_name})
        opened = [
            {
                "id": facilities[idx].get("id", idx),
                "name": facilities[idx].get("name") or f"Facility {idx}",
                "opening_cost": facilities[idx].get("opening_cost"),
                "customers_served": fac_to_custs.get(idx, []),
            }
            for idx in sorted(open_set)
        ]
        closed = [
            facilities[idx].get("name") or f"Facility {idx}"
            for idx in range(len(facilities))
            if idx not in open_set
        ]
        return {
            "opened_facilities": opened,
            "closed_facilities": closed,
            "opened_count": len(opened),
            "total_candidates": len(facilities),
            "customers_served_count": len(cust_allocs),
            "customer_allocations": cust_allocs[:30],
            "total_opening_cost": op_c,
            "total_service_cost": serv_c,
            "total_cost": tot,
        }

    return solution


def _build_default_key_metrics(
    problem_id: str,
    objective_value: float,
    is_feasible: bool,
    solution_summary: Any,
) -> List[ExplanationKeyMetric]:
    metrics: List[ExplanationKeyMetric] = []
    if isinstance(solution_summary, dict):
        if problem_id == "knapsack":
            metrics.append(ExplanationKeyMetric(label="Selected Items", value=f"{solution_summary.get('selected_count', 0)} of {solution_summary.get('total_items', 0)}"))
            metrics.append(ExplanationKeyMetric(label="Capacity Used", value=f"{_format_num(solution_summary.get('total_weight_used', 0))} / {_format_num(solution_summary.get('capacity', 0))}"))
            metrics.append(ExplanationKeyMetric(label="Total Value", value=_format_num(objective_value)))
        elif problem_id == "tsp":
            metrics.append(ExplanationKeyMetric(label="Stops Covered", value=f"{solution_summary.get('num_cities_visited', 0)} cities (round trip)"))
            metrics.append(ExplanationKeyMetric(label="Total Distance", value=_format_num(objective_value)))
        elif problem_id == "facility_location":
            metrics.append(ExplanationKeyMetric(label="Facilities Opened", value=f"{solution_summary.get('opened_count', 0)} of {solution_summary.get('total_candidates', 0)}"))
            metrics.append(ExplanationKeyMetric(label="Areas / Customers Served", value=str(solution_summary.get("customers_served_count", 0))))
            metrics.append(ExplanationKeyMetric(label="Total Cost (Opening + Service)", value=_format_num(objective_value)))
        elif problem_id == "graph_coloring":
            metrics.append(ExplanationKeyMetric(label="Colors / Slots Needed", value=str(solution_summary.get("colors_required", _format_num(objective_value)))))
            metrics.append(ExplanationKeyMetric(label="Entities Scheduled", value=str(solution_summary.get("total_entities", 0))))
        elif problem_id == "bin_packing":
            metrics.append(ExplanationKeyMetric(label="Bins Used", value=str(solution_summary.get("bins_required", _format_num(objective_value)))))
            metrics.append(ExplanationKeyMetric(label="Bin Capacity", value=_format_num(solution_summary.get("bin_capacity", 0))))
        elif problem_id == "set_cover":
            metrics.append(ExplanationKeyMetric(label="Groups Selected", value=f"{solution_summary.get('selected_count', 0)} of {solution_summary.get('total_available_groups', 0)}"))
            metrics.append(ExplanationKeyMetric(label="Elements Covered", value=f"{solution_summary.get('covered_elements_count', 0)} / {solution_summary.get('universe_size', 0)}"))
            metrics.append(ExplanationKeyMetric(label="Total Cost", value=_format_num(objective_value)))
        elif problem_id == "job_shop":
            metrics.append(ExplanationKeyMetric(label="Total Completion Time", value=_format_num(objective_value)))
            metrics.append(ExplanationKeyMetric(label="Jobs / Machines", value=f"{solution_summary.get('num_jobs', 0)} jobs, {solution_summary.get('num_machines', 0)} machines"))
        elif problem_id == "sat_3sat":
            metrics.append(ExplanationKeyMetric(label="Rules Satisfied", value=f"{solution_summary.get('satisfied_clauses', 0)} / {solution_summary.get('total_clauses', 0)}"))
        elif problem_id in {"max_independent_set", "min_vertex_cover"}:
            metrics.append(ExplanationKeyMetric(label="Selected Entities", value=str(solution_summary.get("selected_count", _format_num(objective_value)))))
    if not metrics:
        metrics.append(ExplanationKeyMetric(label="Objective Value", value=_format_num(objective_value)))
    metrics.append(ExplanationKeyMetric(label="Constraints Satisfied", value="Yes" if is_feasible else "No"))
    return metrics


def _as_str_list(raw: Any) -> List[str]:
    if not isinstance(raw, list):
        return []
    return [str(x).strip() for x in raw if str(x).strip()]


def _build_technical_details(
    *,
    experiment_id: str,
    problem_id: str,
    selected_algorithm_id: str,
    selected_algorithm_name: str,
    algorithm_type: str,
    time_complexity: str,
    space_complexity: str,
    objective_value: float,
    objective_type: str,
    is_feasible: bool,
    is_optimal_proven: bool,
    solution_quality_classification: str,
    approximation_guarantee: Optional[str],
    elapsed_ms: float,
) -> Dict[str, Any]:
    return {
        "experiment_id": experiment_id,
        "problem_id": problem_id,
        "selected_algorithm_id": selected_algorithm_id,
        "selected_algorithm_name": selected_algorithm_name,
        "algorithm_type": algorithm_type,
        "time_complexity": time_complexity,
        "space_complexity": space_complexity,
        "measured_elapsed_ms": round(elapsed_ms, 3),
        "objective_value": objective_value,
        "objective_type": objective_type,
        "is_feasible": is_feasible,
        "is_optimal_proven": is_optimal_proven,
        "solution_quality_classification": solution_quality_classification,
        "approximation_guarantee": approximation_guarantee,
    }


class ExplanationService:
    """
    Uses local Qwen3 4B (via llama.cpp) to translate verified Python optimization outputs
    into clear, human-centric explanations (Sections A-F) and grounded multilingual versions.
    Accepts strictly verified execution provenance retrieved by the backend — never trusts client claims.
    """

    def __init__(self, ai_client: Optional[LlamaCppClient] = None):
        self.client = ai_client or global_llama_cpp_client
        self._english_cache: Dict[str, ExplainGeneralSolutionResponse] = {}
        self._localized_cache: Dict[Tuple[str, str], ExplainGeneralSolutionResponse] = {}

    def get_cached_english(self, experiment_id: str) -> Optional[ExplainGeneralSolutionResponse]:
        return self._english_cache.get(experiment_id)

    def _store_cache(self, exp_id: str, language: str, resp: ExplainGeneralSolutionResponse) -> None:
        if not resp.explanation_available:
            return
        if language == "en":
            if len(self._english_cache) >= 200:
                oldest = next(iter(self._english_cache))
                del self._english_cache[oldest]
            self._english_cache[exp_id] = resp
        if len(self._localized_cache) >= 400:
            oldest_k = next(iter(self._localized_cache))
            del self._localized_cache[oldest_k]
        self._localized_cache[(exp_id, language)] = resp

    def _parse_explanation_output(
        self,
        ai_out: Dict[str, Any],
        *,
        experiment_id: str,
        language: ExplanationLanguage,
        translated_from: Optional[str],
        default_metrics: List[ExplanationKeyMetric],
        technical_details: Dict[str, Any],
        allow_currency: bool = True,
        fallback_sections: Optional[Dict[str, Any]] = None,
    ) -> ExplainGeneralSolutionResponse:
        if not isinstance(ai_out, dict):
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=language,
                translated_from=translated_from,
                translation_failed=bool(translated_from),
                error_message="AI model did not return a JSON object.",
            )

        # Support both full schema and ultra-fast 3-key compact schema (q, a, w)
        problem_question = _strip_unwanted_currency(
            str(ai_out.get("problem_question") or ai_out.get("q") or "").strip(),
            allow_currency,
        )
        your_answer = _strip_unwanted_currency(
            str(ai_out.get("your_answer") or ai_out.get("a") or ai_out.get("summary") or "").strip(),
            allow_currency,
        )
        if not your_answer:
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=language,
                translated_from=translated_from,
                translation_failed=bool(translated_from),
                error_message="AI model returned an empty explanation answer.",
            )

        rec_raw = ai_out.get("recommended_solution")
        rec_points: List[str] = []
        rec_metrics: List[ExplanationKeyMetric] = []
        if isinstance(rec_raw, dict):
            rec_points = [_strip_unwanted_currency(s, allow_currency) for s in _as_str_list(rec_raw.get("summary_points"))]
            raw_metrics = rec_raw.get("key_metrics")
            if isinstance(raw_metrics, list):
                for item in raw_metrics:
                    if isinstance(item, dict) and str(item.get("label", "")).strip():
                        rec_metrics.append(
                            ExplanationKeyMetric(
                                label=str(item["label"]).strip(),
                                value=_strip_unwanted_currency(str(item.get("value", "")).strip(), allow_currency),
                            )
                        )
        elif isinstance(rec_raw, str) and rec_raw.strip():
            rec_points = [rec_raw.strip()]

        legacy_breakdown = _as_str_list(ai_out.get("decision_breakdown"))
        if not rec_points:
            rec_points = legacy_breakdown
        if not rec_points and fallback_sections:
            rec_points = list(fallback_sections.get("summary_points") or [])
        if not rec_metrics:
            rec_metrics = _localize_key_metrics(default_metrics, language)

        why_this = str(ai_out.get("why_this_solution") or ai_out.get("w") or "").strip()
        if (
            language == "hinglish"
            and why_this
            and not _HINGLISH_MARKERS_RE.search(why_this)
            and fallback_sections
            and fallback_sections.get("why_fallback")
            and _HINGLISH_MARKERS_RE.search(your_answer or problem_question)
        ):
            why_this = str(fallback_sections["why_fallback"])
        what_means = str(ai_out.get("what_this_means") or ai_out.get("m") or "").strip()
        if not what_means and fallback_sections:
            what_means = str(fallback_sections.get("what_this_means") or "")
        important = _as_str_list(ai_out.get("important_things_to_know"))
        legacy_limits = _as_str_list(ai_out.get("limitations_and_alternatives"))
        if not important:
            important = legacy_limits
        if not important and fallback_sections:
            important = list(fallback_sections.get("important_things_to_know") or [])
        next_steps = _as_str_list(ai_out.get("next_steps"))
        if not next_steps and fallback_sections:
            next_steps = list(fallback_sections.get("next_steps") or [])
        complexity_note = str(ai_out.get("complexity_note") or "").strip()

        summary_legacy = str(ai_out.get("summary") or your_answer).strip()

        return ExplainGeneralSolutionResponse(
            experiment_id=experiment_id,
            provenance_verified=True,
            explanation_available=True,
            language=language,
            translated_from=translated_from,
            translation_failed=False,
            problem_question=problem_question,
            your_answer=your_answer,
            recommended_solution=RecommendedSolutionDetail(
                summary_points=rec_points,
                key_metrics=rec_metrics,
            ),
            why_this_solution=why_this,
            what_this_means=what_means,
            important_things_to_know=important,
            next_steps=next_steps,
            technical_details=technical_details,
            summary=summary_legacy,
            decision_breakdown=legacy_breakdown or rec_points,
            complexity_note=complexity_note,
            limitations_and_alternatives=legacy_limits or important,
        )

    def _validate_translation_integrity(
        self,
        source: ExplainGeneralSolutionResponse,
        translated: ExplainGeneralSolutionResponse,
        target_language: ExplanationLanguage,
        objective_value: float,
    ) -> Optional[str]:
        if not translated.explanation_available:
            return translated.error_message or "Translation returned unavailable."

        combined_text = " ".join([
            translated.your_answer,
            *translated.recommended_solution.summary_points,
            *[f"{m.label}: {m.value}" for m in translated.recommended_solution.key_metrics],
            translated.why_this_solution,
            translated.what_this_means,
            *translated.important_things_to_know,
            *translated.next_steps,
        ])

        if target_language in {"hi", "mr"} and not _DEVANAGARI_RE.search(combined_text):
            return f"Translation output for '{target_language}' did not contain expected Devanagari script."
        if target_language in {"hi", "mr"} and _OTHER_INDIC_RE.search(combined_text):
            return f"Translation output for '{target_language}' mixed in non-Devanagari script characters."
        if target_language == "hinglish":
            if _DEVANAGARI_RE.search(combined_text) or _OTHER_INDIC_RE.search(combined_text):
                return "Hinglish must be written in Roman/English letters instead of Devanagari script."
            if not _HINGLISH_MARKERS_RE.search(combined_text):
                return "Translation output for 'hinglish' remained plain English instead of conversational Hinglish."

        if source.why_this_solution and not translated.why_this_solution:
            return "Translation output omitted the 'Why This Solution' section."
        if source.what_this_means and not translated.what_this_means:
            return "Translation output omitted the 'What This Means in Real Life' section."
        if source.recommended_solution.summary_points and not translated.recommended_solution.summary_points:
            return "Translation output omitted the 'Recommended Solution' details."

        # Verify exact objective value is preserved in primary answer/solution sections if present in English
        primary_source_chunks = [
            source.your_answer,
            *source.recommended_solution.summary_points,
            *[m.value for m in source.recommended_solution.key_metrics],
        ]
        primary_trans_chunks = [
            translated.your_answer,
            *translated.recommended_solution.summary_points,
            *[m.value for m in translated.recommended_solution.key_metrics],
        ]
        source_nums = _extract_numeric_values(primary_source_chunks)
        obj_float = float(objective_value)
        if any(abs(n - obj_float) <= 1e-2 for n in source_nums):
            trans_nums = _extract_numeric_values(primary_trans_chunks)
            if not any(abs(n - obj_float) <= 1e-2 for n in trans_nums):
                return (
                    f"Translation altered or omitted verified objective value ({_format_num(objective_value)}). "
                    "Retaining verified English explanation."
                )

        return None

    async def translate_explanation(
        self,
        *,
        experiment_id: str,
        source_explanation: ExplainGeneralSolutionResponse,
        target_language: ExplanationLanguage,
        problem_id: str,
        objective_value: float,
        is_feasible: bool,
        is_optimal_proven: bool,
        solution_quality_classification: str,
        solution_summary: Any,
        technical_details: Dict[str, Any],
        problem_description: str = "",
    ) -> ExplainGeneralSolutionResponse:
        if target_language == "en":
            return source_explanation

        compact_in = {
            "q": (problem_description or "")[:140],
            "a": source_explanation.your_answer or source_explanation.summary,
            "w": source_explanation.why_this_solution,
        }
        sys_prompt = TRANSLATION_SYSTEM_PROMPTS.get(
            target_language, EXPLANATION_TRANSLATION_SYSTEM_PROMPT
        )
        user_prompt = json.dumps(compact_in, separators=(",", ":"), ensure_ascii=False)
        selected_alg_name = str(technical_details.get("selected_algorithm_name") or "")
        fallback_sections = _build_localized_domain_sections(
            lang=target_language,
            objective_value=objective_value,
            is_feasible=is_feasible,
            is_optimal_proven=is_optimal_proven,
            solution_quality_classification=solution_quality_classification,
            selected_algorithm_name=selected_alg_name,
            solution_summary=solution_summary,
            source=source_explanation,
        )

        try:
            ai_out = await self.client.chat_json(
                sys_prompt,
                user_prompt,
                temperature=0.15,
                max_tokens=340,
                repeat_penalty=1.15,
            )
            default_metrics = (
                source_explanation.recommended_solution.key_metrics
                or _build_default_key_metrics(
                    problem_id, objective_value, is_feasible, solution_summary
                )
            )
            allow_curr = bool(
                _CURRENCY_CONTEXT_RE.search(
                    " ".join([
                        source_explanation.your_answer,
                        *(m.value for m in source_explanation.recommended_solution.key_metrics),
                    ])
                )
            )
            parsed = self._parse_explanation_output(
                ai_out,
                experiment_id=experiment_id,
                language=target_language,
                translated_from="en",
                default_metrics=default_metrics,
                technical_details=technical_details,
                allow_currency=allow_curr,
                fallback_sections=fallback_sections,
            )
            if not parsed.complexity_note and source_explanation.complexity_note:
                parsed.complexity_note = source_explanation.complexity_note
            integrity_err = self._validate_translation_integrity(
                source_explanation, parsed, target_language, objective_value
            )
            if integrity_err:
                return ExplainGeneralSolutionResponse(
                    experiment_id=experiment_id,
                    provenance_verified=True,
                    explanation_available=False,
                    language=target_language,
                    translated_from="en",
                    translation_failed=True,
                    error_message=integrity_err,
                )
            self._store_cache(experiment_id, target_language, parsed)
            return parsed
        except AIServiceError as ex:
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=target_language,
                translated_from="en",
                translation_failed=True,
                error_message=f"Translation to {LANGUAGE_NAMES.get(target_language, target_language)} failed: {str(ex)}",
            )
        except Exception as ex:
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=target_language,
                translated_from="en",
                translation_failed=True,
                error_message=f"Translation error: {str(ex)}",
            )

    async def explain_verified_result(
        self,
        *,
        experiment_id: str,
        problem_description: str,
        problem_id: str,
        selected_algorithm_id: str,
        selected_algorithm_name: str,
        algorithm_type: str,
        time_complexity: str,
        space_complexity: str,
        solution: Any,
        objective_value: float,
        objective_type: str,
        is_feasible: bool,
        is_optimal_proven: bool,
        solution_quality_classification: str,
        approximation_guarantee: Optional[str],
        termination_reason: str,
        elapsed_ms: float,
        validation_details: Dict[str, Any],
        instance: Optional[Dict[str, Any]] = None,
        assumptions: Optional[List[str]] = None,
        explicit_facts: Optional[List[str]] = None,
        language: ExplanationLanguage = "en",
        source_explanation: Optional[ExplainGeneralSolutionResponse] = None,
        force_refresh: bool = False,
    ) -> ExplainGeneralSolutionResponse:
        solution_summary = _summarize_solution_for_prompt(
            problem_id, instance, solution, objective_value, validation_details
        )
        technical_details = _build_technical_details(
            experiment_id=experiment_id,
            problem_id=problem_id,
            selected_algorithm_id=selected_algorithm_id,
            selected_algorithm_name=selected_algorithm_name,
            algorithm_type=algorithm_type,
            time_complexity=time_complexity,
            space_complexity=space_complexity,
            objective_value=objective_value,
            objective_type=objective_type,
            is_feasible=is_feasible,
            is_optimal_proven=is_optimal_proven,
            solution_quality_classification=solution_quality_classification,
            approximation_guarantee=approximation_guarantee,
            elapsed_ms=elapsed_ms,
        )

        # If requesting a non-English language and not forcing regeneration, reuse/translate canonical English explanation
        if language != "en" and not force_refresh:
            cached_localized = self._localized_cache.get((experiment_id, language))
            if cached_localized and cached_localized.explanation_available:
                return cached_localized

            canonical_en = self._english_cache.get(experiment_id)
            if canonical_en is None and source_explanation and source_explanation.explanation_available:
                if source_explanation.language == "en" and (
                    not source_explanation.experiment_id or source_explanation.experiment_id == experiment_id
                ):
                    canonical_en = source_explanation
                    self._store_cache(experiment_id, "en", canonical_en)

            if canonical_en is not None and canonical_en.explanation_available:
                return await self.translate_explanation(
                    experiment_id=experiment_id,
                    source_explanation=canonical_en,
                    target_language=language,
                    problem_id=problem_id,
                    objective_value=objective_value,
                    is_feasible=is_feasible,
                    is_optimal_proven=is_optimal_proven,
                    solution_quality_classification=solution_quality_classification,
                    solution_summary=solution_summary,
                    technical_details=technical_details,
                    problem_description=problem_description,
                )

        factual_payload = {
            "experiment_id": experiment_id,
            "problem_id": problem_id,
            "original_problem_description": problem_description,
            "explicit_facts": explicit_facts or [],
            "assumptions": assumptions or [],
            "selected_algorithm": {
                "id": selected_algorithm_id,
                "name": selected_algorithm_name,
                "type": algorithm_type,
                "time_complexity": time_complexity,
                "space_complexity": space_complexity,
            },
            "execution_outcome": {
                "objective_type": objective_type,
                "objective_value": objective_value,
                "is_feasible": is_feasible,
                "is_optimal_proven": is_optimal_proven,
                "solution_quality_classification": solution_quality_classification,
                "approximation_guarantee": approximation_guarantee,
                "termination_reason": termination_reason,
                "measured_elapsed_ms": round(elapsed_ms, 3),
                "validation_details": validation_details,
                "domain_solution_summary": solution_summary,
            },
        }

        lang_directive = ""
        if language != "en":
            lang_directive = (
                f"\nWrite ALL explanatory text (your_answer, summary_points, key_metrics labels, "
                f"why_this_solution, what_this_means, important_things_to_know, next_steps, complexity_note) "
                f"in {LANGUAGE_NAMES.get(language, language)} while preserving all exact numbers and identifiers."
            )

        user_prompt = (
            "Answer the user's original problem concisely in compact single-line JSON using this verified result. "
            "Preserve exact numbers, do not start your_answer with an algorithm name, and reflect exact "
            f"solution_quality_classification ('{solution_quality_classification}')."
            f"{lang_directive}\n\n"
            f"{json.dumps(factual_payload, default=str)}"
        )

        default_metrics = _build_default_key_metrics(
            problem_id, objective_value, is_feasible, solution_summary
        )

        try:
            ai_out = await self.client.chat_json(
                EXPLANATION_SYSTEM_PROMPT,
                user_prompt,
                max_tokens=450,
            )
            allow_curr = bool(_CURRENCY_CONTEXT_RE.search(problem_description or ""))
            resp = self._parse_explanation_output(
                ai_out,
                experiment_id=experiment_id,
                language=language,
                translated_from=None,
                default_metrics=default_metrics,
                technical_details=technical_details,
                allow_currency=allow_curr,
            )
            if resp.explanation_available and language in {"hi", "mr"}:
                combined = " ".join([resp.your_answer, resp.why_this_solution, resp.what_this_means])
                if not _DEVANAGARI_RE.search(combined):
                    return ExplainGeneralSolutionResponse(
                        experiment_id=experiment_id,
                        provenance_verified=True,
                        explanation_available=False,
                        language=language,
                        translation_failed=True,
                        error_message=f"Generated output for '{language}' did not use expected Devanagari script.",
                    )
            if resp.explanation_available:
                self._store_cache(experiment_id, language, resp)
            return resp
        except AIServiceError as ex:
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=language,
                error_message=str(ex),
            )
        except Exception as ex:
            return ExplainGeneralSolutionResponse(
                experiment_id=experiment_id,
                provenance_verified=True,
                explanation_available=False,
                language=language,
                error_message=f"Explanation generation error: {str(ex)}",
            )


global_explanation_service = ExplanationService()
