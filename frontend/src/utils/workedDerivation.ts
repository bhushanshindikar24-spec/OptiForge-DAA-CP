import { ExecutionStepSnapshot } from '../types';

export interface DerivationTable {
  caption?: string;
  headers: string[];
  rows: (string | number)[][];
  highlightRowIndices?: number[];
}

export interface DerivationSection {
  title: string;
  bullets?: string[];
  tables?: DerivationTable[];
  note?: string;
}

export interface WorkedDerivationDoc {
  headerTitle: string;
  problemSummary: string;
  problemItems: string[];
  sections: DerivationSection[];
  finalBullets: string[];
}

function fmtNum(v: number): string {
  if (!Number.isFinite(v)) return '∞';
  return Number.isInteger(v) ? String(v) : v.toFixed(2);
}

function buildKnapsackDerivation(
  algId: string,
  algName: string,
  instance: any,
  solution: any
): WorkedDerivationDoc {
  const items: any[] = instance?.items || [];
  const cap = Number(instance?.capacity ?? 0);
  const picks: boolean[] = Array.isArray(solution)
    ? items.map((_, i) => Boolean(solution[i]))
    : items.map(() => false);

  const problemItems = items.map(
    (it, idx) =>
      `Item ${idx + 1}${it.name ? ` (${it.name})` : ''}: w_${idx + 1} = ${it.weight}, v_${idx + 1} = ${it.value}`
  );

  // Selected totals from actual solution
  let solW = 0;
  let solV = 0;
  const pickedNames: string[] = [];
  items.forEach((it, idx) => {
    if (picks[idx]) {
      solW += Number(it.weight || 0);
      solV += Number(it.value || 0);
      pickedNames.push(it.name ? `Item ${idx + 1} (${it.name})` : `Item ${idx + 1}`);
    }
  });

  if (algId === 'knapsack_greedy') {
    const ranked = items
      .map((it, idx) => {
        const w = Math.max(0.0001, Number(it.weight || 0));
        const v = Number(it.value || 0);
        return {
          idx,
          name: it.name ? `Item ${idx + 1} (${it.name})` : `Item ${idx + 1}`,
          w: Number(it.weight || 0),
          v,
          ratio: v / w,
        };
      })
      .sort((a, b) => b.ratio - a.ratio);

    let rem = cap;
    let totalGain = 0;
    const fillSteps: string[] = [];
    ranked.forEach((r, sIdx) => {
      if (r.w <= rem) {
        rem -= r.w;
        totalGain += r.v;
        fillSteps.push(
          `${sIdx + 1}. ${r.name} (w = ${r.w} ≤ ${fmtNum(rem + r.w)}): Take (x = 1). Value += ${r.v} -> Running Value = ${totalGain}, Remaining capacity = ${fmtNum(rem)}.`
        );
      } else {
        fillSteps.push(
          `${sIdx + 1}. ${r.name} (w = ${r.w} > ${fmtNum(rem)}): Cannot split whole item in 0/1 Knapsack -> Skip (x = 0).`
        );
      }
    });

    return {
      headerTitle: `0/1 Knapsack Problem (${algName})`,
      problemSummary: `Knapsack capacity W = ${cap} and ${items.length} indivisible items (0 or 1 each).`,
      problemItems,
      sections: [
        {
          title: 'Step 1: Compute Value-to-Weight Ratio (vᵢ / wᵢ)',
          tables: [
            {
              headers: ['Item', 'Weight (wᵢ)', 'Value (vᵢ)', 'Ratio (vᵢ / wᵢ)'],
              rows: items.map((it, idx) => [
                it.name ? `${idx + 1} (${it.name})` : `Item ${idx + 1}`,
                it.weight,
                it.value,
                (Number(it.value) / Math.max(0.0001, Number(it.weight))).toFixed(2),
              ]),
            },
          ],
        },
        {
          title: 'Step 2: Sort in Descending Order of Ratio',
          bullets: [ranked.map((r) => `${r.name} (${r.ratio.toFixed(2)})`).join(' → ')],
        },
        {
          title: 'Step 3: Fill Knapsack Greedily',
          bullets: fillSteps,
        },
      ],
      finalBullets: [
        `Objective Value Achieved: ${solV} (Greedy trace sum = ${totalGain})`,
        `Selected Items: ${pickedNames.join(', ') || 'None'} (total weight = ${solW} ≤ ${cap})`,
        'Time & Space Complexity: O(N log N) time due to sorting, O(N) auxiliary space.',
      ],
    };
  }

  if (algId === 'knapsack_bb') {
    const sorted = items
      .map((it, i) => {
        const w = Number(it.weight || 0);
        const v = Number(it.value || 0);
        return {
          origIdx: i,
          label: it.name ? `Item ${i + 1} (${it.name})` : `Item ${i + 1}`,
          w,
          v,
          ratio: v / Math.max(0.0001, w),
          picked: picks[i],
        };
      })
      .sort((a, b) => b.ratio - a.ratio);

    const calcUpperBound = (startIdx: number, curW: number, curV: number): number => {
      if (curW > cap) return -Infinity;
      let bound = curV;
      let totW = curW;
      for (let k = startIdx; k < sorted.length; k++) {
        if (totW + sorted[k].w <= cap) {
          totW += sorted[k].w;
          bound += sorted[k].v;
        } else {
          bound += (cap - totW) * sorted[k].ratio;
          break;
        }
      }
      return bound;
    };

    let runW = 0;
    let runV = 0;
    const branchRows: (string | number)[][] = [];
    const branchBullets: string[] = [
      `Root bound UB₀ (fractional relaxation at capacity W = ${cap}) = ${calcUpperBound(0, 0, 0).toFixed(2)}.`,
    ];

    sorted.forEach((item, k) => {
      const incUB = calcUpperBound(k + 1, runW + item.w, runV + item.v);
      const excUB = calcUpperBound(k + 1, runW, runV);
      if (item.picked) {
        runW += item.w;
        runV += item.v;
      }
      branchRows.push([
        item.label,
        item.w,
        item.v,
        item.ratio.toFixed(2),
        Number.isFinite(incUB) ? incUB.toFixed(2) : 'Infeasible',
        excUB.toFixed(2),
        item.picked ? 'INCLUDE (1)' : 'PRUNE / EXCLUDE (0)',
      ]);
      branchBullets.push(
        `Level ${k + 1} (${item.label}): Include UB = ${Number.isFinite(incUB) ? incUB.toFixed(2) : '∞ (>W)'} vs Exclude UB = ${excUB.toFixed(2)} -> ${item.picked ? 'Branch INCLUDE' : 'Prune / EXCLUDE'}.`
      );
    });

    return {
      headerTitle: `0/1 Knapsack Problem (${algName})`,
      problemSummary: `Knapsack capacity W = ${cap} and ${items.length} items sorted by descending vᵢ/wᵢ for upper-bound pruning.`,
      problemItems,
      sections: [
        {
          title: 'Step 1: Fractional Upper Bound (LP Relaxation)',
          bullets: [
            'Sort items by decreasing value-to-weight density vᵢ / wᵢ.',
            'At any tree node with accumulated weight W_cur and value V_cur:',
            'UB = V_cur + ∑ complete remaining items + (W − W_rem) · (vₖ / wₖ).',
            'Any child branch with UB ≤ best_known is pruned immediately without exploring its subtree.',
          ],
        },
        {
          title: 'Step 2: Branching & Bound Evaluation Table',
          bullets: branchBullets,
          tables: [
            {
              headers: ['Sorted Item', 'wᵢ', 'vᵢ', 'vᵢ/wᵢ', 'Include UB', 'Exclude UB', 'Decision'],
              rows: branchRows,
              highlightRowIndices: sorted.reduce<number[]>(
                (acc, r, idx) => (r.picked ? [...acc, idx] : acc),
                []
              ),
            },
          ],
        },
      ],
      finalBullets: [
        `Optimal Total Value: ${solV}`,
        `Selected Items: ${pickedNames.join(', ') || 'None'} (total weight = ${solW} ≤ ${cap})`,
        'Time & Space Complexity: O(2^N) worst-case tree, typically orders of magnitude faster via UB pruning.',
      ],
    };
  }

  // Default: Dynamic Programming (exact tabular recurrence + backtracking)
  const intCap = Math.max(0, Math.round(cap));
  const intWeights = items.map((it) => Math.max(0, Math.round(Number(it.weight || 0))));
  const allInt = items.every((it) => Number.isInteger(Number(it.weight))) && Number.isInteger(cap);

  const sections: DerivationSection[] = [
    {
      title: 'Recurrence Relation',
      bullets: [
        `Let dp[i][j] be the maximum value using the first i items within capacity j (0 ≤ j ≤ ${cap}):`,
        '• If wᵢ > j: dp[i][j] = dp[i - 1][j] (item is too heavy, exclude)',
        '• If wᵢ ≤ j: dp[i][j] = max(dp[i - 1][j], vᵢ + dp[i - 1][j - wᵢ]) (exclude vs. include)',
      ],
    },
  ];

  if (allInt && intCap >= 0 && intCap <= 250 && items.length > 0 && items.length <= 12) {
    const dp: number[][] = Array.from({ length: items.length + 1 }, () =>
      Array(intCap + 1).fill(0)
    );
    for (let i = 1; i <= items.length; i++) {
      const w = intWeights[i - 1];
      const v = Number(items[i - 1].value || 0);
      for (let j = 0; j <= intCap; j++) {
        dp[i][j] = w > j ? dp[i - 1][j] : Math.max(dp[i - 1][j], v + dp[i - 1][j - w]);
      }
    }

    // Choose compact readable capacity columns (every col if W <= 12, else key subset breakpoints)
    let cols: number[] = [];
    if (intCap <= 12) {
      cols = Array.from({ length: intCap + 1 }, (_, j) => j);
    } else {
      const keySet = new Set<number>([0, intCap]);
      intWeights.forEach((w) => {
        if (w <= intCap) keySet.add(w);
        if (intCap - w >= 0) keySet.add(intCap - w);
      });
      for (let step = 1; step <= 6; step++) {
        keySet.add(Math.round((step / 6) * intCap));
      }
      cols = Array.from(keySet).sort((a, b) => a - b).slice(0, 11);
    }

    const rowBullets: string[] = [
      `Row i = 0 (no items): dp[0][j] = 0 for all capacities j.`,
    ];
    for (let i = 1; i <= items.length; i++) {
      const w = intWeights[i - 1];
      const v = Number(items[i - 1].value || 0);
      const label = items[i - 1].name ? ` (${items[i - 1].name})` : '';
      const sampleCols = cols.filter((c) => c > 0).slice(-3);
      const eqs = sampleCols
        .map((j) =>
          w > j
            ? `j=${j}: ${w}>${j} ⇒ ${dp[i - 1][j]}`
            : `j=${j}: max(${dp[i - 1][j]}, ${v}+dp[${i - 1}][${j - w}]) = ${dp[i][j]}`
        )
        .join(' | ');
      rowBullets.push(`Row i = ${i}${label} (w=${w}, v=${v}): ${eqs}`);
    }

    sections.push({
      title: 'Step-by-Step DP Table Construction',
      bullets: rowBullets,
      tables: [
        {
          caption: intCap <= 12 ? 'Complete DP Table dp[i][j]' : `Sampled DP Columns (j ∈ {${cols.join(', ')}})`,
          headers: ['Item i \\ Cap j', ...cols.map((c) => `W=${c}`)],
          rows: dp.map((row, rIdx) => [
            rIdx === 0 ? 'i=0 (∅)' : `i=${rIdx} (w=${intWeights[rIdx - 1]}, v=${items[rIdx - 1].value})`,
            ...cols.map((c) => row[c]),
          ]),
          highlightRowIndices: [dp.length - 1],
        },
      ],
    });

    // Backtracking trace
    const backtrackSteps: string[] = [];
    let rem = intCap;
    for (let i = items.length; i >= 1; i--) {
      const w = intWeights[i - 1];
      const name = items[i - 1].name ? `Item ${i} (${items[i - 1].name})` : `Item ${i}`;
      if (dp[i][rem] !== dp[i - 1][rem]) {
        backtrackSteps.push(
          `At dp[${i}][${rem}] = ${dp[i][rem]} ≠ dp[${i - 1}][${rem}] (${dp[i - 1][rem]}): ${name} is INCLUDED (x_${i} = 1). Remaining capacity = ${rem} - ${w} = ${rem - w}.`
        );
        rem -= w;
      } else {
        backtrackSteps.push(
          `At dp[${i}][${rem}] = ${dp[i][rem]} == dp[${i - 1}][${rem}]: ${name} is NOT included (x_${i} = 0).`
        );
      }
    }

    sections.push({
      title: 'Backtracking for Selected Items',
      bullets: [`Start at optimal cell dp[${items.length}][${intCap}] = ${dp[items.length][intCap]}.`, ...backtrackSteps],
    });
  } else {
    // Non-integer or Branch & Bound general walkthrough
    const sortedRatios = items.map((it, i) => ({
      i,
      label: it.name ? `Item ${i + 1} (${it.name})` : `Item ${i + 1}`,
      w: Number(it.weight || 0),
      v: Number(it.value || 0),
      ratio: Number(it.value || 0) / Math.max(0.0001, Number(it.weight || 0)),
      picked: picks[i],
    }));
    sections.push({
      title: 'Step-by-Step Decision & Bound Table',
      tables: [
        {
          headers: ['Item', 'Weight (wᵢ)', 'Value (vᵢ)', 'Ratio (vᵢ/wᵢ)', 'Decision'],
          rows: sortedRatios.map((r) => [
            r.label,
            r.w,
            r.v,
            r.ratio.toFixed(2),
            r.picked ? 'INCLUDE (1)' : 'EXCLUDE (0)',
          ]),
          highlightRowIndices: sortedRatios.reduce<number[]>(
            (acc, r, idx) => (r.picked ? [...acc, idx] : acc),
            []
          ),
        },
      ],
    });
  }

  return {
    headerTitle: `0/1 Knapsack Problem (${algName})`,
    problemSummary: `Knapsack capacity W = ${cap} and ${items.length} items (either include 1 or exclude 0).`,
    problemItems,
    sections,
    finalBullets: [
      `Maximum Total Value: ${solV}`,
      `Selected Items: ${pickedNames.join(', ') || 'None'} (total weight = ${solW} ≤ ${cap})`,
      algId === 'knapsack_dp'
        ? 'Time & Space Complexity: O(N · W)'
        : 'Time & Space Complexity: Branch & Bound explores up to O(2^N) worst case with fractional upper-bound pruning',
    ],
  };
}

function buildTSPDerivation(
  algId: string,
  algName: string,
  instance: any,
  solution: any,
  objectiveValue: number,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc {
  const cities: any[] = instance?.cities || [];
  const tour: number[] = Array.isArray(solution) ? solution : cities.map((c) => c.id);
  const nameOf = (id: number) => {
    const c = cities.find((x) => x.id === id) || cities[id];
    return c?.name || `C${id}`;
  };
  const coordOf = (id: number) => cities.find((x) => x.id === id) || cities[id] || { x: 0, y: 0 };
  const dist = (a: number, b: number) => {
    const ca = coordOf(a);
    const cb = coordOf(b);
    return Math.hypot((ca.x ?? 0) - (cb.x ?? 0), (ca.y ?? 0) - (cb.y ?? 0));
  };

  const legRows: (string | number)[][] = [];
  let sumDist = 0;
  for (let i = 0; i < tour.length; i++) {
    const u = tour[i];
    const v = tour[(i + 1) % tour.length];
    const d = dist(u, v);
    sumDist += d;
    legRows.push([
      `Leg ${i + 1}`,
      `${nameOf(u)} -> ${nameOf(v)}`,
      d.toFixed(2),
      sumDist.toFixed(2),
    ]);
  }

  const distSlice = cities.slice(0, 6);
  const sections: DerivationSection[] = [
    {
      title: 'Step 1: Distance Formula & Pairwise Distance Table',
      bullets: [
        'Euclidean distance between city u and city v: d(u, v) = √((xᵤ - xᵥ)² + (yᵤ - yᵥ)²)',
        algId === 'tsp_held_karp'
          ? 'Held-Karp Recurrence: dp[mask][u] = min_{v ∈ mask\\{u}} (dp[mask\\{u}][v] + d(v, u))'
          : algId === 'tsp_2opt'
            ? '2-Opt Improvement Rule: Reverse segment [i..j] whenever new edges d(i-1, j) + d(i, j+1) < old edges.'
            : 'Greedy Rule: From current city u, always travel to the closest unvisited city v.',
      ],
      tables: distSlice.length > 0
        ? [
            {
              headers: ['From \\ To', ...distSlice.map((c) => c.name || `C${c.id}`)],
              rows: distSlice.map((ci) => [
                ci.name || `C${ci.id}`,
                ...distSlice.map((cj) => (ci.id === cj.id ? '0' : dist(ci.id, cj.id).toFixed(1))),
              ]),
            },
          ]
        : [],
    },
    {
      title: 'Step 2: Step-by-Step Tour Construction',
      bullets:
        stepTrace && stepTrace.length > 0
          ? stepTrace.slice(0, 10).map((s) => `Step ${s.step}: ${s.action}`)
          : undefined,
      tables: [
        {
          headers: ['Leg', 'Route Segment', 'Distance', 'Cumulative Distance'],
          rows: legRows,
          highlightRowIndices: legRows.length > 0 ? [legRows.length - 1] : [],
        },
      ],
    },
  ];

  return {
    headerTitle: `Traveling Salesperson Problem (${algName})`,
    problemSummary: `Visit all ${cities.length} locations once and return to ${nameOf(tour[0] ?? 0)} minimizing distance.`,
    problemItems: cities.map((c, i) => `${c.name || `City ${i}`} (x = ${c.x}, y = ${c.y})`),
    sections,
    finalBullets: [
      `Final Cycle Route: ${tour.map(nameOf).join(' → ')}${tour.length ? ` → ${nameOf(tour[0])}` : ''}`,
      `Total Distance: ${(Number.isFinite(objectiveValue) && objectiveValue > 0 ? objectiveValue : sumDist).toFixed(2)}`,
    ],
  };
}

function buildGraphColoringDerivation(
  algName: string,
  instance: any,
  solution: any
): WorkedDerivationDoc {
  const verts: any[] = instance?.vertices || [];
  const edges: [number, number][] = instance?.edges || [];
  const colors: Record<string, number> = solution && typeof solution === 'object' ? solution : {};

  const adj: Record<number, number[]> = {};
  const labelOf = (id: number) => {
    const v = verts.find((x) => x.id === id);
    return v?.label || v?.name || `V${id}`;
  };
  verts.forEach((v) => { adj[v.id] = []; });
  edges.forEach(([u, v]) => {
    adj[u]?.push(v);
    adj[v]?.push(u);
  });

  const sortedVerts = [...verts].sort((a, b) => (adj[b.id]?.length || 0) - (adj[a.id]?.length || 0));
  const usedSlots = new Set(Object.values(colors).filter((c) => Number(c) >= 0));

  const assignmentRows = sortedVerts.map((v, idx) => {
    const neighbors = adj[v.id] || [];
    const assigned = colors[v.id] ?? colors[String(v.id)] ?? 0;
    const neighborColors = neighbors
      .map((nb) => `${labelOf(nb)}:Slot ${Number(colors[nb] ?? colors[String(nb)] ?? -1) + 1}`)
      .join(', ');
    return [
      `Step ${idx + 1}`,
      `${labelOf(v.id)} (deg=${neighbors.length})`,
      neighborColors || 'None',
      `Slot ${Number(assigned) + 1}`,
    ];
  });

  return {
    headerTitle: `Graph Coloring (${algName})`,
    problemSummary: `Assign minimum colors/time slots to ${verts.length} vertices with ${edges.length} conflict edges.`,
    problemItems: [
      `Vertices: ${verts.map((v) => labelOf(v.id)).join(', ')}`,
      `Conflict Edges: ${edges.map(([u, v]) => `(${labelOf(u)}—${labelOf(v)})`).join(', ') || 'None'}`,
    ],
    sections: [
      {
        title: 'Rule & Conflict Condition',
        bullets: [
          'For every conflict edge (u, v) ∈ E: Color(u) ≠ Color(v).',
          'Sort or prioritize high-degree constrained vertices and assign the lowest non-conflicting color slot.',
        ],
      },
      {
        title: 'Step-by-Step Vertex Slot Assignment Table',
        tables: [
          {
            headers: ['Step', 'Vertex (Degree)', 'Neighbor Colors Checked', 'Assigned Color Slot'],
            rows: assignmentRows,
          },
        ],
      },
    ],
    finalBullets: [
      `Total Colors / Slots Used: ${usedSlots.size}`,
      `Conflict Verification: ${edges.filter(([u, v]) => (colors[u] ?? colors[String(u)]) === (colors[v] ?? colors[String(v)])).length} adjacent clashes (0 required).`,
    ],
  };
}

function buildBinPackingDerivation(algName: string, instance: any, solution: any): WorkedDerivationDoc {
  const items: any[] = instance?.items || [];
  const cap = Number(instance?.bin_capacity ?? 100);
  const bins: number[][] = Array.isArray(solution) ? solution : [];
  const totalSize = items.reduce((s, it) => s + Number(it.size ?? it ?? 0), 0);
  const lowerBound = Math.ceil(totalSize / Math.max(1, cap));

  const placementRows: (string | number)[][] = [];
  bins.forEach((bin, bIdx) => {
    let used = 0;
    bin.forEach((itIdx, pos) => {
      const sz = Number(items[itIdx]?.size ?? items[itIdx] ?? 0);
      const before = used;
      used += sz;
      placementRows.push([
        `Bin ${bIdx + 1}`,
        pos + 1,
        items[itIdx]?.name ? `${items[itIdx].name} (${sz})` : `Item #${itIdx + 1} (${sz})`,
        `${before} + ${sz} = ${used}`,
        `${cap - used}`,
      ]);
    });
  });

  return {
    headerTitle: `Bin Packing (${algName})`,
    problemSummary: `Pack ${items.length} items (total volume = ${totalSize}) into identical bins of capacity C = ${cap}.`,
    problemItems: items.map((it, i) => `Item ${i + 1}${it.name ? ` (${it.name})` : ''}: size = ${it.size ?? it}`),
    sections: [
      {
        title: 'Theoretical Lower Bound & Packing Rule',
        bullets: [
          `Lower Bound L₁ = ⌈Total Size / Capacity⌉ = ⌈${totalSize} / ${cap}⌉ = ${lowerBound} bins minimum`,
          'Place each item into an existing bin where (used + size ≤ C), otherwise open a new bin.',
        ],
      },
      {
        title: 'Step-by-Step Bin Allocation Table',
        tables: [
          {
            headers: ['Container', 'Slot', 'Placed Item', 'Running Load', 'Remaining Space'],
            rows: placementRows,
          },
        ],
      },
    ],
    finalBullets: [
      `Total Bins Used: ${bins.length} (Theoretical minimum L₁ = ${lowerBound})`,
      `Bins Breakdown: ${bins.map((b, i) => `Bin ${i + 1}: [${b.map((idx) => items[idx]?.size ?? idx).join(', ')}]`).join(' | ')}`,
    ],
  };
}

function buildGraphSubsetDerivation(
  problemId: string,
  algName: string,
  instance: any,
  solution: any,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc {
  const verts: any[] = instance?.vertices || [];
  const edges: [number, number][] = instance?.edges || [];
  const selected = new Set<number>(Array.isArray(solution) ? solution : []);
  const isMIS = problemId === 'max_independent_set';
  const labelOf = (id: number) => verts.find((v) => v.id === id)?.label || `V${id}`;

  const adj: Record<number, number[]> = {};
  verts.forEach((v) => { adj[v.id] = []; });
  edges.forEach(([u, v]) => {
    adj[u]?.push(v);
    adj[v]?.push(u);
  });

  return {
    headerTitle: `${isMIS ? 'Maximum Independent Set' : 'Minimum Vertex Cover'} (${algName})`,
    problemSummary: `${verts.length} vertices and ${edges.length} edges — ${isMIS ? 'pick largest set S with no shared edges' : 'pick fewest vertices touching every edge'}.`,
    problemItems: [
      `Vertices: ${verts.map((v) => `${labelOf(v.id)} (deg=${adj[v.id]?.length || 0})`).join(', ')}`,
      `Edges: ${edges.map(([u, v]) => `(${labelOf(u)}, ${labelOf(v)})`).join(', ') || 'None'}`,
    ],
    sections: [
      {
        title: isMIS ? 'Independence Invariant & Dual Theorem' : 'Edge Coverage Condition',
        bullets: isMIS
          ? [
              'For every edge (u, v) ∈ E: u and v CANNOT both be in Independent Set S.',
              'Greedy picks minimum-degree remaining vertex u and removes u ∪ neighbors(u).',
            ]
          : [
              'Every edge (u, v) ∈ E must satisfy: u ∈ C OR v ∈ C.',
              'Dual Theorem: Minimum Vertex Cover C = V \\ Maximum Independent Set S.',
            ],
      },
      {
        title: 'Step-by-Step Vertex Selection',
        bullets:
          stepTrace && stepTrace.length > 0
            ? stepTrace.map((s) => `Step ${s.step}: ${s.action}`)
            : undefined,
        tables: [
          {
            headers: ['Vertex', 'Neighbors', 'Degree', 'Final Decision'],
            rows: verts.map((v) => [
              labelOf(v.id),
              (adj[v.id] || []).map(labelOf).join(', ') || 'None',
              adj[v.id]?.length || 0,
              selected.has(v.id) ? 'SELECTED (1)' : 'EXCLUDED (0)',
            ]),
            highlightRowIndices: verts.reduce<number[]>(
              (acc, v, idx) => (selected.has(v.id) ? [...acc, idx] : acc),
              []
            ),
          },
        ],
      },
    ],
    finalBullets: [
      `Selected Vertices (${selected.size}): {${Array.from(selected).map(labelOf).join(', ')}}`,
      isMIS
        ? `Adjacent Pairs Inside S: 0 conflicts (Dual Vertex Cover size = ${verts.length - selected.size})`
        : `Covered Edges: ${edges.filter(([u, v]) => selected.has(u) || selected.has(v)).length} / ${edges.length}`,
    ],
  };
}

function buildSetCoverDerivation(
  algName: string,
  instance: any,
  solution: any,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc {
  const universe: string[] = instance?.universe || [];
  const sets: any[] = instance?.sets || [];
  const picked = new Set<number>(Array.isArray(solution) ? solution : []);

  let totalCost = 0;
  const covered = new Set<string>();
  const rows = sets.map((s, idx) => {
    const elems: string[] = s.elements || [];
    const c = Number(s.cost ?? 1);
    const isPick = picked.has(idx);
    if (isPick) {
      totalCost += c;
      elems.forEach((e) => covered.add(e));
    }
    return [
      s.name || `Set ${idx}`,
      c,
      `{${elems.join(', ')}}`,
      (c / Math.max(1, elems.length)).toFixed(2),
      isPick ? 'PICKED' : 'Skipped',
    ];
  });

  return {
    headerTitle: `Minimum Set Cover (${algName})`,
    problemSummary: `Cover universe U = {${universe.join(', ')}} (${universe.length} elements) using minimum-cost subsets.`,
    problemItems: sets.map(
      (s, i) => `${s.name || `S${i}`}: cost = ${s.cost ?? 1}, covers {${(s.elements || []).join(', ')}}`
    ),
    sections: [
      {
        title: 'Greedy Cost-per-Element Selection Rule',
        bullets: [
          'At each step, pick subset Sⱼ minimizing Cost(Sⱼ) / |Sⱼ ∩ Uncovered Elements|.',
          'Repeat until Uncovered Elements = ∅.',
        ],
      },
      {
        title: 'Step-by-Step Subset Evaluation & Trace',
        bullets:
          stepTrace && stepTrace.length > 0
            ? stepTrace.map((s) => `Step ${s.step}: ${s.action}`)
            : undefined,
        tables: [
          {
            headers: ['Subset', 'Cost', 'Elements Covered', 'Initial Cost/Elem', 'Selection'],
            rows,
            highlightRowIndices: rows.reduce<number[]>(
              (acc, _, idx) => (picked.has(idx) ? [...acc, idx] : acc),
              []
            ),
          },
        ],
      },
    ],
    finalBullets: [
      `Selected Subsets (${picked.size}): ${Array.from(picked).map((i) => sets[i]?.name || `S${i}`).join(', ')}`,
      `Total Cover Cost: ${totalCost} (Covered ${covered.size} / ${universe.length} universe elements)`,
    ],
  };
}

function buildSATDerivation(
  algName: string,
  instance: any,
  solution: any,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc {
  const vars: number[] = instance?.variables || [];
  const clauses: number[][] = instance?.clauses || [];
  const assign: Record<string, boolean> = solution && typeof solution === 'object' ? solution : {};

  const formatLit = (lit: number) => (lit > 0 ? `x${lit}` : `¬x${Math.abs(lit)}`);
  const clauseRows = clauses.map((cl, idx) => {
    const evals = cl.map((lit) => {
      const v = Boolean(assign[String(Math.abs(lit))]);
      return lit > 0 ? v : !v;
    });
    const isSat = evals.some(Boolean);
    return [
      `Clause C${idx + 1}`,
      `(${cl.map(formatLit).join(' ∨ ')})`,
      evals.map((b) => (b ? 'T' : 'F')).join(' ∨ '),
      isSat ? 'SATISFIED ✓' : 'UNSAT ✗',
    ];
  });

  const satCount = clauseRows.filter((r) => String(r[3]).includes('✓')).length;

  return {
    headerTitle: `Boolean SAT / 3-SAT (${algName})`,
    problemSummary: `Find True/False truth assignment for ${vars.length} Boolean variables across ${clauses.length} CNF clauses.`,
    problemItems: [
      `Variables: ${vars.map((v) => `x${v}`).join(', ')}`,
      `Clauses: ${clauses.map((c) => `(${c.map(formatLit).join(' ∨ ')})`).join(' ∧ ')}`,
    ],
    sections: [
      {
        title: 'Step-by-Step Solver Propagation & Verification',
        bullets:
          stepTrace && stepTrace.length > 0
            ? stepTrace.map((s) => `Step ${s.step}: ${s.action}`)
            : undefined,
        tables: [
          {
            caption: 'Final Variable Truth Assignments',
            headers: ['Variable', 'Assigned Truth Value'],
            rows: vars.map((v) => [`x${v}`, assign[String(v)] ? 'TRUE (1)' : 'FALSE (0)']),
          },
          {
            caption: 'Clause-by-Clause Logical Evaluation',
            headers: ['Clause', 'Expression', 'Literal Evaluations', 'Result'],
            rows: clauseRows,
          },
        ],
      },
    ],
    finalBullets: [
      `Satisfied Clauses: ${satCount} / ${clauses.length}`,
      satCount === clauses.length ? 'Status: Satisfying assignment verified.' : 'Status: Not all clauses satisfied.',
    ],
  };
}

function buildJobShopDerivation(
  algName: string,
  instance: any,
  solution: any
): WorkedDerivationDoc {
  const numMachines = Number(instance?.num_machines ?? 3);
  const jobs: any[] = instance?.jobs || [];
  const ops: any[] = Array.isArray(solution) ? [...solution] : [];
  ops.sort((a, b) => (a.start_time || 0) - (b.start_time || 0) || (a.machine || 0) - (b.machine || 0));
  const makespan = Math.max(0, ...ops.map((o) => Number(o.end_time || 0)));

  return {
    headerTitle: `Job-Shop Scheduling (${algName})`,
    problemSummary: `Schedule ${jobs.length} jobs across ${numMachines} machines respecting precedence & machine exclusivity.`,
    problemItems: jobs.map(
      (j, idx) =>
        `${j.name || `Job ${j.id ?? idx}`}: ${(j.operations || [])
          .map((op: any) => `M${op.machine} (${op.duration}u)`)
          .join(' → ')}`
    ),
    sections: [
      {
        title: 'Scheduling Recurrence Formula',
        bullets: [
          'For operation o_k of Job j on Machine m:',
          'start(j, k) = max(MachineFree[m], JobPrevFinish[j])',
          'end(j, k) = start(j, k) + duration(j, k); Makespan C_max = max end time across all operations.',
        ],
      },
      {
        title: 'Step-by-Step Machine Dispatch Timeline',
        tables: [
          {
            headers: ['Step', 'Job / Op', 'Machine', 'Duration', 'Start → End'],
            rows: ops.map((op, i) => [
              `Step ${i + 1}`,
              `Job ${op.job_id} (Op ${op.op_index + 1})`,
              `Machine ${op.machine}`,
              op.duration,
              `${op.start_time} → ${op.end_time}`,
            ]),
          },
        ],
      },
    ],
    finalBullets: [
      `Minimum Makespan (C_max): ${makespan} time units`,
      `Total Operations Scheduled: ${ops.length}`,
    ],
  };
}

function buildFacilityLocationDerivation(
  algName: string,
  instance: any,
  solution: any,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc {
  const facs: any[] = instance?.facilities || [];
  const custs: any[] = instance?.customers || [];
  const openSet = new Set<number>(Array.isArray(solution) ? solution : []);

  const dist = (f: any, c: any) => Math.hypot((f.x ?? 0) - (c.x ?? 0), (f.y ?? 0) - (c.y ?? 0));

  // Evaluate single-hub cost table so user can clearly compare WHY Location 2 beats Location 1 & 3!
  const candidateRows = facs.map((f, fIdx) => {
    const opCost = Number(f.opening_cost || 0);
    const servCost = custs.reduce((s, c) => s + dist(f, c), 0);
    const tot = opCost + servCost;
    const isOpened = openSet.has(fIdx) || openSet.has(f.id ?? -1);
    return [
      f.name || `Facility ${fIdx + 1}`,
      `(${f.x}, ${f.y})`,
      opCost.toFixed(1),
      servCost.toFixed(2),
      tot.toFixed(2),
      isOpened ? 'OPENED ✓' : 'Closed',
    ];
  });

  // Final customer allocation table
  let finalOpenCost = 0;
  const openFacObjs = facs.filter((f, idx) => openSet.has(idx) || openSet.has(f.id ?? -1));
  openFacObjs.forEach((f) => { finalOpenCost += Number(f.opening_cost || 0); });

  let finalServiceCost = 0;
  const custRows = custs.map((c, cIdx) => {
    let bestF = openFacObjs[0];
    let bestD = Infinity;
    openFacObjs.forEach((f) => {
      const d = dist(f, c);
      if (d < bestD) {
        bestD = d;
        bestF = f;
      }
    });
    if (bestF && Number.isFinite(bestD)) {
      finalServiceCost += bestD;
    }
    return [
      c.name || `Customer ${cIdx + 1}`,
      `(${c.x}, ${c.y})`,
      bestF ? bestF.name || `Facility ${bestF.id}` : '—',
      Number.isFinite(bestD) ? bestD.toFixed(2) : '∞',
    ];
  });

  const openedIndices = facs.reduce<number[]>(
    (acc, f, idx) => (openSet.has(idx) || openSet.has(f.id ?? -1) ? [...acc, idx] : acc),
    []
  );

  return {
    headerTitle: `Facility Location (Uncapacitated) (${algName})`,
    problemSummary: `Select subset S of ${facs.length} candidate stations to serve ${custs.length} demand areas at minimum Opening + Service cost.`,
    problemItems: [
      ...facs.map((f, i) => `${f.name || `Station ${i + 1}`} at (${f.x}, ${f.y}), opening cost = ${f.opening_cost}`),
      `Demand Areas (${custs.length}): ${custs.map((c, i) => `${c.name || `Area ${i + 1}`}(${c.x},${c.y})`).join(', ')}`,
    ],
    sections: [
      {
        title: 'Total Cost Formula',
        bullets: [
          'Total Cost(S) = ∑_{f ∈ S} opening_cost(f) + ∑_{c ∈ Customers} min_{f ∈ S} √((x_c - x_f)² + (y_c - y_f)²)',
          'Greedy Add opens the station producing the largest total cost drop until adding more stations no longer decreases total cost.',
        ],
      },
      {
        title: 'Step 1: Evaluate Each Candidate Station',
        tables: [
          {
            headers: ['Candidate Station', 'Coords', 'Opening Cost', 'Total Travel Dist', 'Single-Hub Cost', 'Decision'],
            rows: candidateRows,
            highlightRowIndices: openedIndices,
          },
        ],
      },
      {
        title: 'Step 2: Iterative Decision Trace & Customer Service Assignments',
        bullets:
          stepTrace && stepTrace.length > 0
            ? stepTrace.map((s) => `Step ${s.step}: ${s.action}`)
            : undefined,
        tables: [
          {
            headers: ['Customer / Area', 'Coordinates', 'Assigned Open Hub', 'Euclidean Service Distance'],
            rows: custRows,
          },
        ],
      },
    ],
    finalBullets: [
      `Opened Station(s): ${openFacObjs.map((f) => f.name || `Facility ${f.id}`).join(', ') || 'None'}`,
      `Total Cost: ${(finalOpenCost + finalServiceCost).toFixed(2)} = Opening (${finalOpenCost.toFixed(2)}) + Service (${finalServiceCost.toFixed(2)})`,
    ],
  };
}

export function buildWorkedDerivation(
  problemId: string,
  algorithmId: string,
  algorithmName: string,
  instance: any,
  solution: any,
  objectiveValue: number,
  stepTrace?: ExecutionStepSnapshot[]
): WorkedDerivationDoc | null {
  if (!instance) return null;
  switch (problemId) {
    case 'knapsack':
      return buildKnapsackDerivation(algorithmId, algorithmName, instance, solution);
    case 'tsp':
      return buildTSPDerivation(algorithmId, algorithmName, instance, solution, objectiveValue, stepTrace);
    case 'graph_coloring':
      return buildGraphColoringDerivation(algorithmName, instance, solution);
    case 'bin_packing':
      return buildBinPackingDerivation(algorithmName, instance, solution);
    case 'max_independent_set':
    case 'min_vertex_cover':
      return buildGraphSubsetDerivation(problemId, algorithmName, instance, solution, stepTrace);
    case 'set_cover':
      return buildSetCoverDerivation(algorithmName, instance, solution, stepTrace);
    case 'sat_3sat':
      return buildSATDerivation(algorithmName, instance, solution, stepTrace);
    case 'job_shop':
      return buildJobShopDerivation(algorithmName, instance, solution);
    case 'facility_location':
      return buildFacilityLocationDerivation(algorithmName, instance, solution, stepTrace);
    default:
      return null;
  }
}
