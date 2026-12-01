import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["problems_loaded"] == 10

def test_api_problems_list():
    res = client.get("/api/problems")
    assert res.status_code == 200
    problems = res.json()
    assert len(problems) == 10

def test_api_problem_metadata():
    res = client.get("/api/problems/knapsack/metadata")
    assert res.status_code == 200
    data = res.json()
    assert data["problem_id"] == "knapsack"
    assert "default_instance" in data
    assert len(data["compatible_algorithms"]) >= 3

def test_api_generate_and_validate():
    # Generate TSP instance
    gen_res = client.post("/api/instances/generate", json={
        "problem_id": "tsp",
        "params": {"num_cities": 8},
        "seed": 42
    })
    assert gen_res.status_code == 200
    inst = gen_res.json()["instance"]
    assert len(inst["cities"]) == 8

    # Validate solution
    valid_res = client.post("/api/solutions/validate", json={
        "problem_id": "tsp",
        "instance": inst,
        "solution": list(range(8))
    })
    assert valid_res.status_code == 200
    assert valid_res.json()["is_feasible"] is True

def test_api_adaptive_predict():
    res = client.post("/api/adaptive/predict", json={
        "problem_id": "tsp",
        "instance": {
            "cities": [{"id": i, "x": i*10, "y": i*10} for i in range(10)]
        }
    })
    assert res.status_code == 200
    data = res.json()
    assert data["problem_id"] == "tsp"
    assert data["confidence"] > 0.0

def test_api_benchmarks():
    res = client.post("/api/benchmarks", json={
        "problem_id": "knapsack",
        "algorithm_ids": ["knapsack_dp", "knapsack_greedy"],
        "instance": {
            "capacity": 30,
            "items": [
                {"id": 0, "weight": 10, "value": 60},
                {"id": 1, "weight": 20, "value": 100},
                {"id": 2, "weight": 15, "value": 70}
            ]
        },
        "trials": 2,
        "seed": 42
    })
    assert res.status_code == 200
    data = res.json()
    assert "id" in data
    assert len(data["results"]) == 2
    bench_id = data["id"]

    # Test benchmark retrieval
    get_res = client.get(f"/api/benchmarks/{bench_id}")
    assert get_res.status_code == 200

    # Test list benchmarks
    list_res = client.get("/api/benchmarks")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Test CSV export
    csv_res = client.get(f"/api/benchmarks/{bench_id}/export/csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Algorithm ID" in csv_res.text

    # Test Markdown export
    md_res = client.get(f"/api/benchmarks/{bench_id}/export/markdown")
    assert md_res.status_code == 200
    assert "text/markdown" in md_res.headers["content-type"]
    assert "# OptiForge Research Report" in md_res.text
