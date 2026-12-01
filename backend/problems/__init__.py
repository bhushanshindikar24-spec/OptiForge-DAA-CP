from typing import Dict, List, Optional
from backend.core.base_problem import ProblemAdapter
from backend.core.base_algorithm import Algorithm

from backend.problems.knapsack import (
    KnapsackAdapter, KnapsackDPAlgorithm, KnapsackGreedyAlgorithm, KnapsackBranchAndBound
)
from backend.problems.tsp import (
    TSPAdapter, TSPNearestNeighbor, TSP2Opt, TSPHeldKarp
)
from backend.problems.graph_coloring import (
    GraphColoringAdapter, GreedyGraphColoring, BacktrackingGraphColoring, MinConflictsGraphColoring
)
from backend.problems.bin_packing import (
    BinPackingAdapter, FirstFitBinPacking, FirstFitDecreasingBinPacking, BestFitBinPacking
)
from backend.problems.max_independent_set import (
    MaxIndependentSetAdapter, GreedyMIS, BranchAndBoundMIS
)
from backend.problems.min_vertex_cover import (
    MinVertexCoverAdapter, MaximalMatching2ApproxMVC, GreedyDegreeMVC, BranchAndBoundMVC
)
from backend.problems.set_cover import (
    SetCoverAdapter, GreedySetCover, ExactBranchAndBoundSetCover
)
from backend.problems.sat_3sat import (
    BooleanSATAdapter, DPLLAlgorithm, WalkSATAlgorithm
)
from backend.problems.job_shop import (
    JobShopAdapter, PriorityRuleJobShop, LocalSearchJobShop
)
from backend.problems.facility_location import (
    FacilityLocationAdapter, GreedyAddFacilityLocation, LocalSearchFacilityLocation
)

class ProblemRegistry:
    def __init__(self):
        self._problems: Dict[str, ProblemAdapter] = {}
        self._algorithms: Dict[str, Dict[str, Algorithm]] = {}
        self._register_defaults()

    def _register_defaults(self):
        # 1. Knapsack
        knapsack = KnapsackAdapter()
        self.register_problem(knapsack)
        self.register_algorithm("knapsack", KnapsackDPAlgorithm())
        self.register_algorithm("knapsack", KnapsackBranchAndBound())
        self.register_algorithm("knapsack", KnapsackGreedyAlgorithm())

        # 2. TSP
        tsp = TSPAdapter()
        self.register_problem(tsp)
        self.register_algorithm("tsp", TSPHeldKarp())
        self.register_algorithm("tsp", TSP2Opt())
        self.register_algorithm("tsp", TSPNearestNeighbor())

        # 3. Graph Coloring
        gc = GraphColoringAdapter()
        self.register_problem(gc)
        self.register_algorithm("graph_coloring", GreedyGraphColoring())
        self.register_algorithm("graph_coloring", BacktrackingGraphColoring())
        self.register_algorithm("graph_coloring", MinConflictsGraphColoring())

        # 4. Bin Packing
        bp = BinPackingAdapter()
        self.register_problem(bp)
        self.register_algorithm("bin_packing", FirstFitDecreasingBinPacking())
        self.register_algorithm("bin_packing", BestFitBinPacking())
        self.register_algorithm("bin_packing", FirstFitBinPacking())

        # 5. Maximum Independent Set
        mis = MaxIndependentSetAdapter()
        self.register_problem(mis)
        self.register_algorithm("max_independent_set", BranchAndBoundMIS())
        self.register_algorithm("max_independent_set", GreedyMIS())

        # 6. Minimum Vertex Cover
        mvc = MinVertexCoverAdapter()
        self.register_problem(mvc)
        self.register_algorithm("min_vertex_cover", MaximalMatching2ApproxMVC())
        self.register_algorithm("min_vertex_cover", BranchAndBoundMVC())
        self.register_algorithm("min_vertex_cover", GreedyDegreeMVC())

        # 7. Set Cover
        sc = SetCoverAdapter()
        self.register_problem(sc)
        self.register_algorithm("set_cover", GreedySetCover())
        self.register_algorithm("set_cover", ExactBranchAndBoundSetCover())

        # 8. Boolean SAT
        sat = BooleanSATAdapter()
        self.register_problem(sat)
        self.register_algorithm("sat_3sat", DPLLAlgorithm())
        self.register_algorithm("sat_3sat", WalkSATAlgorithm())

        # 9. Job Shop
        js = JobShopAdapter()
        self.register_problem(js)
        self.register_algorithm("job_shop", PriorityRuleJobShop("SPT"))
        self.register_algorithm("job_shop", PriorityRuleJobShop("LPT"))
        self.register_algorithm("job_shop", LocalSearchJobShop())

        # 10. Facility Location
        fl = FacilityLocationAdapter()
        self.register_problem(fl)
        self.register_algorithm("facility_location", GreedyAddFacilityLocation())
        self.register_algorithm("facility_location", LocalSearchFacilityLocation())

    def register_problem(self, problem: ProblemAdapter):
        self._problems[problem.problem_id] = problem
        if problem.problem_id not in self._algorithms:
            self._algorithms[problem.problem_id] = {}

    def register_algorithm(self, problem_id: str, algorithm: Algorithm):
        if problem_id not in self._algorithms:
            self._algorithms[problem_id] = {}
        self._algorithms[problem_id][algorithm.algorithm_id] = algorithm

    def get_problem(self, problem_id: str) -> Optional[ProblemAdapter]:
        return self._problems.get(problem_id)

    def list_problems(self) -> List[ProblemAdapter]:
        return list(self._problems.values())

    def get_algorithm(self, problem_id: str, algorithm_id: str) -> Optional[Algorithm]:
        return self._algorithms.get(problem_id, {}).get(algorithm_id)

    def list_algorithms(self, problem_id: str) -> List[Algorithm]:
        return list(self._algorithms.get(problem_id, {}).values())

global_registry = ProblemRegistry()
