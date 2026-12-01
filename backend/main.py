import sys
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.persistence.database import init_db
from backend.problems import global_registry
from backend.api.routes_problems import router as problems_router
from backend.api.routes_experiments import router as experiments_router, experiment_websocket_endpoint
from backend.api.routes_benchmarks import router as benchmarks_router
from backend.api.routes_adaptive import router as adaptive_router
from backend.api.routes_history import router as history_router
from backend.api.routes_complexity import router as complexity_router
from backend.api.routes_general_solver import router as general_solver_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite database schema
    init_db()
    print("OptiForge Database and Problem Registry initialized successfully.")
    yield

app = FastAPI(
    title="OptiForge — Hybrid AI + DAA General Problem Solver API",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(problems_router)
app.include_router(experiments_router)
app.include_router(benchmarks_router)
app.include_router(adaptive_router)
app.include_router(history_router)
app.include_router(complexity_router)
app.include_router(general_solver_router)

# Mount direct WebSocket route matching Vite frontend proxy configuration
app.websocket("/ws/experiments/ws/{experiment_id}")(experiment_websocket_endpoint)

@app.get("/api/health")
def health_check():
    problems = global_registry.list_problems()
    return {
        "status": "healthy",
        "service": "OptiForge Optimization Backend",
        "python_version": sys.version,
        "problems_loaded": len(problems),
        "problem_ids": [p.problem_id for p in problems]
    }

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
