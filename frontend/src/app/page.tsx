"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  createClient,
  deleteClient,
  duplicateClient,
  fetchManifest,
  listClients,
  saveAsTemplate,
  triggerDownload,
} from "@/lib/api";
import { ClientSummary, ManifestResponse } from "@/lib/types";
import ClientCard from "@/components/ClientCard";
import { ConfirmDialog, TextPromptDialog } from "@/components/Dialogs";

type DialogState =
  | { kind: "none" }
  | { kind: "duplicate"; client: ClientSummary }
  | { kind: "template"; client: ClientSummary }
  | { kind: "delete"; client: ClientSummary };

export default function DashboardPage() {
  const router = useRouter();
  const [manifest, setManifest] = useState<ManifestResponse | null>(null);
  const [clients, setClients] = useState<ClientSummary[]>([]);
  const [templates, setTemplates] = useState<ClientSummary[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [dialog, setDialog] = useState<DialogState>({ kind: "none" });
  const [creating, setCreating] = useState(false);

  const refresh = useCallback(async (searchTerm?: string) => {
    const [clientList, templateList] = await Promise.all([
      listClients({ search: searchTerm, isTemplate: false }),
      listClients({ isTemplate: true }),
    ]);
    setClients(clientList);
    setTemplates(templateList);
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- standard fetch-on-mount; refresh()'s setState calls happen after the awaited network request, not synchronously during this effect
    Promise.all([fetchManifest(), refresh()])
      .then(([m]) => setManifest(m))
      .finally(() => setLoading(false));
  }, [refresh]);

  useEffect(() => {
    const t = setTimeout(() => {
      refresh(search || undefined);
    }, 300);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  async function handleNewBrandGuide() {
    setCreating(true);
    try {
      const client = await createClient();
      router.push(`/wizard/${client.id}`);
    } finally {
      setCreating(false);
    }
  }

  async function handleUseTemplate(template: ClientSummary) {
    const client = await createClient({
      clientName: "Untitled Client",
      sourceClientId: template.id,
    });
    router.push(`/wizard/${client.id}`);
  }

  async function handleDuplicateConfirm(name: string) {
    if (dialog.kind !== "duplicate") return;
    await duplicateClient(dialog.client.id, name);
    setDialog({ kind: "none" });
    refresh(search || undefined);
  }

  async function handleTemplateConfirm(name: string) {
    if (dialog.kind !== "template") return;
    await saveAsTemplate(dialog.client.id, name);
    setDialog({ kind: "none" });
    refresh(search || undefined);
  }

  async function handleDeleteConfirm() {
    if (dialog.kind !== "delete") return;
    await deleteClient(dialog.client.id);
    setDialog({ kind: "none" });
    refresh(search || undefined);
  }

  const fieldCount = manifest?.field_count || 0;

  return (
    <main className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-600">
              Envis8ge
            </p>
            <h1 className="text-xl font-bold text-slate-900">
              Brand Guide Generator
            </h1>
          </div>
          <button
            onClick={handleNewBrandGuide}
            disabled={creating}
            className="flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
          >
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
            </svg>
            New Brand Guide
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-6 py-8">
        {templates.length > 0 && (
          <section className="mb-10">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">
              Templates
            </h2>
            <div className="flex gap-3 overflow-x-auto pb-2">
              {templates.map((t) => (
                <button
                  key={t.id}
                  onClick={() => handleUseTemplate(t)}
                  className="flex min-w-[220px] flex-col items-start rounded-2xl border border-dashed border-emerald-200 bg-emerald-50/50 p-4 text-left transition-colors hover:bg-emerald-50"
                >
                  <span className="text-sm font-semibold text-emerald-700">
                    {t.template_name}
                  </span>
                  <span className="mt-1 text-xs text-slate-400">
                    from {t.client_name}
                  </span>
                  <span className="mt-3 text-xs font-medium text-emerald-600">
                    Use as starting point &rarr;
                  </span>
                </button>
              ))}
            </div>
          </section>
        )}

        <section>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-800">
              Recent Clients
            </h2>
            <div className="relative">
              <svg
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35m1.85-5.4a7.25 7.25 0 11-14.5 0 7.25 7.25 0 0114.5 0z" />
              </svg>
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search clients..."
                className="w-64 rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
              />
            </div>
          </div>

          {loading ? (
            <p className="text-sm text-slate-400">Loading...</p>
          ) : clients.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-12 text-center">
              <p className="text-sm text-slate-500">
                {search
                  ? "No clients match your search."
                  : "No brand guides yet -- start your first one above."}
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {clients.map((client) => (
                <ClientCard
                  key={client.id}
                  client={client}
                  fieldCount={fieldCount}
                  onOpen={() => router.push(`/wizard/${client.id}`)}
                  onDuplicate={() => setDialog({ kind: "duplicate", client })}
                  onSaveAsTemplate={() => setDialog({ kind: "template", client })}
                  onDownload={() =>
                    triggerDownload(
                      client.id,
                      `Brand Guide Template - ${client.client_name}.pptx`
                    )
                  }
                  onDelete={() => setDialog({ kind: "delete", client })}
                />
              ))}
            </div>
          )}
        </section>
      </div>

      {dialog.kind === "duplicate" && (
        <TextPromptDialog
          title="Duplicate client"
          label="New client name"
          initialValue={`${dialog.client.client_name} (copy)`}
          confirmLabel="Duplicate"
          onConfirm={handleDuplicateConfirm}
          onCancel={() => setDialog({ kind: "none" })}
        />
      )}
      {dialog.kind === "template" && (
        <TextPromptDialog
          title="Save as template"
          label="Template name"
          initialValue={`${dialog.client.client_name} Template`}
          confirmLabel="Save template"
          onConfirm={handleTemplateConfirm}
          onCancel={() => setDialog({ kind: "none" })}
        />
      )}
      {dialog.kind === "delete" && (
        <ConfirmDialog
          title="Delete client?"
          message={`This permanently deletes "${dialog.client.client_name}", its uploaded images, and any generated file. This can't be undone.`}
          confirmLabel="Delete"
          danger
          onConfirm={handleDeleteConfirm}
          onCancel={() => setDialog({ kind: "none" })}
        />
      )}
    </main>
  );
}
