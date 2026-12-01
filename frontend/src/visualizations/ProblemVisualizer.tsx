import React from 'react';
import { useApp } from '../context/AppContext';
import { KnapsackVisualizer } from './KnapsackVisualizer';
import { TSPVisualizer } from './TSPVisualizer';
import { GraphColoringVisualizer } from './GraphColoringVisualizer';
import { BinPackingVisualizer } from './BinPackingVisualizer';
import { MISVisualizer } from './MISVisualizer';
import { MVCVisualizer } from './MVCVisualizer';
import { SetCoverVisualizer } from './SetCoverVisualizer';
import { SATVisualizer } from './SATVisualizer';
import { JobShopVisualizer } from './JobShopVisualizer';
import { FacilityLocationVisualizer } from './FacilityLocationVisualizer';

export const ProblemVisualizer: React.FC = () => {
  const { currentProblemId } = useApp();

  switch (currentProblemId) {
    case 'knapsack':
      return <KnapsackVisualizer />;
    case 'tsp':
      return <TSPVisualizer />;
    case 'graph_coloring':
      return <GraphColoringVisualizer />;
    case 'bin_packing':
      return <BinPackingVisualizer />;
    case 'max_independent_set':
      return <MISVisualizer />;
    case 'min_vertex_cover':
      return <MVCVisualizer />;
    case 'set_cover':
      return <SetCoverVisualizer />;
    case 'sat_3sat':
      return <SATVisualizer />;
    case 'job_shop':
      return <JobShopVisualizer />;
    case 'facility_location':
      return <FacilityLocationVisualizer />;
    default:
      return (
        <div className="p-8 text-center text-misty italic">
          Select a problem to view its dedicated visualization.
        </div>
      );
  }
};
