import { jsPDF } from 'jspdf';
import {
  AnalyzeResponse,
  ExplainGeneralSolutionResponse,
  SolveGeneralProblemResponse,
} from '../types';
import { buildWorkedDerivation } from './workedDerivation';

export function downloadBlobFile(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function downloadJsonFile(payload: unknown, filename: string): void {
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: 'application/json;charset=utf-8;',
  });
  downloadBlobFile(blob, filename);
}

/**
 * Normalizes Unicode math/typographic glyphs into clean ASCII/Latin-1 text so jsPDF's built-in
 * Helvetica/Courier fonts render every formula and table without missing glyphs.
 */
function toPdfSafeText(input: unknown): string {
  const s = String(input ?? '');
  return s
    .replace(/→|⇒/g, '->')
    .replace(/←/g, '<-')
    .replace(/≤/g, '<=')
    .replace(/≥/g, '>=')
    .replace(/≠/g, '!=')
    .replace(/∞/g, 'inf')
    .replace(/∅/g, '{}')
    .replace(/∈/g, ' in ')
    .replace(/∑/g, 'SUM')
    .replace(/×/g, 'x')
    .replace(/√/g, 'sqrt')
    .replace(/✓/g, '[OK]')
    .replace(/[—–−]/g, '-')
    .replace(/[•·]/g, '*')
    .replace(/ᵢ/g, '_i')
    .replace(/ⱼ/g, '_j')
    .replace(/ₖ/g, '_k')
    .replace(/₀/g, '_0')
    .replace(/₁/g, '_1')
    .replace(/₂/g, '_2')
    .replace(/[^\x20-\x7E\xA0-\xFF\r\n]/g, '?');
}

class PdfDocBuilder {
  private doc: jsPDF;
  private y: number;
  private readonly margin = 42;
  private readonly pageWidth: number;
  private readonly pageHeight: number;
  private readonly maxWidth: number;

  constructor() {
    this.doc = new jsPDF({ unit: 'pt', format: 'a4' });
    this.pageWidth = this.doc.internal.pageSize.getWidth();
    this.pageHeight = this.doc.internal.pageSize.getHeight();
    this.maxWidth = this.pageWidth - this.margin * 2;
    this.y = this.margin;
  }

  private ensureSpace(needed: number): void {
    if (this.y + needed > this.pageHeight - this.margin) {
      this.doc.addPage();
      this.y = this.margin;
    }
  }

  addTitleBanner(title: string, subtitle: string, metaLines: string[]): void {
    const height = 64 + metaLines.length * 14;
    this.doc.setFillColor(239, 246, 255);
    this.doc.setDrawColor(191, 219, 254);
    this.doc.roundedRect(this.margin, this.y, this.maxWidth, height, 8, 8, 'FD');

    this.doc.setTextColor(37, 99, 235);
    this.doc.setFont('helvetica', 'bold');
    this.doc.setFontSize(10);
    this.doc.text(toPdfSafeText(subtitle.toUpperCase()), this.margin + 14, this.y + 20);

    this.doc.setTextColor(15, 23, 42);
    this.doc.setFont('helvetica', 'bold');
    this.doc.setFontSize(16);
    const titleLines = this.doc.splitTextToSize(toPdfSafeText(title), this.maxWidth - 28);
    this.doc.text(titleLines[0] || '', this.margin + 14, this.y + 40);

    this.doc.setFont('helvetica', 'normal');
    this.doc.setFontSize(9.5);
    this.doc.setTextColor(71, 85, 105);
    metaLines.forEach((line, idx) => {
      this.doc.text(toPdfSafeText(line), this.margin + 14, this.y + 58 + idx * 13);
    });
    this.y += height + 16;
  }

  addSectionHeader(heading: string): void {
    this.ensureSpace(34);
    this.doc.setFillColor(241, 245, 249);
    this.doc.setDrawColor(203, 213, 225);
    this.doc.rect(this.margin, this.y, this.maxWidth, 22, 'FD');
    this.doc.setFont('helvetica', 'bold');
    this.doc.setFontSize(11);
    this.doc.setTextColor(15, 23, 42);
    this.doc.text(toPdfSafeText(heading), this.margin + 10, this.y + 15);
    this.y += 30;
  }

  addSubHeading(heading: string): void {
    this.ensureSpace(22);
    this.doc.setFont('helvetica', 'bold');
    this.doc.setFontSize(10);
    this.doc.setTextColor(37, 99, 235);
    this.doc.text(toPdfSafeText(heading), this.margin, this.y);
    this.y += 14;
  }

  addParagraph(text: string, font: 'helvetica' | 'courier' = 'helvetica', fontSize = 9.5): void {
    const clean = toPdfSafeText(text).trim();
    if (!clean) return;
    this.doc.setFont(font, 'normal');
    this.doc.setFontSize(fontSize);
    this.doc.setTextColor(30, 41, 59);
    const lines: string[] = this.doc.splitTextToSize(clean, this.maxWidth);
    for (const line of lines) {
      this.ensureSpace(14);
      this.doc.text(line, this.margin, this.y);
      this.y += 13;
    }
    this.y += 4;
  }

  addBullets(items: string[], font: 'helvetica' | 'courier' = 'helvetica'): void {
    this.doc.setFont(font, 'normal');
    this.doc.setFontSize(9.2);
    this.doc.setTextColor(30, 41, 59);
    for (const rawItem of items) {
      const lines: string[] = this.doc.splitTextToSize(
        `- ${toPdfSafeText(rawItem)}`,
        this.maxWidth - 10
      );
      for (const line of lines) {
        this.ensureSpace(14);
        this.doc.text(line, this.margin + 6, this.y);
        this.y += 12.5;
      }
    }
    this.y += 6;
  }

  addTable(headers: string[], rows: (string | number)[][], caption?: string): void {
    if (headers.length === 0) return;
    if (caption) {
      this.addSubHeading(caption);
    }
    const colCount = headers.length;
    const colW = this.maxWidth / colCount;
    const rowH = 18;

    const drawHeader = () => {
      this.ensureSpace(rowH + 6);
      this.doc.setFillColor(226, 232, 240);
      this.doc.setDrawColor(148, 163, 184);
      this.doc.rect(this.margin, this.y, this.maxWidth, rowH, 'FD');
      this.doc.setFont('helvetica', 'bold');
      this.doc.setFontSize(8.2);
      this.doc.setTextColor(15, 23, 42);
      headers.forEach((h, i) => {
        const txt = this.doc.splitTextToSize(toPdfSafeText(h), colW - 8)[0] || '';
        this.doc.text(txt, this.margin + i * colW + 4, this.y + 12);
      });
      this.y += rowH;
    };

    drawHeader();

    rows.forEach((row, rIdx) => {
      if (this.y + rowH > this.pageHeight - this.margin) {
        this.doc.addPage();
        this.y = this.margin;
        drawHeader();
      }
      if (rIdx % 2 === 1) {
        this.doc.setFillColor(248, 250, 252);
        this.doc.rect(this.margin, this.y, this.maxWidth, rowH, 'F');
      }
      this.doc.setDrawColor(203, 213, 225);
      this.doc.rect(this.margin, this.y, this.maxWidth, rowH, 'S');
      this.doc.setFont('courier', rIdx === rows.length - 1 ? 'bold' : 'normal');
      this.doc.setFontSize(8);
      this.doc.setTextColor(30, 41, 59);
      row.forEach((cell, cIdx) => {
        if (cIdx >= colCount) return;
        const txt = this.doc.splitTextToSize(toPdfSafeText(cell), colW - 8)[0] || '';
        this.doc.text(txt, this.margin + cIdx * colW + 4, this.y + 12);
      });
      this.y += rowH;
    });
    this.y += 10;
  }

  save(filename: string): void {
    this.doc.save(filename);
  }
}

export interface GeneralReportPdfInput {
  filename: string;
  solveResult: SolveGeneralProblemResponse;
  analysis: AnalyzeResponse | null;
  activeExplanation: ExplainGeneralSolutionResponse | null;
  explanationLanguageLabel: string;
  problemText: string;
  rawNumericalNotes: string;
  instance: any;
}

export function exportGeneralSolutionPdf(input: GeneralReportPdfInput): void {
  const {
    filename,
    solveResult,
    analysis,
    activeExplanation,
    explanationLanguageLabel,
    problemText,
    rawNumericalNotes,
    instance,
  } = input;

  const pdf = new PdfDocBuilder();
  const origDesc = problemText || analysis?.formulation?.problem_description || '';

  pdf.addTitleBanner(
    `${solveResult.problem_name} - Optimization Report`,
    'OptiForge Solution & Mathematical Derivation Report',
    [
      `Generated: ${new Date().toLocaleString()} | Experiment ID: ${solveResult.experiment_id} | Lang: ${explanationLanguageLabel}`,
      `Selected Solver: ${solveResult.selection.selected_algorithm_name} [${solveResult.selection.selected_algorithm_id}]`,
      `Objective (${solveResult.objective_type.toUpperCase()}): ${solveResult.objective_value} | Runtime: ${solveResult.elapsed_ms.toFixed(2)} ms (${solveResult.step_count} steps)`,
      `Feasibility: ${solveResult.is_feasible ? 'Feasible (Constraints Satisfied)' : 'Infeasible'} | Quality: ${solveResult.solution_quality_classification}`,
    ]
  );

  // 1. Original Problem
  pdf.addSectionHeader('1. Original Problem & Constraints');
  pdf.addParagraph(origDesc || 'No custom description provided.');
  if (rawNumericalNotes.trim()) {
    pdf.addSubHeading('Numerical Notes');
    pdf.addParagraph(rawNumericalNotes);
  }
  const hardC = analysis?.formulation?.constraints?.hard_constraints;
  if (Array.isArray(hardC) && hardC.length > 0) {
    pdf.addSubHeading('Identified Constraints');
    pdf.addBullets(hardC.map((c: any) => String(c)));
  }

  // 2. Plain-Language Explanation
  pdf.addSectionHeader('2. Plain-Language Solution & Practical Summary');
  if (activeExplanation?.explanation_available) {
    const answer = activeExplanation.your_answer || activeExplanation.summary;
    const recPoints =
      activeExplanation.recommended_solution?.summary_points?.length
        ? activeExplanation.recommended_solution.summary_points
        : activeExplanation.decision_breakdown || [];
    const keyMetrics = activeExplanation.recommended_solution?.key_metrics || [];
    const important =
      activeExplanation.important_things_to_know?.length
        ? activeExplanation.important_things_to_know
        : activeExplanation.limitations_and_alternatives || [];

    pdf.addSubHeading('A. Your Answer');
    pdf.addParagraph(answer);

    if (keyMetrics.length > 0 || recPoints.length > 0) {
      pdf.addSubHeading('B. Recommended Solution');
      pdf.addBullets([
        ...keyMetrics.map((m) => `${m.label}: ${m.value}`),
        ...recPoints,
      ]);
    }
    if (activeExplanation.why_this_solution) {
      pdf.addSubHeading('C. Why This Solution?');
      pdf.addParagraph(activeExplanation.why_this_solution);
    }
    if (activeExplanation.what_this_means) {
      pdf.addSubHeading('D. What This Means in Real Life');
      pdf.addParagraph(activeExplanation.what_this_means);
    }
    if (important.length > 0) {
      pdf.addSubHeading('E. Important Things to Know');
      pdf.addBullets(important);
    }
    if (activeExplanation.next_steps && activeExplanation.next_steps.length > 0) {
      pdf.addSubHeading('F. Next Steps');
      pdf.addBullets(activeExplanation.next_steps);
    }
  } else {
    pdf.addParagraph(
      `Computed verified objective value ${solveResult.objective_value} using ${solveResult.selection.selected_algorithm_name}.`
    );
  }

  // 3. Step-by-Step Textbook Derivation
  const derivation = buildWorkedDerivation(
    solveResult.problem_id,
    solveResult.selection.selected_algorithm_id,
    solveResult.selection.selected_algorithm_name,
    instance,
    solveResult.solution,
    solveResult.objective_value,
    solveResult.step_trace
  );
  if (derivation) {
    pdf.addSectionHeader(`3. Step-by-Step Mathematical Derivation: ${derivation.headerTitle}`);
    pdf.addParagraph(derivation.problemSummary);
    if (derivation.problemItems.length > 0) {
      pdf.addBullets(derivation.problemItems.slice(0, 14), 'courier');
    }
    for (const sec of derivation.sections) {
      pdf.addSubHeading(sec.title);
      if (sec.bullets && sec.bullets.length > 0) {
        pdf.addBullets(sec.bullets, 'courier');
      }
      if (sec.tables) {
        for (const tbl of sec.tables) {
          pdf.addTable(tbl.headers, tbl.rows.slice(0, 18), tbl.caption);
        }
      }
    }
    if (derivation.finalBullets.length > 0) {
      pdf.addSubHeading('Final Derivation Summary');
      pdf.addBullets(derivation.finalBullets);
    }
  }

  // 4. Algorithm Comparison
  if (solveResult.comparison_results && solveResult.comparison_results.length > 0) {
    pdf.addSectionHeader('4. Head-to-Head Eligible Solver Comparison');
    pdf.addTable(
      ['Algorithm', 'Type', 'Best Obj', 'Runtime (ms)', 'Feasible', 'Opt. Gap'],
      solveResult.comparison_results.map((r) => [
        r.algorithm_name,
        r.algorithm_type,
        r.best_objective.toFixed(2),
        r.mean_runtime_ms.toFixed(2),
        `${(r.feasibility_rate * 100).toFixed(0)}%`,
        r.optimality_gap_percent !== null && r.optimality_gap_percent !== undefined
          ? `${r.optimality_gap_percent.toFixed(2)}%`
          : 'N/A',
      ])
    );
  }

  // 5. Verified Output
  pdf.addSectionHeader('5. Computed Solution & Validation Output');
  pdf.addParagraph(
    JSON.stringify(
      {
        solution: solveResult.solution,
        validation_details: solveResult.validation_details,
      },
      null,
      2
    ),
    'courier',
    8.2
  );

  pdf.save(filename);
}

export function exportBenchmarkPdf(bench: any, filename: string): void {
  const pdf = new PdfDocBuilder();
  const pid = String(bench?.problem_id || 'benchmark').replace(/_/g, ' ');
  pdf.addTitleBanner(
    `${pid.toUpperCase()} - Research Benchmark Report`,
    'OptiForge Research Publishing & Export',
    [
      `Benchmark ID: ${bench?.id || 'N/A'}`,
      `Problem Model: ${bench?.problem_id || 'Unknown'} | Generated: ${bench?.created_at || new Date().toLocaleString()}`,
    ]
  );

  pdf.addSectionHeader('Algorithm Benchmark Comparison');
  const rows = (bench?.results || []).map((r: any) => [
    r.algorithm_name || r.algorithm_id,
    r.algorithm_type || 'N/A',
    Number(r.best_objective ?? 0).toFixed(2),
    Number(r.mean_objective ?? 0).toFixed(2),
    `${Number(r.mean_runtime_ms ?? 0).toFixed(2)} ms`,
    `${((r.feasibility_rate ?? 1.0) * 100).toFixed(0)}%`,
    r.optimality_gap_percent !== null && r.optimality_gap_percent !== undefined
      ? `${Number(r.optimality_gap_percent).toFixed(2)}%`
      : 'N/A',
  ]);
  pdf.addTable(
    ['Algorithm', 'Type', 'Best Obj', 'Mean Obj', 'Mean Runtime', 'Feasibility', 'Opt. Gap'],
    rows
  );

  pdf.save(filename);
}
