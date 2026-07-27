"use client";

import { ALL_IMAGE_KEYS, ImageKey, WizardStep } from "@/lib/types";

interface ReviewStepViewProps {
  steps: WizardStep[];
  answers: Record<string, string>;
  clientName: string;
  imageUrls: Partial<Record<ImageKey, string>>;
  onJumpToStep: (index: number) => void;
}

const CONTENT_STEP_KEYS = new Set([
  "client_information",
  "company_overview",
  "mission_vision_values",
  "brand_personality",
  "target_audience",
  "competitors",
  "brand_identity",
  "brand_colours_typography",
  "content_strategy",
]);

export default function ReviewStepView({
  steps,
  answers,
  clientName,
  imageUrls,
  onJumpToStep,
}: ReviewStepViewProps) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Client
        </p>
        <p className="text-lg font-semibold text-slate-900">
          {clientName || "Untitled Client"}
        </p>
      </div>

      {steps.map((step, index) => {
        if (!CONTENT_STEP_KEYS.has(step.key)) return null;
        const answeredCount = step.fields.filter((f) =>
          (answers[f.id] || "").trim()
        ).length;
        return (
          <div
            key={step.key}
            className="rounded-xl border border-slate-100 bg-slate-50 p-4"
          >
            <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-slate-800">
                {step.title}
              </p>
              <button
                onClick={() => onJumpToStep(index)}
                className="text-xs font-medium text-emerald-600 hover:text-emerald-700"
              >
                Edit
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {answeredCount} of {step.fields.length} filled in
            </p>
          </div>
        );
      })}

      <div className="rounded-xl border border-slate-100 bg-slate-50 p-4">
        <div className="flex items-center justify-between">
          <p className="text-sm font-semibold text-slate-800">
            Mood Board & Cover Photo
          </p>
          <button
            onClick={() =>
              onJumpToStep(steps.findIndex((s) => s.key === "mood_board_upload"))
            }
            className="text-xs font-medium text-emerald-600 hover:text-emerald-700"
          >
            Edit
          </button>
        </div>
        <div className="mt-3 flex gap-2">
          {ALL_IMAGE_KEYS.map((key) =>
            imageUrls[key] ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                key={key}
                src={imageUrls[key]}
                alt={key}
                className="h-14 w-14 rounded-lg object-cover"
              />
            ) : (
              <div
                key={key}
                className="flex h-14 w-14 items-center justify-center rounded-lg bg-slate-200 text-[10px] text-slate-400"
              >
                empty
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}
