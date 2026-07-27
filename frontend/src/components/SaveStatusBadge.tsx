import { SaveStatus } from "@/lib/useAutosave";

export default function SaveStatusBadge({ status }: { status: SaveStatus }) {
  const config: Record<SaveStatus, { text: string; className: string }> = {
    unsaved: {
      text: "Unsaved changes",
      className: "bg-slate-100 text-slate-500",
    },
    saving: {
      text: "Saving...",
      className: "bg-amber-50 text-amber-600",
    },
    saved: {
      text: "All changes saved",
      className: "bg-emerald-50 text-emerald-600",
    },
    error: {
      text: "Couldn't save -- retrying",
      className: "bg-rose-50 text-rose-600",
    },
  };
  const { text, className } = config[status];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${className}`}
    >
      {status === "saving" && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />
      )}
      {text}
    </span>
  );
}
