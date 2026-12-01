import React, { useMemo, useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react';
import { ExecutionStepSnapshot } from '../types';
import { buildWorkedDerivation } from '../utils/workedDerivation';

interface WorkedDerivationSheetProps {
  problemId: string;
  algorithmId: string;
  algorithmName: string;
  instance: any;
  solution: any;
  objectiveValue: number;
  stepTrace?: ExecutionStepSnapshot[];
  defaultOpen?: boolean;
}

/**
 * Textbook-style worked mathematical walkthrough card showing Problem,
 * Formula/Recurrence, Step-by-Step Tables, Backtracking/Verification, and Final Summary.
 */
export const WorkedDerivationSheet: React.FC<WorkedDerivationSheetProps> = ({
  problemId,
  algorithmId,
  algorithmName,
  instance,
  solution,
  objectiveValue,
  stepTrace,
  defaultOpen = true,
}) => {
  const [isOpen, setIsOpen] = useState<boolean>(defaultOpen);

  const doc = useMemo(
    () =>
      buildWorkedDerivation(
        problemId,
        algorithmId,
        algorithmName,
        instance,
        solution,
        objectiveValue,
        stepTrace
      ),
    [problemId, algorithmId, algorithmName, instance, solution, objectiveValue, stepTrace]
  );

  if (!doc) return null;

  return (
    <div
      data-testid="worked-derivation-sheet"
      className="rounded-3xl border border-blue-200 bg-white shadow-clean overflow-hidden"
    >
      {/* Textbook Title Banner */}
      <button
        type="button"
        onClick={() => setIsOpen((v) => !v)}
        className="w-full px-6 py-4 bg-gradient-to-r from-blue-100/80 via-blue-50 to-white border-b border-blue-200 flex items-center justify-between gap-4 text-left"
      >
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-9 h-9 rounded-xl bg-blue text-white flex items-center justify-center flex-shrink-0 shadow-sm">
            <BookOpen className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="text-[11px] font-mono font-bold uppercase tracking-wider text-blue">
              Step-by-Step Mathematical Derivation Sheet
            </div>
            <h3 className="font-serif text-2xl sm:text-3xl font-bold text-black truncate">
              {doc.headerTitle}
            </h3>
          </div>
        </div>
        <span className="inline-flex items-center gap-1.5 text-xs font-sans font-semibold text-blue bg-white px-3.5 py-1.5 rounded-full border border-blue-200 flex-shrink-0">
          <span>{isOpen ? 'Hide Steps' : 'Show Full Derivation'}</span>
          {isOpen ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </span>
      </button>

      {isOpen && (
        <div className="p-6 sm:p-7 space-y-5 bg-surface-50/40">
          {/* Given Problem Definition Block */}
          <div className="rounded-2xl bg-white border border-surface-200 p-5 space-y-2.5 shadow-sm">
            <div className="font-serif text-lg font-bold text-black">Problem:</div>
            <p className="text-sm font-sans text-slate-700 leading-relaxed">{doc.problemSummary}</p>
            <ul className="space-y-1 text-xs sm:text-sm font-mono text-slate-800 list-disc pl-5">
              {doc.problemItems.slice(0, 14).map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
              {doc.problemItems.length > 14 && (
                <li className="text-slate-500">... plus {doc.problemItems.length - 14} more entries</li>
              )}
            </ul>
          </div>

          {/* Step-by-Step Section Cards */}
          {doc.sections.map((sec, sIdx) => (
            <div
              key={sIdx}
              className="rounded-2xl overflow-hidden border border-blue-100 bg-white shadow-sm"
            >
              <div className="px-5 py-2.5 bg-blue-50/90 border-b border-blue-100 font-serif text-lg font-bold text-black">
                {sec.title}
              </div>

              <div className="p-5 space-y-4">
                {sec.bullets && sec.bullets.length > 0 && (
                  <ul className="space-y-1.5 text-xs sm:text-sm font-sans text-slate-800 list-disc pl-5 leading-relaxed">
                    {sec.bullets.map((b, bIdx) => (
                      <li key={bIdx} className="font-mono text-[12px] sm:text-[13px] text-slate-800">
                        {b}
                      </li>
                    ))}
                  </ul>
                )}

                {sec.tables &&
                  sec.tables.map((tbl, tIdx) => (
                    <div key={tIdx} className="space-y-1.5">
                      {tbl.caption && (
                        <div className="text-xs font-sans font-semibold text-slate-500 uppercase tracking-wider">
                          {tbl.caption}
                        </div>
                      )}
                      <div className="overflow-x-auto rounded-xl border border-surface-200">
                        <table className="w-full text-center font-mono text-xs border-collapse">
                          <thead>
                            <tr className="bg-surface-100 text-black border-b border-surface-200">
                              {tbl.headers.map((h, hIdx) => (
                                <th key={hIdx} className="py-2 px-3 font-bold whitespace-nowrap">
                                  {h}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-surface-100">
                            {tbl.rows.map((row, rIdx) => {
                              const hi = tbl.highlightRowIndices?.includes(rIdx);
                              return (
                                <tr key={rIdx} className={hi ? 'bg-blue-50/60 font-semibold' : 'bg-white'}>
                                  {row.map((cell, cIdx) => (
                                    <td
                                      key={cIdx}
                                      className={`py-2 px-3 whitespace-nowrap ${
                                        cIdx === 0 ? 'font-bold text-black bg-surface-50/60 text-left' : 'text-slate-800'
                                      }`}
                                    >
                                      {cell}
                                    </td>
                                  ))}
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ))}

                {sec.note && (
                  <p className="text-xs font-sans text-slate-500 italic">{sec.note}</p>
                )}
              </div>
            </div>
          ))}

          {/* Final Result Summary Box */}
          <div className="rounded-2xl bg-blue-50/80 border border-blue-200 p-5">
            <ul className="space-y-1.5 text-sm font-sans font-semibold text-black list-disc pl-5">
              {doc.finalBullets.map((fb, idx) => (
                <li key={idx}>{fb}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};
