"use client";

interface GenerateStepViewProps {
  canGenerate: boolean;
  missingReasons: string[];
  status: "idle" | "generating" | "success" | "error";
  error: string | null;
  filename: string | null;
  warnings: string[];
  onGenerate: () => void;
  onDownload: () => void;
}

export default function GenerateStepView({
  canGenerate,
  missingReasons,
  status,
  error,
  filename,
  warnings,
  onGenerate,
  onDownload,
}: GenerateStepViewProps) {
  if (status === "success" && filename) {
    return (
      <div className="flex flex-col items-center py-6 text-center">
        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100">
          <svg className="h-7 w-7 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
          </svg>
        </div>
        <h3 className="text-lg font-semibold text-slate-900">
          Your brand guide is ready
        </h3>
        <p className="mt-1 text-sm text-slate-500">{filename}</p>
        <button
          onClick={onDownload}
          className="mt-6 flex items-center gap-2 rounded-lg bg-emerald-600 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700"
        >
          Download PowerPoint (.pptx)
        </button>
        {warnings.length > 0 && (
          <div className="mt-6 w-full rounded-lg bg-amber-50 p-4 text-left">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-amber-700">
              {warnings.length} note{warnings.length === 1 ? "" : "s"}
            </p>
            <ul className="max-h-40 space-y-1 overflow-y-auto text-xs text-amber-700">
              {warnings.map((w, i) => (
                <li key={i}>&bull; {w}</li>
              ))}
            </ul>
          </div>
        )}
        <button
          onClick={onGenerate}
          className="mt-4 text-sm font-medium text-slate-500 hover:text-slate-700"
        >
          Regenerate
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center py-6 text-center">
      <p className="max-w-sm text-sm text-slate-500">
        This pulls together everything you&apos;ve filled in and produces the
        finished PowerPoint. You can come back and regenerate any time after
        making changes.
      </p>

      {error && (
        <p className="mt-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-600">
          {error}
        </p>
      )}

      <button
        onClick={onGenerate}
        disabled={!canGenerate || status === "generating"}
        className="mt-6 flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-8 py-3 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-slate-300"
      >
        {status === "generating" ? (
          <>
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
            Generating your deck...
          </>
        ) : (
          "Generate PowerPoint"
        )}
      </button>

      {!canGenerate && missingReasons.length > 0 && (
        <ul className="mt-3 text-xs text-amber-600">
          {missingReasons.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
