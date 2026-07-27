"use client";

import { WizardStep } from "@/lib/types";

interface StepSidebarProps {
  steps: WizardStep[];
  currentIndex: number;
  furthestIndex: number;
  onSelect: (index: number) => void;
  clientName: string;
}

export default function StepSidebar({
  steps,
  currentIndex,
  furthestIndex,
  onSelect,
  clientName,
}: StepSidebarProps) {
  const pct = Math.round(((currentIndex + 1) / steps.length) * 100);

  return (
    <aside className="hidden w-72 shrink-0 flex-col border-r border-slate-200 bg-white px-5 py-8 lg:flex">
      <div className="mb-6 px-2">
        <p className="text-xs font-semibold uppercase tracking-wide text-emerald-600">
          Envis8ge
        </p>
        <p className="mt-1 truncate text-sm font-semibold text-slate-800">
          {clientName || "Untitled Client"}
        </p>
        <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-emerald-500 transition-all duration-300"
            style={{ width: `${pct}%` }}
          />
        </div>
        <p className="mt-1.5 text-xs text-slate-400">{pct}% complete</p>
      </div>

      <nav className="flex flex-1 flex-col gap-0.5 overflow-y-auto">
        {steps.map((step, index) => {
          const isCurrent = index === currentIndex;
          const isVisited = index <= furthestIndex;
          return (
            <button
              key={step.key}
              onClick={() => onSelect(index)}
              disabled={!isVisited}
              className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm transition-colors ${
                isCurrent
                  ? "bg-emerald-50 font-semibold text-emerald-700"
                  : isVisited
                  ? "text-slate-600 hover:bg-slate-50"
                  : "cursor-not-allowed text-slate-300"
              }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                  isCurrent
                    ? "bg-emerald-600 text-white"
                    : isVisited
                    ? "bg-emerald-100 text-emerald-700"
                    : "bg-slate-100 text-slate-400"
                }`}
              >
                {isVisited && !isCurrent ? (
                  <svg
                    className="h-3.5 w-3.5"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                    strokeWidth={3}
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M4.5 12.75l6 6 9-13.5"
                    />
                  </svg>
                ) : (
                  index + 1
                )}
              </span>
              {step.title}
            </button>
          );
        })}
      </nav>
    </aside>
  );
}
