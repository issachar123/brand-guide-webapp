"use client";

import { ClientSummary } from "@/lib/types";
import { formatRelativeTime } from "@/lib/format";

interface ClientCardProps {
  client: ClientSummary;
  fieldCount: number;
  onOpen: () => void;
  onDuplicate: () => void;
  onSaveAsTemplate: () => void;
  onDownload: () => void;
  onDelete: () => void;
}

export default function ClientCard({
  client,
  fieldCount,
  onOpen,
  onDuplicate,
  onSaveAsTemplate,
  onDownload,
  onDelete,
}: ClientCardProps) {
  const pct = fieldCount
    ? Math.round((client.answered_field_count / fieldCount) * 100)
    : 0;

  return (
    <div className="group flex flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <button
          onClick={onOpen}
          className="text-left text-sm font-semibold text-slate-900 hover:text-emerald-600"
        >
          {client.client_name || "Untitled Client"}
        </button>
        <span
          className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
            client.status === "generated"
              ? "bg-emerald-50 text-emerald-600"
              : "bg-slate-100 text-slate-500"
          }`}
        >
          {client.status === "generated" ? "Generated" : "Draft"}
        </span>
      </div>

      <p className="mt-1 text-xs text-slate-400">
        Updated {formatRelativeTime(client.updated_at)}
      </p>

      <div className="mt-4">
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className="h-full rounded-full bg-emerald-500"
            style={{ width: `${pct}%` }}
          />
        </div>
        <p className="mt-1 text-xs text-slate-400">{pct}% filled in</p>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-1 border-t border-slate-100 pt-3 text-xs">
        <button
          onClick={onOpen}
          className="rounded-md px-2 py-1 font-medium text-slate-600 hover:bg-slate-50"
        >
          Edit
        </button>
        <button
          onClick={onDuplicate}
          className="rounded-md px-2 py-1 font-medium text-slate-600 hover:bg-slate-50"
        >
          Duplicate
        </button>
        <button
          onClick={onSaveAsTemplate}
          className="rounded-md px-2 py-1 font-medium text-slate-600 hover:bg-slate-50"
        >
          Save as template
        </button>
        {client.has_generated_file && (
          <button
            onClick={onDownload}
            className="rounded-md px-2 py-1 font-medium text-slate-600 hover:bg-slate-50"
          >
            Download
          </button>
        )}
        <button
          onClick={onDelete}
          className="ml-auto rounded-md px-2 py-1 font-medium text-rose-500 hover:bg-rose-50"
        >
          Delete
        </button>
      </div>
    </div>
  );
}
