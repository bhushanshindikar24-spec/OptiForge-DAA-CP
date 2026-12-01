from collections import Counter
from datetime import datetime, timezone
import os
import pickle
import statistics
import time
from typing import Any, Dict, List
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score

from backend.core.base_problem import ProblemAdapter
from backend.problems import global_registry

MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")


class AdaptiveDatasetGenerator:
    """
    Generates genuine empirical datasets by running real algorithms on reproducible synthetic instances.
    Uses repeated perf_counter timings across disjoint seeds and records feasibility and verified objective outcomes.
    """

    @staticmethod
    def get_instance_configs(problem_id: str) -> List[Dict[str, Any]]:
        """Provides parameter variations spanning exact, intermediate, and heuristic regimes."""
        if problem_id == "knapsack":
            return [
                {"num_items": 8, "max_weight": 25, "correlation": "uncorrelated"},
                {"num_items": 10, "max_weight": 30, "correlation": "weakly"},
                {"num_items": 12, "max_weight": 20, "correlation": "strongly"},
                {"num_items": 14, "max_weight": 15, "correlation": "strongly"},
                {"num_items": 16, "max_weight": 40, "correlation": "uncorrelated"},
                {"num_items": 18, "max_weight": 12, "correlation": "strongly"},
                {"num_items": 20, "max_weight": 20, "correlation": "strongly"},
                {"num_items": 22, "max_weight": 50, "correlation": "uncorrelated"},
                {"num_items": 24, "max_weight": 15, "correlation": "strongly"},
                {"num_items": 28, "max_weight": 80, "correlation": "uncorrelated"},
                {"num_items": 30, "max_weight": 12, "correlation": "strongly"},
                {"num_items": 35, "max_weight": 300, "correlation": "strongly"},
                {"num_items": 45, "max_weight": 500, "correlation": "strongly"},
                {"num_items": 50, "max_weight": 800, "correlation": "uncorrelated"},
            ]
        elif problem_id == "tsp":
            return [
                {"num_cities": 4, "layout": "uniform"},
                {"num_cities": 6, "layout": "circular"},
                {"num_cities": 8, "layout": "clustered"},
                {"num_cities": 10, "layout": "uniform"},
                {"num_cities": 12, "layout": "circular"},
                {"num_cities": 14, "layout": "clustered"},
                {"num_cities": 16, "layout": "uniform"},
                {"num_cities": 20, "layout": "clustered"},
                {"num_cities": 25, "layout": "circular"},
                {"num_cities": 35, "layout": "uniform"},
            ]
        elif problem_id == "graph_coloring":
            return [
                {"num_vertices": 6, "density": 0.25, "topology": "bipartite"},
                {"num_vertices": 8, "density": 0.45, "topology": "cycle"},
                {"num_vertices": 10, "density": 0.55, "topology": "wheel"},
                {"num_vertices": 10, "density": 0.65, "topology": "random"},
                {"num_vertices": 12, "density": 0.40, "topology": "random"},
                {"num_vertices": 16, "density": 0.30, "topology": "bipartite"},
                {"num_vertices": 18, "density": 0.60, "topology": "random"},
                {"num_vertices": 24, "density": 0.45, "topology": "random"},
            ]
        elif problem_id == "bin_packing":
            return [
                {"num_items": 8, "bin_capacity": 100, "distribution": "small"},
                {"num_items": 10, "bin_capacity": 100, "distribution": "uniform"},
                {"num_items": 12, "bin_capacity": 100, "distribution": "heavy"},
                {"num_items": 16, "bin_capacity": 100, "distribution": "uniform"},
                {"num_items": 20, "bin_capacity": 100, "distribution": "small"},
                {"num_items": 25, "bin_capacity": 100, "distribution": "heavy"},
                {"num_items": 30, "bin_capacity": 100, "distribution": "uniform"},
            ]
        elif problem_id == "max_independent_set":
            return [
                {"num_vertices": 6, "density": 0.2},
                {"num_vertices": 8, "density": 0.35},
                {"num_vertices": 10, "density": 0.45},
                {"num_vertices": 12, "density": 0.25},
                {"num_vertices": 16, "density": 0.30},
                {"num_vertices": 22, "density": 0.20},
                {"num_vertices": 28, "density": 0.20},
                {"num_vertices": 32, "density": 0.15},
            ]
        elif problem_id == "min_vertex_cover":
            return [
                {"num_vertices": 6, "density": 0.2},
                {"num_vertices": 8, "density": 0.35},
                {"num_vertices": 10, "density": 0.50},
                {"num_vertices": 12, "density": 0.30},
                {"num_vertices": 15, "density": 0.45},
                {"num_vertices": 18, "density": 0.30},
                {"num_vertices": 22, "density": 0.40},
                {"num_vertices": 26, "density": 0.35},
            ]
        elif problem_id == "set_cover":
            return [
                {"universe_size": 8, "num_sets": 5, "density": 0.3, "weighted": False},
                {"universe_size": 10, "num_sets": 6, "density": 0.35, "weighted": True},
                {"universe_size": 12, "num_sets": 8, "density": 0.4, "weighted": True},
                {"universe_size": 14, "num_sets": 10, "density": 0.3, "weighted": False},
                {"universe_size": 18, "num_sets": 14, "density": 0.3, "weighted": True},
                {"universe_size": 24, "num_sets": 18, "density": 0.25, "weighted": True},
            ]
        elif problem_id == "sat_3sat":
            return [
                {"num_variables": 5, "ratio": 3.0},
                {"num_variables": 8, "ratio": 4.26},
                {"num_variables": 10, "ratio": 3.5},
                {"num_variables": 12, "ratio": 4.26},
                {"num_variables": 16, "ratio": 4.26},
                {"num_variables": 22, "ratio": 2.8},
                {"num_variables": 26, "ratio": 3.2},
                {"num_variables": 30, "ratio": 3.6},
            ]
        elif problem_id == "job_shop":
            return [
                {"num_jobs": 2, "num_machines": 2},
                {"num_jobs": 3, "num_machines": 2},
                {"num_jobs": 3, "num_machines": 3},
                {"num_jobs": 4, "num_machines": 3},
                {"num_jobs": 5, "num_machines": 3},
                {"num_jobs": 6, "num_machines": 4},
                {"num_jobs": 8, "num_machines": 4},
            ]
        elif problem_id == "facility_location":
            return [
                {"num_facilities": 3, "num_customers": 6},
                {"num_facilities": 4, "num_customers": 8},
                {"num_facilities": 5, "num_customers": 10},
                {"num_facilities": 6, "num_customers": 12},
                {"num_facilities": 8, "num_customers": 16},
                {"num_facilities": 10, "num_customers": 20},
                {"num_facilities": 12, "num_customers": 25},
            ]
        return [{"scale": 10}]

    @staticmethod
    def _is_eligible_for_training(problem_id: str, alg_id: str, instance: Dict[str, Any]) -> bool:
        """Respects hard exponential/memory safety preconditions during dataset generation."""
        if problem_id == "knapsack" and alg_id == "knapsack_dp":
            return len(instance.get("items", [])) * int(instance.get("capacity", 0)) <= 250_000
        if problem_id == "tsp" and alg_id == "tsp_held_karp":
            return len(instance.get("cities", [])) <= 18
        if problem_id == "graph_coloring" and alg_id == "coloring_backtracking":
            return len(instance.get("vertices", [])) <= 22
        return True

    @classmethod
    def generate_problem_dataset(
        cls,
        problem: ProblemAdapter,
        seeds: List[int],
    ) -> List[Dict[str, Any]]:
        """
        Generates empirical data samples across parameter configurations and disjoint seeds.
        Runs eligible algorithms (median perf_counter over up to 3 repeats for fast runs) to label
        winning strategies deterministically from verified feasibility, objective, exactness, and latency.
        """
        pid = problem.problem_id
        configs = cls.get_instance_configs(pid)
        algorithms = global_registry.list_algorithms(pid)
        dataset: List[Dict[str, Any]] = []

        for seed in seeds:
            for cfg_idx, cfg in enumerate(configs):
                instance = problem.generate_instance(cfg, seed=seed)
                is_valid, _ = problem.validate_instance(instance)
                if not is_valid:
                    continue

                features = problem.extract_features(instance)
                alg_outcomes: Dict[str, Dict[str, Any]] = {}

                for alg in algorithms:
                    if not cls._is_eligible_for_training(pid, alg.algorithm_id, instance):
                        continue
                    times: List[float] = []
                    res = None
                    is_feas = False
                    verified_obj = float("inf") if problem.objective_type == "minimize" else -float("inf")
                    try:
                        for rep in range(3):
                            t0 = time.perf_counter()
                            r = alg.solve(instance, max_steps=600, time_limit_sec=0.5, seed=seed)
                            dt = (time.perf_counter() - t0) * 1000.0
                            times.append(dt)
                            if rep == 0:
                                res = r
                                is_feas, _, _ = problem.validate_solution(instance, r.best_solution)
                                if is_feas:
                                    verified_obj = problem.compute_objective(instance, r.best_solution)
                            if dt > 12.0:
                                break
                        alg_outcomes[alg.algorithm_id] = {
                            "feasibility": is_feas,
                            "objective": float(verified_obj),
                            "runtime_ms": float(statistics.median(times)),
                            "is_optimal": bool(getattr(res, "is_optimal", False)) and is_feas,
                        }
                    except Exception as e:
                        alg_outcomes[alg.algorithm_id] = {
                            "feasibility": False,
                            "objective": float("inf") if problem.objective_type == "minimize" else -float("inf"),
                            "runtime_ms": float(statistics.median(times)) if times else 0.0,
                            "is_optimal": False,
                            "error": str(e),
                        }

                # Determine winning algorithm cleanly without artificial labels:
                # 1. Feasible strictly beats infeasible.
                # 2. Better verified objective strictly wins (> 1e-4 gap).
                # 3. For equal objective: fast proven-exact wins within 25 ms; else lowest median runtime.
                candidates = [(aid, out) for aid, out in alg_outcomes.items() if out["feasibility"]]
                if not candidates:
                    best_alg = algorithms[-1].algorithm_id
                else:
                    if problem.objective_type == "minimize":
                        best_obj = min(out["objective"] for _, out in candidates)
                        tied = [(aid, out) for aid, out in candidates if out["objective"] <= best_obj + 1e-4]
                    else:
                        best_obj = max(out["objective"] for _, out in candidates)
                        tied = [(aid, out) for aid, out in candidates if out["objective"] >= best_obj - 1e-4]

                    fast_optimal = [(aid, out) for aid, out in tied if out["is_optimal"] and out["runtime_ms"] <= 25.0]
                    pool = fast_optimal if fast_optimal else tied
                    best_alg = min(pool, key=lambda x: x[1]["runtime_ms"])[0]

                dataset.append({
                    "seed": seed,
                    "config_index": cfg_idx,
                    "features": features,
                    "outcomes": alg_outcomes,
                    "winner": best_alg,
                })

        return dataset


class ModelTrainer:
    """
    Trains, tunes (via validation split), cross-validates, and evaluates Random Forest
    algorithm-selection models on disjoint train/validation/test seed partitions.
    """

    @classmethod
    def train_and_evaluate_all(cls, save_to_disk: bool = True) -> Dict[str, Any]:
        os.makedirs(MODELS_DIR, exist_ok=True)
        results: Dict[str, Any] = {}

        # Strictly disjoint seed splits preventing instance leakage across partitions
        train_seeds = list(range(101, 113))  # 12 seeds
        val_seeds = list(range(201, 206))    # 5 seeds (hyperparameter tuning)
        test_seeds = list(range(301, 309))   # 8 seeds (held-out final evaluation)

        for problem in global_registry.list_problems():
            pid = problem.problem_id
            print(f"Generating empirical dataset for '{pid}'...")

            train_data = AdaptiveDatasetGenerator.generate_problem_dataset(problem, train_seeds)
            val_data = AdaptiveDatasetGenerator.generate_problem_dataset(problem, val_seeds)
            test_data = AdaptiveDatasetGenerator.generate_problem_dataset(problem, test_seeds)

            if not train_data or not test_data:
                continue

            feature_keys = sorted(list(train_data[0]["features"].keys()))
            X_train = np.array([[d["features"].get(k, 0.0) for k in feature_keys] for d in train_data], dtype=float)
            y_train = np.array([d["winner"] for d in train_data])

            X_val = np.array([[d["features"].get(k, 0.0) for k in feature_keys] for d in val_data], dtype=float)
            y_val = np.array([d["winner"] for d in val_data])

            X_test = np.array([[d["features"].get(k, 0.0) for k in feature_keys] for d in test_data], dtype=float)
            y_test = np.array([d["winner"] for d in test_data])

            classes_in_train = sorted(list(set(y_train)))
            compatible_algs = [a.algorithm_id for a in global_registry.list_algorithms(pid)]
            majority_class = Counter(y_train).most_common(1)[0][0]

            if len(classes_in_train) > 1:
                best_cfg = {"class_weight": None, "max_depth": 6, "min_samples_leaf": 1, "n_estimators": 80}
                best_val_score = -1.0
                rf = None

                # Tune genuinely on validation set (never touching held-out test set)
                for cw in [None, "balanced", "balanced_subsample"]:
                    for md in [4, 6, 8, None]:
                        for msl in [1, 2]:
                            cand_rf = RandomForestClassifier(
                                n_estimators=80,
                                max_depth=md,
                                min_samples_leaf=msl,
                                class_weight=cw,
                                random_state=42,
                            )
                            cand_rf.fit(X_train, y_train)
                            v_preds = cand_rf.predict(X_val)
                            v_acc = accuracy_score(y_val, v_preds)
                            _, _, v_mf1, _ = precision_recall_fscore_support(
                                y_val, v_preds, average="macro", zero_division=0
                            )
                            combo = 0.6 * v_acc + 0.4 * v_mf1
                            if combo > best_val_score:
                                best_val_score = combo
                                best_cfg = {
                                    "class_weight": cw,
                                    "max_depth": md,
                                    "min_samples_leaf": msl,
                                    "n_estimators": 80,
                                }
                                rf = cand_rf

                # Held-out test evaluation
                preds = rf.predict(X_test)
                acc = float(accuracy_score(y_test, preds))
                p_mac, r_mac, f1_mac, _ = precision_recall_fscore_support(
                    y_test, preds, average="macro", zero_division=0
                )
                p_wt, r_wt, f1_wt, _ = precision_recall_fscore_support(
                    y_test, preds, average="weighted", zero_division=0
                )
                cm_labels = sorted(list(set(y_test) | set(preds) | set(rf.classes_)))
                cm = confusion_matrix(y_test, preds, labels=cm_labels).tolist()
                per_class = classification_report(
                    y_test, preds, labels=cm_labels, output_dict=True, zero_division=0
                )
                importances = {k: float(imp) for k, imp in zip(feature_keys, rf.feature_importances_)}

                # Stratified K-Fold CV across train+val only
                X_tv = np.vstack([X_train, X_val])
                y_tv = np.concatenate([y_train, y_val])
                min_cls_count = min(Counter(y_tv).values())
                cv_acc_mean, cv_acc_std, cv_f1_mean = None, None, None
                if min_cls_count >= 2:
                    n_splits = min(5, min_cls_count)
                    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
                    cv_model = RandomForestClassifier(random_state=42, **best_cfg)
                    cv_accs = cross_val_score(cv_model, X_tv, y_tv, cv=skf, scoring="accuracy")
                    cv_f1s = cross_val_score(cv_model, X_tv, y_tv, cv=skf, scoring="f1_macro")
                    cv_acc_mean = round(float(cv_accs.mean()), 4)
                    cv_acc_std = round(float(cv_accs.std()), 4)
                    cv_f1_mean = round(float(cv_f1s.mean()), 4)
            else:
                # Single-class regime: store None cleanly so selector uses analytical fallback
                rf = None
                best_cfg = {}
                preds = np.array([classes_in_train[0]] * len(y_test))
                acc = float(accuracy_score(y_test, preds))
                p_mac, r_mac, f1_mac, _ = precision_recall_fscore_support(
                    y_test, preds, average="macro", zero_division=0
                )
                p_wt, r_wt, f1_wt, _ = precision_recall_fscore_support(
                    y_test, preds, average="weighted", zero_division=0
                )
                cm_labels = sorted(list(set(y_test) | set(classes_in_train)))
                cm = confusion_matrix(y_test, preds, labels=cm_labels).tolist()
                per_class = classification_report(
                    y_test, preds, labels=cm_labels, output_dict=True, zero_division=0
                )
                importances = {}
                cv_acc_mean, cv_acc_std, cv_f1_mean = None, None, None

            always_greedy = compatible_algs[-1]
            always_exact = compatible_algs[0]
            greedy_acc = float(np.mean([y == always_greedy for y in y_test]))
            exact_acc = float(np.mean([y == always_exact for y in y_test]))
            majority_acc = float(np.mean([y == majority_class for y in y_test]))

            model_record = {
                "problem_id": pid,
                "model_version": "2.1.0",
                "trained_at": datetime.now(timezone.utc).isoformat(),
                "feature_keys": feature_keys,
                "classes": list(rf.classes_) if rf else classes_in_train,
                "hyperparameters": best_cfg,
                "train_samples": int(len(X_train)),
                "val_samples": int(len(X_val)),
                "test_samples": int(len(X_test)),
                "train_distribution": dict(Counter(y_train)),
                "test_distribution": dict(Counter(y_test)),
                "test_accuracy": round(acc, 4),
                "macro_precision": round(float(p_mac), 4),
                "macro_recall": round(float(r_mac), 4),
                "macro_f1": round(float(f1_mac), 4),
                "weighted_precision": round(float(p_wt), 4),
                "weighted_recall": round(float(r_wt), 4),
                "weighted_f1": round(float(f1_wt), 4),
                "confusion_labels": cm_labels,
                "confusion_matrix": cm,
                "per_class_metrics": per_class,
                "cv_accuracy_mean": cv_acc_mean,
                "cv_accuracy_std": cv_acc_std,
                "cv_macro_f1_mean": cv_f1_mean,
                "feature_importances": importances,
                "baseline_comparison": {
                    "learned_model_accuracy": round(acc, 4),
                    "always_greedy_accuracy": round(greedy_acc, 4),
                    "always_exact_accuracy": round(exact_acc, 4),
                    "majority_class_accuracy": round(majority_acc, 4),
                },
                "classifier": rf,
            }

            if save_to_disk:
                model_file = os.path.join(MODELS_DIR, f"{pid}_model.pkl")
                with open(model_file, "wb") as f:
                    pickle.dump(model_record, f)

            results[pid] = {
                "test_accuracy": model_record["test_accuracy"],
                "macro_f1": model_record["macro_f1"],
                "weighted_f1": model_record["weighted_f1"],
                "cv_accuracy_mean": cv_acc_mean,
                "train_samples": len(X_train),
                "val_samples": len(X_val),
                "test_samples": len(X_test),
                "train_distribution": model_record["train_distribution"],
                "test_distribution": model_record["test_distribution"],
                "confusion_labels": cm_labels,
                "confusion_matrix": cm,
                "per_class_metrics": per_class,
                "baselines": model_record["baseline_comparison"],
                "has_model": rf is not None,
            }

        return results
