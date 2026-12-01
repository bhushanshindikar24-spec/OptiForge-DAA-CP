# OptiForge – Hybrid AI + DAA General Problem Solver (`llama.cpp` Edition)

**OptiForge** combines the Design & Analysis of Algorithms (DAA) research platform with a **local Hybrid AI + DAA General Problem Solver**. Users describe real-world optimization problems in plain language, have them structured and validated by local **Qwen3 4B** served via **`llama.cpp` (`llama-server`)**, mapped to exact mathematical adapters, assigned a solver through **scikit-learn Random Forest meta-learning + deterministic eligibility checks**, executed by real Python optimization engines, and explained back in grounded natural language.

---

## 1. Hybrid AI + DAA Architecture

OptiForge maintains a strict separation between **Natural Language AI** and **Deterministic Mathematical Computation**:

```text
USER (Natural Language + Numerical Constraints)
  |
  v
GENERAL PROBLEM SOLVER FRONTEND (React + TypeScript)
  |
  v
FASTAPI BACKEND
  |
  v
QWEN3 4B GGUF (llama.cpp server @ http://127.0.0.1:8080) ──► Natural Language Formulation (JSON)
  |
  v
INPUT COMPLETENESS & ANTI-HALLUCINATION GUARD ──► Triggers Clarification if Data Missing
  |
  v
EXISTING OPTIFORGE PROBLEM REGISTRY (10 Mathematical Problem Adapters)
  |
  v
EXISTING RANDOM FOREST ADAPTIVE SELECTOR (scikit-learn)
  |
  v
DETERMINISTIC ALGORITHM ELIGIBILITY CHECKS & FALLBACK POLICY
  |
  v
EXISTING DAA EXECUTION ENGINE (Isolated ThreadPoolExecutor)
  |
  v
INDEPENDENT SOLUTION & CONSTRAINT VALIDATION
  |
  v
QWEN3 4B GGUF (llama.cpp server) ──► Grounded Plain-Language Explanation
```

### Component Roles
- **Qwen3 4B (via local `llama.cpp` server, `http://127.0.0.1:8080`, model `qwen3-4b`)**: Translates real-world descriptions into structured JSON (`response_format: {"type": "json_object"}`) matching OptiForge schemas, identifies unsupported categories, detects missing inputs, formulates clarification questions, and generates grounded explanations strictly from backend-verified execution records. **Qwen3 never invents solutions, graph edges, weights, or runtimes, and LLM-generated code is never executed.**
- **Existing Problem Adapters (`backend/problems/*.py`)**: Mathematical interfaces for the 10 discrete optimization families (`validate_instance`, `validate_solution`, `evaluate_objective`, `extract_features`, and metadata). Adapters reject structurally malformed inputs before computation and independently verify constraint satisfaction afterward.
- **Existing Random Forest Selector (`backend/adaptive/selector.py`)**: Extracts domain-specific instance features (size, capacity ratio, graph density, variance, phase-transition distance) and recommends an empirical solver using trained `.pkl` Random Forest classifiers (with documented analytical fallback when model support is limited).
- **Deterministic Eligibility Layer (`backend/ai/deterministic_selector.py`)**: Audits every candidate algorithm against strict algorithmic preconditions before execution (e.g., TSP Held-Karp $N \le 18$ safeguard, integer weight/capacity precondition for Knapsack 2D DP, table size bounds, minimum operation count for Job-Shop Local Search, and exponential backtracking depth caps). If the Random Forest choice fails preconditions, deterministic priority fallback selects only from remaining eligible algorithms; **if zero algorithms are eligible, execution stops safely with HTTP 422 (`NO_ELIGIBLE_ALGORITHM`) — no ineligible algorithm is ever executed**.
- **Existing DAA Execution Engine (`backend/core/engine.py` & `backend/core/base_algorithm.py`)**: Performs all actual optimization inside an isolated `ThreadPoolExecutor`, tracks real step counts and wall-clock runtimes (`runtime_ms`), supports pause/resume/step/cancel, and persists executions to SQLite (`backend/optiforge.db`).
- **Core OptiForge DAA Platform (Preserved)**: Overview Dashboard, General Solver (with integrated Random Forest selection, Head-to-Head Comparison, and Complexity details), Optimization Laboratory with 10 custom visualizers, SQLite Experiment History, and CSV/Markdown Research Reports—all core DAA modules usable **even when `llama.cpp` is offline or `AI_ENABLED=false`**.

### Exact vs. Approximation vs. Heuristic Classification
OptiForge distinguishes **constraint validation**, **optimality classification**, **theoretical complexity**, and **measured runtime**:
- **`Proven Optimal`**: Produced only by an exact solver (e.g., `knapsack_dp`, `tsp_held_karp`, `coloring_backtracking`, `mis_bb`, `mvc_bb`, `set_cover_exact`, `sat_dpll`) that completed normally (`COMPLETED`, not truncated/stopped early) and passed `validate_solution()`.
- **`Feasible Solution`**: Constraints pass, produced by an exact algorithm that reached a step/time cap before exhausting its search tree (`knapsack_bb`, truncated exact run) or a valid fallback without optimality proof.
- **`Approximate Solution`**: Constraints pass and produced by a bounded approximation algorithm (`bin_packing_ffd` 11/9-approx, `mvc_2approx` 2-approx, `set_cover_greedy` $O(\ln n)$-approx), displayed with its formal `approximation_guarantee`.
- **`Heuristic Solution`**: Constraints pass, produced by a constructive rule or local search heuristic (`knapsack_greedy`, `tsp_nn`, `tsp_2opt`, `coloring_greedy`, `sat_walksat`, `job_shop_*`, `facility_*`, etc.) with **no worst-case optimality guarantee**.
- **`No Valid Solution`**: Returned whenever `validate_solution()` fails or no feasible assignment/schedule/truth assignment was found. No AI explanation of solution optimality is fabricated for invalid outcomes.

---

## 2. Supported Problem Families & Actual Algorithms

OptiForge reliably solves problems across **10 verified discrete combinatorial optimization adapters**:

| Problem ID | Problem Name | Objective | Registered Algorithms |
|---|---|---|---|
| `knapsack` | 0/1 Knapsack | Maximize | `knapsack_dp` (Exact DP), `knapsack_bb` (Branch & Bound), `knapsack_greedy` (Greedy Ratio) |
| `tsp` | Traveling Salesperson | Minimize | `tsp_held_karp` (Exact DP, $N \le 18$), `tsp_2opt` (Local Search), `tsp_nn` (Nearest Neighbor) |
| `graph_coloring` | Graph Coloring | Minimize | `coloring_greedy` (Welsh-Powell), `coloring_backtracking` (Exact Backtracking), `coloring_min_conflicts` (Local Search) |
| `bin_packing` | Bin Packing | Minimize | `bin_packing_ffd` (First Fit Decreasing, 11/9-approx), `bin_packing_bf` (Best Fit), `bin_packing_ff` (First Fit) |
| `max_independent_set` | Maximum Independent Set | Maximize | `mis_bb` (Branch & Bound Exact), `mis_greedy` (Min-Degree Greedy) |
| `min_vertex_cover` | Minimum Vertex Cover | Minimize | `mvc_2approx` (Maximal Matching 2-Approx), `mvc_bb` (Branch & Bound Exact), `mvc_greedy` (Max-Degree Greedy) |
| `set_cover` | Set Cover | Minimize | `set_cover_greedy` (Chvátal Greedy), `set_cover_exact` (Branch & Bound Exact) |
| `sat_3sat` | Boolean SAT / 3-SAT | Maximize | `sat_dpll` (Exact DPLL + Unit Prop + Pure Literal), `sat_walksat` (Stochastic Local Search) |
| `job_shop` | Job-Shop Scheduling | Minimize | `job_shop_spt` (SPT Rule), `job_shop_lpt` (LPT Rule), `job_shop_local_search` (Operation Swap) |
| `facility_location` | Facility Location (Uncapacitated) | Minimize | `facility_greedy_add` (Greedy Add), `facility_local_search` (Swap/Interchange Local Search) |

### Scope & Limitations
Problems outside these 10 discrete families (such as continuous linear/quadratic programming, continuous differential equations, shortest-path routing, sorting, or unstructured chat) are explicitly detected as **`unsupported_problem`** rather than forced into incompatible solvers, alongside guidance on what mathematical adapter would be required.

---

## 3. General Problem Solver Workflow

1. **Describe Problem**: Enter natural-language requirements (and optional numerical/JSON data) in the **General Solver** view.
2. **Analyze (`POST /api/general-solver/analyze`)**: Qwen3 (via `llama.cpp`) extracts objective, domain, variables, constraints, and maps to an OptiForge adapter.
3. **Clarification Loop (`POST /api/general-solver/clarify`)**: If numbers or conflict edges are missing, an anti-hallucination completeness check triggers targeted questions instead of inventing dummy inputs.
4. **Hybrid Selection & Execution (`POST /api/general-solver/solve`)**: ProblemAdapter validates the instance, Random Forest proposes an algorithm, deterministic eligibility checks audit safeguards, and `ExecutionEngine` computes and independently validates the solution.
5. **Human-Centric Explanation, Multilingual & User Report Export (`POST /api/general-solver/explain`)**: Presents the verified result in plain-language Sections A–F (*Your Answer*, *Recommended Solution*, *Why This Solution?*, *What This Means in Real Life*, *Important Things to Know*, *What Should You Do Next?*) with one-click switching between **English**, **Hindi (`hi`)**, **Marathi (`mr`)**, and **Hinglish (`hinglish`)** (reusing cached solutions without re-running solvers), separate collapsible technical complexity details, and downloadable plain-text (`.txt`) / `.json` user reports containing the full verified summary, eligibility audit, solver comparison, and logs.

---

## 4. API Reference (Hybrid AI Endpoints)

All existing endpoints (`/api/health`, `/api/problems`, `/api/experiments`, `/api/benchmarks`, `/api/adaptive`, `/api/history`, `/api/complexity`) remain unchanged.

- **`GET /api/ai/status`**: Checks local `llama.cpp` server reachability (`http://127.0.0.1:8080/health`, `/v1/models`) and loaded Qwen3 4B GGUF model availability; returns setup guidance if unavailable or model not loaded.
- **`POST /api/general-solver/analyze`**: Interprets natural-language input + optional structured data into a validated `AnalyzeResponse`.
- **`POST /api/general-solver/clarify`**: Merges clarification answers into a previous session/formulation and re-validates completeness.
- **`POST /api/general-solver/solve`**: Executes Hybrid Random Forest + Deterministic Selection, runs `ExecutionEngine`, persists the execution record (`experiment_id`), validates solution constraints independently, and optionally benchmarks eligible solvers + calls Qwen3 explanation. Returns HTTP 422 (`NO_ELIGIBLE_ALGORITHM`) if zero algorithms satisfy preconditions.
- **`POST /api/general-solver/explain`**: Accepts `experiment_id`, retrieves the authoritative backend execution record from memory or SQLite, re-validates the stored solution against the problem adapter, rejects unknown IDs (`404`), incomplete runs (`409`), failed validations (`422`), or tampered client metrics (`422`), and asks Qwen3 to explain only verified backend provenance (`provenance_verified: true`).

---

## 5. Configuration (`.env`)

All AI runtime settings are configurable in `.env` (see [`.env.example`](.env.example)) or environment variables without modifying Python source code:

```dotenv
AI_PROVIDER=llama_cpp
AI_BASE_URL=http://127.0.0.1:8080
AI_MODEL=qwen3-4b
AI_ENABLED=true
AI_MODEL_PATH=./models/Qwen3-4B-Q4_K_M.gguf
AI_N_GPU_LAYERS=20
AI_CTX_SIZE=4096
AI_CONNECT_TIMEOUT=4.0
AI_READ_TIMEOUT=150.0
AI_MAX_RETRIES=1
```

- Set `AI_ENABLED=false` to disable local LLM calls cleanly while keeping all DAA endpoints active.
- Set `AI_MODEL_PATH` using a local relative path (e.g. `./models/Qwen3-4B-Q4_K_M.gguf`); no user-specific paths are hardcoded.

---

## 6. Windows Setup Instructions (`llama.cpp` + Qwen3 4B GGUF)

### Prerequisites
- Windows 10 / 11 (16 GB RAM recommended; target GPU: NVIDIA GeForce RTX 3050 6 GB Laptop GPU with CUDA 12.x/13.x drivers, or CPU-only fallback)
- **Python 3.10+**
- **Node.js 18+** and npm

### Quick One-Command Startup (Recommended on Windows)
OptiForge includes three root PowerShell scripts wired to the standard ports (`8080` AI, `8000` Backend, `5173` Frontend):
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP
.\start_optiforge.ps1     # Reuses healthy running servers or starts llama-server, FastAPI & Vite
.\check_health.ps1        # Verifies /health, /api/health, /api/ai/status, and localhost:5173
.\stop_optiforge.ps1      # Safely stops only processes launched by start_optiforge.ps1
```
- `start_optiforge.ps1` automatically discovers `llama-server.exe` via `$env:LLAMA_SERVER_PATH`, **WinGet (`%LOCALAPPDATA%\Microsoft\WinGet\Packages\...\llama-server.exe`)**, `PATH`, or `.\llama_bin\llama-server.exe`, and falls back to CPU mode automatically (`-ngl 0`) if GPU startup exits early or `-CpuOnly` is passed.
- If you already have `llama-server.exe` running on `127.0.0.1:8080`, `start_optiforge.ps1` reuses it and `stop_optiforge.ps1` leaves it untouched (tracking only script-started PIDs in `.optiforge_pids.json`).

### Manual Setup Step 1: Install Compatible `llama.cpp` Windows Build
1. **Option A — WinGet (Recommended)**:
   ```powershell
   winget install ggml.llamacpp
   ```
   WinGet typically installs `llama-server.exe` under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\ggml.llamacpp_Microsoft.Winget.Source_8wekyb3d8bbwe\llama-server.exe`, which `start_optiforge.ps1` detects automatically.
2. **Option B — Official GitHub Release ZIP**:
   1. Open **https://github.com/ggml-org/llama.cpp/releases**.
   2. Download the Windows x64 archive matching your hardware (`bin-win-cuda-*` for RTX 3050 CUDA or `bin-win-cpu-x64.zip` for CPU fallback).
   3. Extract `llama-server.exe` into `D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP\llama_bin\` (or add it to PATH).

### Step 2: Obtain & Configure Compatible Qwen3 4B GGUF Model
*(Approx. download size: **~2.5 GB** for 4-bit `Q4_K_M`, fitting comfortably within 6 GB VRAM alongside conservative KV-cache headroom.)*
1. Download a compatible Qwen3 4B GGUF file (e.g., `Qwen3-4B-Q4_K_M.gguf` from a trusted Hugging Face GGUF repository such as `Qwen/Qwen3-4B-GGUF` or `unsloth/Qwen3-4B-GGUF`).
2. Save it inside `OPTIFORGE_LLAMA_CPP\models\Qwen3-4B-Q4_K_M.gguf`.
3. Create `.env` from the provided template:
   ```powershell
   cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP
   Copy-Item .env.example .env
   ```

### Step 3: Start Local `llama.cpp` Server (Port 8080, Localhost Only)
**Recommended GPU Mode (Conservative 6 GB VRAM Offload for RTX 3050):**
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP
.\llama_bin\llama-server.exe `
  -m .\models\Qwen3-4B-Q4_K_M.gguf `
  --host 127.0.0.1 `
  --port 8080 `
  --alias qwen3-4b `
  -c 4096 `
  -ngl 20 `
  --flash-attn on
```
*(Using `-ngl 20` and `-c 4096` avoids exhausting 6144 MiB VRAM alongside Windows desktop allocation. If `nvidia-smi` confirms extra headroom, `-ngl` may be increased gradually; if you experience VRAM OOM, drop `-ngl 12` or switch to `-ngl 0`.)*

**CPU Fallback Mode:**
```powershell
.\llama_bin\llama-server.exe -m .\models\Qwen3-4B-Q4_K_M.gguf --host 127.0.0.1 --port 8080 --alias qwen3-4b -c 4096 -ngl 0 -t 8
```

### Step 4: Check `llama.cpp` Server Health
```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod http://127.0.0.1:8080/v1/models
```

### Step 5: Install & Start the FastAPI Backend
Open Terminal 2 inside `OPTIFORGE_LLAMA_CPP`:
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Check backend health + AI runtime status:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/ai/status
```

### Step 6: Install, Build & Start the React Frontend
Open Terminal 3 inside `OPTIFORGE_LLAMA_CPP\frontend`:
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP\frontend
npm ci
npm run dev
```
- Workstation UI: `http://localhost:5173`
- *(All existing OptiForge views and structured `/api/general-solver/solve` execution keep operating cleanly even when `llama-server` is stopped or `AI_ENABLED=false`.)*

### Step 7: Verify Complete AI + DAA Workflow
1. Open `http://localhost:5173` -> **General Solver** and confirm **"Qwen3 4B Connected"** at `http://127.0.0.1:8080` (`qwen3-4b`).
2. Test **Hospital Equipment (Complete)** (`knapsack`) -> Analyze -> Execute Solution -> inspect `Validation: Feasible (Constraints Satisfied)` & `Quality: Proven Optimal` -> Explain with Qwen3.
3. Test **Delivery Route (TSP)** (`tsp`) -> Analyze -> Execute Solution -> verify objective & Heuristic/Exact classification.
4. Test **Hospital Equipment (Missing Data)** -> confirm `clarification_required` asks for budget and items without fabricating values.

---

## 7. Automated Verification & Testing

### Backend Unit & Integration Suite (Mocked `llama.cpp` + Real DAA Engine)
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP
$env:PYTHONPATH="."; python -m pytest backend/tests -v
```

### Frontend Clean Install, TypeScript Check & Production Build
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP\frontend
npm ci
npx tsc --noEmit
npm run build
```

### Playwright End-to-End Browser Suite
```powershell
cd D:\DAA\DAA_CP\OPTIFORGE_LLAMA_CPP\frontend
npm run test:e2e
```
*(Playwright launches isolated FastAPI on port `8001` and Vite Preview on port `4174`.)*

---

## 8. Troubleshooting (GPU, CPU, Server & UI)

- **CUDA Out-of-Memory (OOM) on 6 GB RTX 3050**: Lower GPU layers from `-ngl 20` to `-ngl 12` or `-ngl 0` (CPU), or reduce context size `-c 2048`. Check free VRAM via `nvidia-smi` before starting `llama-server`.
- **CUDA DLL / driver mismatch on launch**: Download the CPU x64 build (`bin-win-cpu-x64.zip`) from llama.cpp releases, or place the matching `cudart-llama-bin-win-cuda-*` DLLs beside `llama-server.exe`.
- **`AI Service Unavailable` / Connection refused on `http://127.0.0.1:8080`**: Verify `llama-server.exe` is running with `--host 127.0.0.1 --port 8080`, check `Invoke-RestMethod http://127.0.0.1:8080/health`, and confirm `.env` `AI_BASE_URL` matches.
- **`llama.cpp Up — Model Not Loaded` (`model_missing`)**: Either `llama-server` returned HTTP `503` while loading weights into VRAM (wait 5–15 seconds and click Refresh), or `--alias qwen3-4b` was omitted for an unrelated GGUF model. Ensure `--alias qwen3-4b` (or a Qwen3 4B `.gguf` filename) matches `AI_MODEL`.
- **Timeout on AI inference (`AITimeoutError`)**: CPU fallback prompt prefill can exceed 30s; increase `AI_READ_TIMEOUT=150` in `.env` or offload layers (`-ngl 20`) on RTX 3050.
- **Backend unavailable in browser**: Confirm Terminal 2 is running `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000` inside `OPTIFORGE_LLAMA_CPP` and `http://127.0.0.1:8000/api/health` responds.
- **Frontend build failure (`tsc` / `npm ci`)**: Delete `frontend/node_modules` and re-run `npm ci` (preserving `package-lock.json`) followed by `npm run build` on Node.js 18+.
- **Invalid problem input or `NO_ELIGIBLE_ALGORITHM` error**: OptiForge rejects negative knapsack values/capacities, mismatched matrix dimensions, empty graphs/clauses, out-of-scope continuous LPs, or instances where every solver fails preconditions (e.g., TSP > 18 cities with only Held-Karp forced, or Knapsack fractional weights when only 2D DP exists). Adjust the instance data or select an algorithm whose preconditions hold.

---

## 9. Real-World Usage Examples (Verified with Live Qwen3 4B + DAA)

1. **IT / Healthcare Project Selection (`knapsack`)**
   - *Prompt*: `"A hospital has a budget of 50 million USD to fund independent equipment items and maximize total patient benefit: MRI Scanner (cost 20, benefit 100), Ventilator Pack (cost 10, benefit 60), Cryo Sterilizer (cost 30, benefit 120), Surgical Monitor (cost 15, benefit 75), ICU Pump (cost 8, benefit 55)."`
   - *Verified Outcome*: Consistent budget `50`, empty `assumptions` (no hallucinated mutual exclusivity), `knapsack_bb` selected, **Proven Optimal** objective `235.0` (outperforming greedy `215.0`).
2. **Delivery Route Planning (`tsp`)**
   - *Prompt*: `"A delivery drone starts at Depot (0, 0) and must visit Outpost A (0, 12), Outpost B (10, 12), Outpost C (15, 5), and Outpost D (5, 0) before returning to Depot while minimizing total Euclidean distance."`
   - *Verified Outcome*: `tsp_held_karp` selected, **Proven Optimal** tour length `46.78`.
3. **Clarification Workflow (Incomplete Prompt)**
   - *Prompt*: `"I want to select projects within a limited budget."`
   - *Verified Outcome*: Status `clarification_required`, zero fabricated numbers (`input_data: {}`), asks exact budget & project questions; submitting clarification via `/api/general-solver/clarify` merges answers cleanly into `ready_to_solve`.
4. **Unsupported Request Guard**
   - *Prompt*: `"Predict tomorrow's stock price."` / `"Write a mobile application."` / `"Generate a social media marketing campaign."`
   - *Verified Outcome*: Status `unsupported_problem` (`supported: false`) with clear reason; never forced into unrelated combinatorial solvers.

---

## 10. Random Forest Algorithm Selection Summary (`v2.1.0`)

Each problem family trains a dedicated scikit-learn `RandomForestClassifier` on empirical multi-seed benchmarks across disjoint partitions (`train` seeds `101–112`, `val` seeds `201–205` for hyperparameter selection, `test` seeds `301–308` strictly held out):

| Problem Family | Held-Out Test Accuracy | Majority Baseline | Macro F1 | Weighted F1 | 5-Fold CV Accuracy |
|---|---:|---:|---:|---:|---:|
| `knapsack` | `76.8%` | `78.6%` | `0.467` | `0.780` | `81.5%` |
| `tsp` | `93.8%` | `55.0%` | `0.647` | `0.907` | `93.5%` |
| `graph_coloring` | `82.8%` | `46.9%` | `0.552` | `0.827` | `89.7%` |
| `bin_packing` | `71.4%` | `55.4%` | `0.464` | `0.694` | `55.5%` |
| `max_independent_set` | `95.3%` | `87.5%` | `0.907` | `0.956` | `93.4%` |
| `min_vertex_cover` | `95.3%` | `51.6%` | `0.953` | `0.953` | `95.6%` |
| `set_cover` | `89.6%` | `62.5%` | `0.894` | `0.898` | `94.2%` |
| `sat_3sat` | `60.9%` | `67.2%` | `0.443` | `0.548` | `76.5%` |
| `job_shop` | `60.7%` | `73.2%` | `0.444` | `0.648` | `73.1%` |
| `facility_location` | `73.2%` | `75.0%` | `0.665` | `0.740` | `68.8%` |

Deterministic eligibility checks in `backend/ai/deterministic_selector.py` always audit Random Forest predictions before execution.

---

## 11. Known Limitations

- **Vanilla 0/1 Knapsack Scope**: Standard 0/1 Knapsack models independent indivisible binary selections under one capacity bound (`sum w_i x_i <= W`). Prompts explicitly demanding pairwise mutual exclusivity between distinct items trigger clarification rather than solving unconstrained knapsack.
- **Noisy / Symmetric Heuristic Families in RF**: On `sat_3sat` (60.9% held-out), `job_shop` (60.7%), and `facility_location` (73.2%), heuristic solver winners depend on fine-grained clause literal polarity or exact task precedence overlaps that coarse summary graph features only partially capture, so RF test accuracy remains close to or slightly below the majority baseline on those three families. Rare classes (`knapsack_greedy`, `bin_packing_bf`, `tsp_2opt`) also have low synthetic tie-break win counts (1–5 samples).
- **4B Context & Speed**: Running Qwen3 4B GGUF locally at `-c 4096` with `-ngl 20` on an RTX 3050 6 GB prioritizes privacy and zero cloud cost over sub-second inference; structured English analysis/explanation prompts typically take ~25–55 seconds sequentially, while Hindi/Marathi Devanagari translations take ~60–110 seconds (`AI_READ_TIMEOUT=150.0`), and the single-slot `llama-server` queue processes AI requests sequentially.
- **Model Weights Excluded from Submission ZIP**: `models/Qwen3-4B-Q4_K_M.gguf` (~2.33 GiB / 2.50 GB) is intentionally excluded from `OPTIFORGE_LLAMA_CPP.zip` and must be placed in `models/` on a new workstation.
