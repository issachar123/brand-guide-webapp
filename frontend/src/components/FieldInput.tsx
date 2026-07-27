"use client";

import { ManifestField } from "@/lib/types";

interface FieldInputProps {
  field: ManifestField;
  value: string;
  onChange: (value: string) => void;
}

function isValidHex(value: string) {
  return /^#[0-9A-Fa-f]{6}$/.test(value.trim());
}

export default function FieldInput({ field, value, onChange }: FieldInputProps) {
  const hasAnswer = value.trim().length > 0;

  if (field.field_type === "color") {
    const colorValue = isValidHex(value) ? value.trim() : "#cccccc";
    return (
      <div className="flex flex-col gap-1.5">
        <FieldLabel field={field} hasAnswer={hasAnswer} />
        <div className="flex items-center gap-3">
          <input
            type="color"
            value={colorValue}
            onChange={(e) => onChange(e.target.value)}
            className="h-11 w-11 shrink-0 cursor-pointer rounded-lg border border-slate-200"
          />
          <input
            type="text"
            value={value}
            placeholder={field.example_text}
            onChange={(e) => onChange(e.target.value)}
            className="w-40 rounded-lg border border-slate-200 px-3 py-2 font-mono text-sm text-slate-800 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
          />
          {!isValidHex(value) && hasAnswer && (
            <span className="text-xs text-amber-600">
              Needs a #RRGGBB hex value
            </span>
          )}
        </div>
      </div>
    );
  }

  if (field.field_type === "textarea") {
    return (
      <div className="flex flex-col gap-1.5">
        <FieldLabel field={field} hasAnswer={hasAnswer} />
        <textarea
          value={value}
          placeholder={field.example_text}
          onChange={(e) => onChange(e.target.value)}
          rows={3}
          className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
        />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-1.5">
      <FieldLabel field={field} hasAnswer={hasAnswer} />
      <input
        type="text"
        value={value}
        placeholder={field.example_text}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
      />
    </div>
  );
}

function FieldLabel({
  field,
  hasAnswer,
}: {
  field: ManifestField;
  hasAnswer: boolean;
}) {
  return (
    <div className="flex items-center justify-between">
      <label className="text-sm font-medium text-slate-700">
        {field.label}
      </label>
      {!hasAnswer && (
        <span className="text-xs text-slate-400">will use example text</span>
      )}
    </div>
  );
}
