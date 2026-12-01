import { test, expect } from '@playwright/test';

test.describe('OptiForge End-to-End Suite', () => {

  test('OptiForge shell loads successfully with branding and navigation', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/OptiForge/i);
    await expect(page.getByRole('banner').getByText('OptiForge')).toBeVisible();

    // Verify all active primary navigation items are visible
    const navItems = ['Overview', 'General Solver', 'Lab', 'History', 'Reports'];
    for (const item of navItems) {
      await expect(page.locator(`nav >> text=${item}`)).toBeVisible();
    }
  });

  test('Navigate through all primary views smoothly', async ({ page }) => {
    await page.goto('/');

    // 1. Overview view (default)
    await expect(page.locator('h1')).toContainText(/Algorithmic Optimization/i);

    // 2. General Solver view
    await page.click('nav >> text=General Solver');
    await expect(page.locator('h1')).toContainText('General Problem Solver', { timeout: 7000 });

    // 3. Laboratory view opens 10-model directory first, then workspace on Open Model
    await page.click('nav >> text=Lab');
    await expect(page.locator('h1')).toContainText('Problem Models', { timeout: 7000 });
    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();
    await expect(page.locator('button:has-text("Run")')).toBeVisible({ timeout: 7000 });
    await expect(page.getByRole('button', { name: 'Reset', exact: true })).toBeVisible();

    // 4. History view
    await page.click('nav >> text=History');
    await expect(page.locator('h1')).toContainText('Experiment History', { timeout: 7000 });

    // 5. Research Reports view
    await page.click('nav >> text=Reports');
    await expect(page.locator('h1')).toContainText('Research Reports', { timeout: 7000 });

    // Removed views must not appear in the navbar
    await expect(page.locator('nav >> text=Comparison')).toHaveCount(0);
    await expect(page.locator('nav >> text=Adaptive')).toHaveCount(0);
    await expect(page.locator('nav >> text=Complexity')).toHaveCount(0);
  });

  test('Overview and TopBar omit removed stat cards and header widgets while Lab problem switcher contains all ten problems', async ({ page }) => {
    await page.goto('/');

    // Removed Overview metric cards must not be rendered
    await expect(page.locator('text=Active Problem Models')).toHaveCount(0);
    await expect(page.locator('text=Real Python Execution')).toHaveCount(0);
    await expect(page.locator('text=Reproducible Seeds')).toHaveCount(0);

    // Overview focuses on Intro + Workspace choice and does not render the 10-card model gallery
    await expect(page.locator('[data-testid^="model-card-"]')).toHaveCount(0);

    // Removed TopBar right controls (problem dropdown, IDLE pill, Help button) must not be rendered
    const banner = page.getByRole('banner');
    await expect(banner.locator('button:has(.lucide-compass)')).toHaveCount(0);
    await expect(banner.locator('button[title="Documentation"]')).toHaveCount(0);
    await expect(banner.getByText('IDLE', { exact: true })).toHaveCount(0);

    // Lab directory opens all 10 models, and workspace switcher exposes all 10 optimization problems
    await page.click('nav >> text=Lab');
    await expect(page.locator('[data-testid^="model-card-"]')).toHaveCount(10, { timeout: 7000 });
    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();
    const labSelect = page.locator('#lab-problem-select');
    await expect(labSelect).toBeVisible({ timeout: 7000 });

    const optionTexts = await labSelect.locator('option').allTextContents();
    const expectedNames = [
      'Knapsack',
      'Traveling Salesperson',
      'Graph Coloring',
      'Bin Packing',
      'Maximum Independent Set',
      'Minimum Vertex Cover',
      'Set Cover',
      'Boolean SAT / 3-SAT',
      'Job-Shop Scheduling',
      'Facility Location'
    ];
    for (const name of expectedNames) {
      expect(optionTexts.some((t) => t.includes(name))).toBe(true);
    }
  });

  test('Laboratory view switches problem models and updates visualizers', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Lab');
    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();

    const labSelect = page.locator('#lab-problem-select');
    await expect(labSelect).toBeVisible({ timeout: 7000 });

    // Switch to Traveling Salesperson
    await labSelect.selectOption('tsp');
    await expect(page.locator('h1')).toContainText('Traveling Salesperson', { timeout: 7000 });

    // Switch to Graph Coloring
    await labSelect.selectOption('graph_coloring');
    await expect(page.locator('h1')).toContainText('Graph Coloring', { timeout: 7000 });

    // Switch back to Knapsack
    await labSelect.selectOption('knapsack');
    await expect(page.locator('h1')).toContainText('Knapsack', { timeout: 7000 });
  });

  test('Laboratory controls and execution bar are functional', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Lab');
    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();

    // Check execution control buttons exist
    const runBtn = page.locator('button:has-text("Run")');
    await expect(runBtn).toBeVisible({ timeout: 7000 });

    const resetBtn = page.getByRole('button', { name: 'Reset', exact: true });
    await expect(resetBtn).toBeVisible();
    await expect(page.locator('text=Solving Method:')).toBeVisible();

    // Verify metrics bar display elements render cleanly without truncation
    await expect(page.locator('text=Current')).toBeVisible();
    await expect(page.locator('text=Iterations')).toBeVisible();
    await expect(page.locator('text=Wall Time')).toBeVisible();
    await expect(page.locator('text=Verification')).toBeVisible();
    await expect(page.locator('text=0.0ms')).toBeVisible();
    await expect(page.locator('text=All rules & limits satisfied')).toBeVisible();

    // Verify beginner-friendly Puzzle Builder controls & presets
    await expect(page.locator('text=Build Your Own Practice Puzzle')).toBeVisible();
    await expect(page.locator('button:has-text("Easy Starter")')).toBeVisible();
    await expect(page.locator('text=Number of Items (N):')).toBeVisible();
  });

  test('Research Reports view exposes benchmark reports and refresh action', async ({ page }) => {
    await page.goto('/');
    await page.click('nav >> text=Reports');

    await expect(page.locator('h1')).toContainText('Research Reports', { timeout: 7000 });
    await expect(page.locator('button:has-text("Open General Solver")')).toBeVisible();
  });

  test('General Problem Solver view handles analysis, clarification, real DAA execution, and explanation', async ({ page }) => {
    // Mock only LLM routes (/api/ai/status, /analyze, /clarify, /explain); let /solve hit real FastAPI backend!
    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: true,
          model_available: true,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: ['qwen3-4b'],
          status_code: 'ready',
          message: 'Local llama.cpp server ready with model qwen3-4b.',
          setup_instructions: [],
        }),
      });
    });

    await page.route('**/api/general-solver/analyze', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          session_id: 'e2e_sess_1',
          analysis_status: 'ready_to_solve',
          supported: true,
          formulation: {
            problem_title: 'Hospital Medical Equipment Selection',
            problem_description: 'Maximize equipment benefit within budget 50.',
            domain: 'Healthcare Resource Allocation',
            problem_id: 'knapsack',
            problem_type: '0/1 Knapsack',
            objective: 'Maximize total patient benefit',
            optimization_type: 'maximize',
            variables: { selection: 'binary 0/1' },
            constraints: { budget: '<= 50' },
            input_data: {
              capacity: 50,
              items: [
                { id: 0, name: 'MRI Scanner', weight: 20, value: 100 },
                { id: 1, name: 'Ventilator Pack', weight: 10, value: 60 },
                { id: 2, name: 'Cryo Sterilizer', weight: 30, value: 120 },
              ],
            },
            user_supplied_data: {},
            missing_information: [],
            clarification_questions: [],
            assumptions: [],
            candidate_algorithms: ['knapsack_dp', 'knapsack_bb', 'knapsack_greedy'],
          },
          adapter_validation: { is_valid: true, error: null },
          selection_preview: {
            problem_id: 'knapsack',
            selected_algorithm_id: 'knapsack_dp',
            selected_algorithm_name: 'Dynamic Programming (Exact)',
            selected_algorithm_type: 'exact',
            is_exact_algorithm: true,
            time_complexity: 'O(N * W)',
            space_complexity: 'O(N * W)',
            rf_predicted_algorithm: 'knapsack_dp',
            rf_confidence: 0.94,
            rf_fallback_used: false,
            rf_rationale: 'Empirical Random Forest selected Dynamic Programming.',
            deterministic_override: false,
            selection_rationale: 'Empirical Random Forest + deterministic eligibility checks passed.',
            extracted_features: { num_items: 3, capacity: 50 },
            feature_importance: { state_space_size: 0.6 },
            eligibility_checks: [
              {
                algorithm_id: 'knapsack_dp',
                name: 'Dynamic Programming (Exact)',
                algorithm_type: 'exact',
                is_exact: true,
                eligible: true,
                rejection_reason: null,
                time_complexity: 'O(N * W)',
                space_complexity: 'O(N * W)',
              },
            ],
            rejected_alternatives: [],
          },
        }),
      });
    });

    await page.route('**/api/general-solver/explain', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          explanation_available: true,
          summary: 'Exact Dynamic Programming achieved an optimal patient benefit of 220.0 within the 50 budget.',
          decision_breakdown: ['Selected MRI Scanner (20, 100) and Cryo Sterilizer (30, 120).'],
          complexity_note: 'O(N * W) exact algorithm verified global optimality.',
          limitations_and_alternatives: ['For fractional weights, Branch & Bound would be chosen.'],
        }),
      });
    });

    await page.goto('/');
    await page.click('nav >> text=General Solver');
    await expect(page.locator('h1')).toContainText('General Problem Solver', { timeout: 7000 });
    await expect(page.locator('text=Qwen3 4B Connected')).toBeVisible();

    // Load sample prompt and run Analyze
    await page.click('button:has-text("Hospital Equipment (Complete)")');
    await page.click('button:has-text("Analyze Problem")');

    await expect(page.locator('text=Hospital Medical Equipment Selection')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('[data-testid="general-solver-analysis-visualizer"] canvas')).toBeVisible();
    await expect(page.locator('button:has-text("Execute Solution")')).toBeVisible();

    // Uncheck auto-explain during solve so /solve hits pure real DAA backend, then trigger Explain button
    await page.locator('label:has-text("Auto-explain with Qwen3") input').uncheck();
    await page.click('button:has-text("Execute Solution")');

    // Verify REAL Python computation result: 220.00 optimal value + step-by-step 3D/2D replay
    await expect(page.locator('text=220.00').first()).toBeVisible({ timeout: 7000 });
    await expect(page.locator('[data-testid="general-solver-result-visualizer"] canvas')).toBeVisible();
    await expect(page.locator('[data-testid="step-playback-timeline"]')).toBeVisible();
    expect(await page.locator('[data-testid^="trace-step-"]').count()).toBeGreaterThan(1);
    await page.click('[data-testid="trace-step-0"]');
    await page.click('button:has-text("Jump to Final")');
    await page.locator('[data-testid="general-solver-result-visualizer"] button:has-text("2D View")').click();
    await page.locator('[data-testid="general-solver-result-visualizer"] button:has-text("3D View")').click();
    await expect(page.locator('text=Validation: Feasible (Constraints Satisfied)')).toBeVisible();
    await expect(page.locator('text=Quality: Proven Optimal')).toBeVisible();
    await expect(page.locator('[data-testid="why-method-better-card"]')).toBeVisible();
    await expect(page.locator('text=Head-to-Head Eligible Solver Comparison')).toBeVisible();

    // Textbook-style Step-by-Step Mathematical Derivation Sheet matches executed DP solver
    const derivationSheet = page.locator('[data-testid="worked-derivation-sheet"]');
    await expect(derivationSheet).toBeVisible();
    await expect(derivationSheet).toContainText('Recurrence Relation');
    await expect(derivationSheet).toContainText('Backtracking for Selected Items');

    // Alternate eligible methods are executable directly from the result comparison grid
    const altMethodCard = page.locator('[data-testid="method-card-knapsack_bb"]');
    await expect(altMethodCard.locator('button:has-text("Run With This Method")')).toBeVisible();
    await altMethodCard.locator('button:has-text("Run With This Method")').click();
    await expect(altMethodCard).toContainText('Selected', { timeout: 7000 });
    await expect(derivationSheet).toContainText('Branch & Bound', { timeout: 7000 });
    await expect(derivationSheet).toContainText('Fractional Upper Bound');

    // Trigger explanation
    await page.click('button:has-text("Explain / Refresh with Qwen3")');
    await expect(page.locator('text=optimal patient benefit of 220.0')).toBeVisible({ timeout: 7000 });

    // Verify navigation from General Solver into Optimization Laboratory
    await page.click('button:has-text("Inspect in Lab Visualizer")');
    await expect(page.getByRole('button', { name: 'Run', exact: true })).toBeVisible({ timeout: 7000 });
    await expect(page.locator('h1')).toContainText('Knapsack');
  });

  test('General Problem Solver enforces clarification workflow and unsupported problem handling', async ({ page }) => {
    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: true,
          model_available: true,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: ['qwen3-4b'],
          status_code: 'ready',
          message: 'Local llama.cpp ready.',
          setup_instructions: [],
        }),
      });
    });

    await page.route('**/api/general-solver/analyze', async (route) => {
      const body = route.request().postDataJSON();
      if (body.problem_text.includes('variance')) {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            session_id: 'e2e_unsup',
            analysis_status: 'unsupported_problem',
            supported: false,
            unsupported_reason: 'Continuous quadratic portfolio variance optimization is outside discrete adapters.',
            recommended_adapter_needed: 'Quadratic Programming Adapter',
            formulation: {
              problem_title: 'Continuous Portfolio Optimization',
              problem_description: 'Minimize continuous portfolio variance.',
              domain: 'Finance',
              problem_id: 'unsupported',
              problem_type: 'Quadratic Programming',
              objective: 'Minimize variance',
              optimization_type: 'minimize',
              variables: {},
              constraints: {},
              input_data: {},
              user_supplied_data: {},
              missing_information: [],
              clarification_questions: [],
              assumptions: [],
              candidate_algorithms: [],
            },
            adapter_validation: { is_valid: false, error: 'Unsupported problem category' },
          }),
        });
      } else {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            session_id: 'e2e_clarify',
            analysis_status: 'clarification_required',
            supported: true,
            formulation: {
              problem_title: 'Hospital Equipment Purchase',
              problem_description: 'Maximize equipment benefit without exceeding budget.',
              domain: 'Healthcare',
              problem_id: 'knapsack',
              problem_type: '0/1 Knapsack',
              objective: 'Maximize benefit',
              optimization_type: 'maximize',
              variables: {},
              constraints: {},
              input_data: {},
              user_supplied_data: {},
              missing_information: ['budget capacity', 'equipment items'],
              clarification_questions: [
                { field_id: 'capacity', question: 'What is the maximum budget?', expected_format: '50', required: true },
              ],
              assumptions: [],
              candidate_algorithms: ['knapsack_dp'],
            },
            adapter_validation: { is_valid: false, error: 'Instance must contain items' },
          }),
        });
      }
    });

    await page.route('**/api/general-solver/clarify', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          session_id: 'e2e_clarify',
          analysis_status: 'ready_to_solve',
          supported: true,
          formulation: {
            problem_title: 'Hospital Equipment Purchase (Clarified)',
            problem_description: 'Maximize equipment benefit without exceeding budget 50.',
            domain: 'Healthcare',
            problem_id: 'knapsack',
            problem_type: '0/1 Knapsack',
            objective: 'Maximize benefit',
            optimization_type: 'maximize',
            variables: { selection: 'binary 0/1' },
            constraints: { budget: '<= 50' },
            input_data: {
              capacity: 50,
              items: [{ id: 0, name: 'Ventilator', weight: 10, value: 60 }],
            },
            user_supplied_data: {},
            missing_information: [],
            clarification_questions: [],
            assumptions: [],
            candidate_algorithms: ['knapsack_dp'],
          },
          adapter_validation: { is_valid: true, error: null },
        }),
      });
    });

    await page.goto('/');
    await page.click('nav >> text=General Solver');

    // Test clarification state and clarification submission
    await page.click('button:has-text("Hospital Equipment (Missing Data)")');
    await page.click('button:has-text("Analyze Problem")');
    await expect(page.locator('text=Missing Information — Clarification Required')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=What is the maximum budget?')).toBeVisible();

    await page.locator('input[placeholder="50"]').fill('50');
    await page.click('button:has-text("Submit Clarification & Re-Validate")');
    await expect(page.locator('text=Hospital Equipment Purchase (Clarified)')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('button:has-text("Execute Solution")')).toBeVisible();

    // Test invalid instance error handling against REAL FastAPI /solve validation (422)
    await page.locator('textarea.font-mono').last().fill('{"capacity": -10, "items": []}');
    await page.click('button:has-text("Execute Solution")');
    await expect(page.locator('text=State: Execution error')).toBeVisible({ timeout: 7000 });

    // Test unsupported state
    await page.click('button:has-text("Portfolio Quadratic / Continuous LP")');
    await page.click('button:has-text("Analyze Problem")');
    await expect(page.locator('text=Unsupported Problem Category')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Quadratic Programming Adapter')).toBeVisible();
  });

  test('General Problem Solver gracefully handles llama.cpp unavailable status without blocking OptiForge', async ({ page }) => {
    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: false,
          model_available: false,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: [],
          status_code: 'service_unavailable',
          message: 'Local llama.cpp server is not reachable at http://127.0.0.1:8080.',
          setup_instructions: ['Start llama-server on http://127.0.0.1:8080'],
        }),
      });
    });
    await page.route('**/api/general-solver/analyze', async (route) => {
      await route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({
          detail: 'Cannot connect to local llama.cpp server at http://127.0.0.1:8080.',
          analysis_status: 'ai_unavailable',
          setup_instructions: ['Start llama-server on http://127.0.0.1:8080'],
        }),
      });
    });

    await page.goto('/');
    await page.click('nav >> text=General Solver');
    await expect(page.locator('h1')).toContainText('General Problem Solver', { timeout: 7000 });

    await expect(page.locator('text=AI Service Unavailable')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Local Qwen3 4B (llama.cpp) Service Not Ready')).toBeVisible();

    // Clicking Analyze handles 503 cleanly without crashing UI
    await page.click('button:has-text("Hospital Equipment (Complete)")');
    await page.click('button:has-text("Analyze Problem")');
    await expect(page.locator('text=State: AI service unavailable')).toBeVisible({ timeout: 7000 });

    // Core non-AI OptiForge tabs remain completely operational
    await page.click('nav >> text=Lab');
    await expect(page.locator('h1')).toContainText('Problem Models', { timeout: 7000 });
    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();
    await expect(page.locator('button:has-text("Run")')).toBeVisible({ timeout: 7000 });
    await page.click('nav >> text=History');
    await expect(page.locator('h1')).toContainText('Experiment History', { timeout: 7000 });
    await page.click('nav >> text=Reports');
    await expect(page.locator('h1')).toContainText('Research Reports', { timeout: 7000 });
  });

  test('General Problem Solver renders model_missing and connection error states cleanly', async ({ page }) => {
    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: true,
          model_available: false,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: [],
          status_code: 'model_missing',
          message: 'llama.cpp server is running, but configured model qwen3-4b is not loaded.',
          setup_instructions: ['Start llama-server with --alias qwen3-4b'],
        }),
      });
    });

    await page.goto('/');
    await page.click('nav >> text=General Solver');
    await expect(page.locator('text=llama.cpp Up — Model Not Loaded')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Local llama.cpp Model Not Loaded')).toBeVisible();
    await expect(page.locator('text=Start llama-server with --alias qwen3-4b')).toBeVisible();

    await page.unroute('**/api/ai/status');
    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: false,
          model_available: false,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: [],
          status_code: 'error',
          message: 'Unexpected error communicating with llama.cpp server.',
          setup_instructions: ['Check firewall and localhost port 8080'],
        }),
      });
    });

    await page.locator('button[title="Refresh llama.cpp connection status"]').click();
    await expect(page.locator('text=AI Connection Error')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Local llama.cpp Connection Error')).toBeVisible();
  });

  test('Human-centric A-F sections and 4-language switching preserve solver results without re-executing solver', async ({ page }) => {
    let solveCallCount = 0;
    let explainCallCount = 0;

    await page.route('**/api/ai/status', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ai_provider: 'llama_cpp',
          ai_enabled: true,
          service_available: true,
          model_available: true,
          configured_model: 'qwen3-4b',
          base_url: 'http://127.0.0.1:8080',
          available_models: ['qwen3-4b'],
          status_code: 'ready',
          message: 'Local llama.cpp ready.',
          setup_instructions: [],
        }),
      });
    });

    await page.route('**/api/general-solver/analyze', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          session_id: 'e2e_fac_1',
          analysis_status: 'ready_to_solve',
          supported: true,
          formulation: {
            problem_title: 'Ambulance Station Placement',
            problem_description: 'Open ambulance stations serving emergency areas at minimum cost.',
            domain: 'Emergency Healthcare Logistics',
            problem_id: 'facility_location',
            problem_type: 'Uncapacitated Facility Location',
            objective: 'Minimize opening and service cost',
            optimization_type: 'minimize',
            input_data: {
              facilities: [
                { id: 0, name: 'Location 1', x: 10, y: 10, opening_cost: 50 },
                { id: 1, name: 'Location 2', x: 50, y: 50, opening_cost: 40 },
              ],
              customers: [
                { id: 0, name: 'Area A', x: 50, y: 50 },
                { id: 1, name: 'Area B', x: 50, y: 50 },
              ],
            },
            missing_information: [],
            clarification_questions: [],
            assumptions: [],
          },
          adapter_validation: { is_valid: true, error: null },
          selection_preview: {
            problem_id: 'facility_location',
            selected_algorithm_id: 'facility_greedy_add',
            selected_algorithm_name: 'Greedy Add (Myopic Facility Opening)',
            selected_algorithm_type: 'greedy',
            is_exact_algorithm: false,
            time_complexity: 'O(|F|^2 * |C|)',
            space_complexity: 'O(|F| + |C|)',
            rf_predicted_algorithm: 'facility_greedy_add',
            rf_confidence: 0.88,
            rf_fallback_used: false,
            rf_rationale: 'Random Forest selected Greedy Add.',
            deterministic_override: false,
            selection_rationale: 'All eligibility checks passed.',
            extracted_features: { num_facilities: 2, num_customers: 2 },
            feature_importance: { num_facilities: 0.5 },
            eligibility_checks: [
              {
                algorithm_id: 'facility_greedy_add',
                name: 'Greedy Add (Myopic Facility Opening)',
                algorithm_type: 'greedy',
                is_exact: false,
                eligible: true,
                rejection_reason: null,
                time_complexity: 'O(|F|^2 * |C|)',
                space_complexity: 'O(|F| + |C|)',
              },
            ],
            rejected_alternatives: [],
          },
        }),
      });
    });

    await page.on('request', (req) => {
      if (req.url().includes('/api/general-solver/solve')) solveCallCount += 1;
    });

    await page.route('**/api/general-solver/explain', async (route) => {
      explainCallCount += 1;
      const body = route.request().postDataJSON();
      const lang = body.language || 'en';
      if (lang === 'mr') {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            experiment_id: body.experiment_id,
            provenance_verified: true,
            explanation_available: false,
            language: 'mr',
            translation_failed: true,
            error_message: 'Simulated Marathi translation timeout',
          }),
        });
        return;
      }
      const payloads: Record<string, any> = {
        en: {
          experiment_id: body.experiment_id,
          provenance_verified: true,
          explanation_available: true,
          language: 'en',
          your_answer: 'Open one ambulance station at Location 2 to serve Area A and Area B for a total cost of 40.',
          recommended_solution: {
            summary_points: ['Open Location 2 (cost 40) covering Area A and Area B directly.'],
            key_metrics: [
              { label: 'Stations Opened', value: '1 of 2' },
              { label: 'Total Cost', value: '40' },
            ],
          },
          why_this_solution: 'Location 2 minimizes opening cost while placing ambulances beside both emergency zones.',
          what_this_means: 'Both emergency areas receive full coverage with minimum expenditure.',
          important_things_to_know: ['Feasible heuristic solution; global optimality is not mathematically proven.'],
          next_steps: ['Confirm site lease and ambulance bay readiness at Location 2.'],
          complexity_note: 'Greedy Add ran in sub-millisecond time.',
        },
        hi: {
          experiment_id: body.experiment_id,
          provenance_verified: true,
          explanation_available: true,
          language: 'hi',
          translated_from: 'en',
          your_answer: 'Area A और Area B को सेवा देने के लिए Location 2 पर एक एम्बुलेंस स्टेशन खोलें (कुल लागत 40)।',
          recommended_solution: {
            summary_points: ['Location 2 (लागत 40) खोलें जो Area A और Area B को कवर करता है।'],
            key_metrics: [{ label: 'कुल लागत', value: '40' }],
          },
          why_this_solution: 'Location 2 सबसे कम लागत में दोनों क्षेत्रों के पास है।',
          what_this_means: 'दोनों आपातकालीन क्षेत्रों को पूरा कवर मिलता है।',
          important_things_to_know: ['यह Heuristic Solution है और सभी शर्तें पूरी हैं।'],
          next_steps: ['Location 2 पर स्थल तैयार करें।'],
          complexity_note: 'Greedy Add सब-मिलीसेकंड में चला।',
        },
        hinglish: {
          experiment_id: body.experiment_id,
          provenance_verified: true,
          explanation_available: true,
          language: 'hinglish',
          translated_from: 'en',
          your_answer: 'Area A aur Area B ke liye Location 2 par ek ambulance station kholiye; total cost 40 hai.',
          recommended_solution: {
            summary_points: ['Location 2 (cost 40) open karein.'],
            key_metrics: [{ label: 'Total Cost', value: '40' }],
          },
          why_this_solution: 'Location 2 sabse kam cost mein dono zones ke bilkul paas hai.',
          what_this_means: 'Dono areas ko minimum budget mein coverage milti hai.',
          important_things_to_know: ['Yeh Heuristic Solution hai; constraints satisfied hain.'],
          next_steps: ['Location 2 par readiness check karein.'],
          complexity_note: 'Greedy Add sub-millisecond mein run hua.',
        },
      };
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(payloads[lang] || payloads.en),
      });
    });

    await page.goto('/');
    await page.click('nav >> text=General Solver');
    await page.click('button:has-text("Ambulance Stations (Facility)")');
    await page.click('button:has-text("Analyze Problem")');
    await expect(page.locator('button:has-text("Execute Solution")')).toBeVisible({ timeout: 7000 });
    await page.locator('label:has-text("Auto-explain with Qwen3") input').uncheck();
    await page.click('button:has-text("Execute Solution")');

    await expect(page.locator('text=40.00').first()).toBeVisible({ timeout: 7000 });
    expect(await page.locator('[data-testid^="trace-step-"]').count()).toBeGreaterThan(1);
    await expect(page.locator('[data-testid="general-solver-result-visualizer"] canvas')).toBeVisible();
    await page.click('button:has-text("Explain / Refresh with Qwen3")');

    // Verify human-centric sections A-F
    await expect(page.locator('text=A. Your Answer')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Open one ambulance station at Location 2')).toBeVisible();
    await expect(page.locator('text=B. Recommended Solution')).toBeVisible();
    await expect(page.locator('text=C. Why This Solution?')).toBeVisible();
    await expect(page.locator('text=D. What This Means in Real Life')).toBeVisible();
    await expect(page.locator('text=E. Important Things to Know')).toBeVisible();
    await expect(page.locator('text=F. What Should You Do Next?')).toBeVisible();

    // Switch to Hindi & Hinglish preserving numeric 40 and never re-running solver
    await page.click('button[data-lang="hi"]');
    await expect(page.locator('text=Location 2 पर एक एम्बुलेंस स्टेशन खोलें')).toBeVisible({ timeout: 7000 });
    await page.click('button[data-lang="hinglish"]');
    await expect(page.locator('text=Location 2 par ek ambulance station kholiye')).toBeVisible({ timeout: 7000 });

    // Switching back to cached English invokes ZERO extra /explain calls
    const countBeforeEn = explainCallCount;
    await page.click('button[data-lang="en"]');
    await expect(page.locator('text=Open one ambulance station at Location 2')).toBeVisible();
    expect(explainCallCount).toBe(countBeforeEn);

    // Simulated Marathi failure retains English explanation & shows fallback notice
    await page.click('button[data-lang="mr"]');
    await expect(page.locator('text=Retaining the verified English explanation')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Open one ambulance station at Location 2')).toBeVisible();
    expect(solveCallCount).toBe(1);

    // Download Report triggers a comprehensive plain-text (.txt) download without re-running solver
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('button:has-text("Download Report (.txt)")'),
    ]);
    expect(download.suggestedFilename()).toMatch(/^optiforge-facility_location-.*-en-report\.txt$/);
    const fs = await import('fs');
    const dlPath = await download.path();
    const content = dlPath ? fs.readFileSync(dlPath, 'utf-8') : '';
    expect(content).toContain('OPTIFORGE — OPTIMIZATION SOLUTION REPORT');
    expect(content).toContain('A. YOUR ANSWER');
    expect(content).toContain('B. RECOMMENDED SOLUTION');
    expect(content).toContain('3. ADAPTIVE ALGORITHM SELECTION & ELIGIBILITY AUDIT');
    expect(content).toContain('5. VERIFIED INSTANCE, COMPUTED SOLUTION & VALIDATION DETAILS');
    expect(content).not.toContain('```');

    // Verify PDF (.pdf) download produces a valid %PDF document
    const [pdfDownload] = await Promise.all([
      page.waitForEvent('download'),
      page.click('button:has-text("Download PDF (.pdf)")'),
    ]);
    expect(pdfDownload.suggestedFilename()).toMatch(/^optiforge-facility_location-.*-report\.pdf$/);
    const pdfPath = await pdfDownload.path();
    const pdfHeader = pdfPath ? fs.readFileSync(pdfPath).subarray(0, 5).toString('ascii') : '';
    expect(pdfHeader).toBe('%PDF-');

    // Verify JSON (.json) download produces valid structured JSON
    const [jsonDownload] = await Promise.all([
      page.waitForEvent('download'),
      page.click('button:has-text("Download JSON (.json)")'),
    ]);
    expect(jsonDownload.suggestedFilename()).toMatch(/^optiforge-facility_location-.*-report\.json$/);
    const jsonPath = await jsonDownload.path();
    const parsedJson = jsonPath ? JSON.parse(fs.readFileSync(jsonPath, 'utf-8')) : null;
    expect(parsedJson?.problem_id).toBe('facility_location');
    expect(parsedJson?.objective_value).toBe(40);
    expect(solveCallCount).toBe(1);
  });

  test('Launch Laboratory opens all 10 3D/2D model cards and Lab visualizers switch 3D/2D without errors', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto('/');
    await expect(page.locator('text=Choose How You Want to Start')).toBeVisible({ timeout: 7000 });
    await expect(page.locator('text=Live Model Preview')).toBeVisible();
    await expect(page.locator('canvas')).toHaveCount(1);
    await page.click('button:has-text("0/1 Knapsack")');
    await expect(page.locator('text=Max Value')).toBeVisible();
    await page.click('button:has-text("Delivery Van")');
    await expect(page.locator('text=Held-Karp / 2-Opt')).toBeVisible();

    await expect(page.locator('[data-testid="workspace-card-general-solver"]')).toBeVisible();
    await expect(page.locator('[data-testid="workspace-card-laboratory"]')).toBeVisible();
    await expect(page.locator('[data-testid^="model-card-"]')).toHaveCount(0);

    // Verify General Solver button opens General Problem Solver
    await page.click('button:has-text("Open General Problem Solver")');
    await expect(page.locator('h1')).toContainText('General Problem Solver', { timeout: 7000 });
    await page.click('nav >> text=Overview');

    // Verify Launch Laboratory opens the 10 Problem Models gallery (NOT directly Knapsack workspace)
    await page.click('button:has-text("Launch Laboratory")');
    await expect(page.locator('h1')).toContainText('Problem Models', { timeout: 7000 });

    const cards = page.locator('[data-testid^="model-card-"]');
    await expect(cards).toHaveCount(10, { timeout: 7000 });

    // Every one of the 10 cards renders a visible high-DPI canvas preview
    const cardCanvases = page.locator('[data-testid^="model-card-"] canvas');
    await expect(cardCanvases).toHaveCount(10);
    await expect(page.locator('[data-testid^="model-card-"] >> text=Interactive 3D')).toHaveCount(10);

    // Toggle global view between 2D Blueprints and 3D Models
    await page.click('button:has-text("All 2D")');
    await expect(page.locator('[data-testid^="model-card-"] >> text=2D Diagram')).toHaveCount(10);

    // Switch individual card back to 3D
    await page.click('[data-testid="model-card-knapsack"] button[aria-label="0/1 Knapsack 3D View"]');
    await expect(page.locator('[data-testid="model-card-knapsack"] >> text=Interactive 3D')).toBeVisible();

    // Restore All 3D and launch 0/1 Knapsack into Lab workspace to verify 2D <-> 3D switching
    await page.click('button:has-text("All 3D")');
    await expect(page.locator('[data-testid^="model-card-"] >> text=Interactive 3D')).toHaveCount(10);

    await page.locator('[data-testid="model-card-knapsack"] button:has-text("Open Model")').click();
    await expect(page.locator('button:has-text("3D View")')).toBeVisible({ timeout: 7000 });
    await page.click('button:has-text("3D View")');
    await expect(page.locator('text=Interactive 3D View — drag canvas to rotate perspective')).toBeVisible();
    await expect(page.locator('canvas')).toBeVisible();

    // Switch back cleanly to 2D View, then return to All Problem Models gallery
    await page.click('button:has-text("2D View")');
    await expect(page.locator('text=Capacity Utilization')).toBeVisible();
    await page.click('button:has-text("All Problem Models")');
    await expect(cards).toHaveCount(10);

    expect(errors).toEqual([]);
  });

});
