import sqlite3
import json
import os
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "optiforge.db")

def init_db(db_path: str = DB_PATH):
    """Initializes the SQLite schema for OptiForge experiment history."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS experiments (
        id TEXT PRIMARY KEY,
        problem_id TEXT NOT NULL,
        algorithm_id TEXT NOT NULL,
        status TEXT NOT NULL,
        seed INTEGER,
        instance_json TEXT NOT NULL,
        solution_json TEXT,
        best_objective REAL,
        feasibility INTEGER NOT NULL DEFAULT 1,
        is_optimal INTEGER NOT NULL DEFAULT 0,
        elapsed_ms REAL DEFAULT 0.0,
        step_count INTEGER DEFAULT 0,
        metrics_json TEXT,
        logs_json TEXT,
        created_at TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS benchmarks (
        id TEXT PRIMARY KEY,
        problem_id TEXT NOT NULL,
        instance_json TEXT NOT NULL,
        algorithms_json TEXT NOT NULL,
        results_json TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()

# Auto-initialize database schema on import
init_db()

def save_experiment(experiment: Dict[str, Any], db_path: str = DB_PATH):
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO experiments (
            id, problem_id, algorithm_id, status, seed, instance_json, solution_json,
            best_objective, feasibility, is_optimal, elapsed_ms, step_count,
            metrics_json, logs_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        experiment["id"],
        experiment["problem_id"],
        experiment["algorithm_id"],
        experiment.get("status", "COMPLETED"),
        experiment.get("seed"),
        json.dumps(experiment.get("instance", {})),
        json.dumps(experiment.get("best_solution")),
        experiment.get("best_objective"),
        1 if experiment.get("feasibility", True) else 0,
        1 if experiment.get("is_optimal", False) else 0,
        experiment.get("elapsed_ms", 0.0),
        experiment.get("step_count", 0),
        json.dumps(experiment.get("metrics", {})),
        json.dumps(experiment.get("logs", [])),
        experiment.get("created_at", datetime.now(timezone.utc).isoformat())
    ))
    conn.commit()
    conn.close()

def get_experiment(experiment_id: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "problem_id": row[1],
        "algorithm_id": row[2],
        "status": row[3],
        "seed": row[4],
        "instance": json.loads(row[5]),
        "best_solution": json.loads(row[6]) if row[6] else None,
        "best_objective": row[7],
        "feasibility": bool(row[8]),
        "is_optimal": bool(row[9]),
        "elapsed_ms": row[10],
        "step_count": row[11],
        "metrics": json.loads(row[12]) if row[12] else {},
        "logs": json.loads(row[13]) if row[13] else [],
        "created_at": row[14],
    }

def list_experiments(problem_id: Optional[str] = None, limit: int = 50, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    if problem_id:
        cursor.execute("SELECT id, problem_id, algorithm_id, status, best_objective, elapsed_ms, feasibility, is_optimal, created_at FROM experiments WHERE problem_id = ? ORDER BY created_at DESC LIMIT ?", (problem_id, limit))
    else:
        cursor.execute("SELECT id, problem_id, algorithm_id, status, best_objective, elapsed_ms, feasibility, is_optimal, created_at FROM experiments ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{
        "id": r[0],
        "problem_id": r[1],
        "algorithm_id": r[2],
        "status": r[3],
        "best_objective": r[4],
        "elapsed_ms": r[5],
        "feasibility": bool(r[6]),
        "is_optimal": bool(r[7]),
        "created_at": r[8]
    } for r in rows]

def save_benchmark(benchmark: Dict[str, Any], db_path: str = DB_PATH):
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO benchmarks (
            id, problem_id, instance_json, algorithms_json, results_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
    """, (
        benchmark["id"],
        benchmark["problem_id"],
        json.dumps(benchmark["instance"]),
        json.dumps(benchmark["algorithms"]),
        json.dumps(benchmark["results"]),
        benchmark.get("created_at", datetime.now(timezone.utc).isoformat())
    ))
    conn.commit()
    conn.close()

def get_benchmark(benchmark_id: str, db_path: str = DB_PATH) -> Optional[Dict[str, Any]]:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM benchmarks WHERE id = ?", (benchmark_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "problem_id": row[1],
        "instance": json.loads(row[2]),
        "algorithms": json.loads(row[3]),
        "results": json.loads(row[4]),
        "created_at": row[5]
    }

def list_benchmarks(problem_id: Optional[str] = None, limit: int = 50, db_path: str = DB_PATH) -> List[Dict[str, Any]]:
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    if problem_id:
        cursor.execute("SELECT id, problem_id, created_at FROM benchmarks WHERE problem_id = ? ORDER BY created_at DESC LIMIT ?", (problem_id, limit))
    else:
        cursor.execute("SELECT id, problem_id, created_at FROM benchmarks ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{
        "id": r[0],
        "problem_id": r[1],
        "created_at": r[2]
    } for r in rows]

