"use client";

import { useState } from "react";
import { AiAssistResponse, runAiAssist } from "@/lib/api";
import { WizardStep } from "@/lib/types";

interface AiAssistModalProps {
  steps: WizardStep[];
  onApply: (suggestions: Record<string, string>) => void;
  onClose: () => void;
}

type Stage = "input" | "loading" | "review" | "error";

export default function AiAssistModal({ steps, onApply, onClose }: AiAssistModalProps) {
  const [url, setUrl] = useState("");
  const [stage, setStage] = useState<Stage>("input");
  const [result, setResult] = useState<AiAssistResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalyze() {
    if (!url.trim()) return;
    setStage("loading");
    setError(null);
    try {
      const res = await runAiAssist(url.trim());
      setResult(res);
      setStage("review");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
      setStage("error");
    }
  }

  function handleApply() {
    if (!result) return;
    onApply(result.suggestions);
    onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 px-4"
      onClick={onClose}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex max-h-[85vh] w-full max-w-lg flex-col rounded-2xl bg-white shadow-xl"
      >
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-100 text-emerald-600">
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
              </svg>
            </span>
            <h3 className="text-base font-semibold text-slate-900">AI Assist</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5">
          {stage === "input" && (
            <>
              <p className="text-sm text-slate-500">
                Enter the client&apos;s company website. AI Assist reads the
                page and drafts suggestions for mission, vision, core
                values, target audience, competitors, brand personality,
                tone of voice, and brand keywords -- you&apos;ll review and
                can edit everything before it&apos;s applied.
              </p>
              <input
                autoFocus
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleAnalyze()}
                placeholder="e.g. acme.com or https://acme.com/about"
                className="mt-4 w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
              />
              <p className="mt-2 text-xs text-slate-400">
                Works best on static marketing/About pages. Sites that
                render their content with JavaScript may not extract well.
              </p>
            </>
          )}

          {stage === "loading" && (
            <div className="flex flex-col items-center gap-3 py-10 text-center">
              <span className="h-8 w-8 animate-spin rounded-full border-2 border-emerald-500 border-t-transparent" />
              <p className="text-sm text-slate-500">
                Reading the site and drafting suggestions...
              </p>
            </div>
          )}

          {stage === "error" && (
            <div className="flex flex-col items-center gap-3 py-6 text-center">
              <p className="rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-600">
                {error}
              </p>
            </div>
          )}

          {stage === "review" && result && (
            <div className="flex flex-col gap-4">
              <div className="rounded-lg bg-emerald-50 p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                  What AI Assist found
                </p>
                <p className="mt-1 text-sm text-slate-700">
                  {result.company_summary}
                </p>
              </div>

              <p className="text-xs text-slate-400">
                {result.suggestion_count} fields suggested. Review below,
                then apply -- you can edit anything afterward in the
                wizard.
              </p>

              <div className="flex flex-col gap-3">
                {steps
                  .map((step) => ({
                    step,
                    matched: step.fields.filter((f) => result.suggestions[f.id]),
                  }))
                  .filter(({ matched }) => matched.length > 0)
                  .map(({ step, matched }) => (
                    <details
                      key={step.key}
                      className="rounded-lg border border-slate-100 px-4 py-3"
                    >
                      <summary className="cursor-pointer text-sm font-medium text-slate-700">
                        {step.title}{" "}
                        <span className="text-slate-400">
                          ({matched.length})
                        </span>
                      </summary>
                      <ul className="mt-2 flex flex-col gap-1.5">
                        {matched.map((f) => (
                          <li key={f.id} className="text-xs text-slate-500">
                            <span className="font-medium text-slate-600">
                              {f.label}:
                            </span>{" "}
                            {result.suggestions[f.id]}
                          </li>
                        ))}
                      </ul>
                    </details>
                  ))}
              </div>
            </div>
          )}
        </div>

        <div className="flex justify-end gap-2 border-t border-slate-100 px-6 py-4">
          {stage === "input" && (
            <>
              <button
                onClick={onClose}
                className="rounded-lg px-4 py-2 text-sm font-medium text-slate-500 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                onClick={handleAnalyze}
                disabled={!url.trim()}
                className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:bg-slate-300"
              >
                Analyze with AI
              </button>
            </>
          )}
          {stage === "error" && (
            <>
              <button
                onClick={onClose}
                className="rounded-lg px-4 py-2 text-sm font-medium text-slate-500 hover:bg-slate-50"
              >
                Close
              </button>
              <button
                onClick={() => setStage("input")}
                className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Try again
              </button>
            </>
          )}
          {stage === "review" && (
            <>
              <button
                onClick={onClose}
                className="rounded-lg px-4 py-2 text-sm font-medium text-slate-500 hover:bg-slate-50"
              >
                Discard
              </button>
              <button
                onClick={handleApply}
                className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
              >
                Apply to Brand Guide
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
