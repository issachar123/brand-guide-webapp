import { Client, ClientSummary, ImageKey, ManifestResponse } from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function asJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export function fetchManifest(): Promise<ManifestResponse> {
  return fetch(`${API_BASE}/api/manifest`).then((r) => asJson(r));
}

export function listClients(opts?: {
  search?: string;
  isTemplate?: boolean;
}): Promise<ClientSummary[]> {
  const params = new URLSearchParams();
  if (opts?.search) params.set("search", opts.search);
  if (opts?.isTemplate !== undefined)
    params.set("is_template", String(opts.isTemplate));
  const qs = params.toString();
  return fetch(`${API_BASE}/api/clients${qs ? `?${qs}` : ""}`).then((r) =>
    asJson(r)
  );
}

export function getClient(id: string): Promise<Client> {
  return fetch(`${API_BASE}/api/clients/${id}`).then((r) => asJson(r));
}

export function createClient(opts?: {
  clientName?: string;
  sourceClientId?: string;
}): Promise<Client> {
  return fetch(`${API_BASE}/api/clients`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      client_name: opts?.clientName || "Untitled Client",
      source_client_id: opts?.sourceClientId || null,
    }),
  }).then((r) => asJson(r));
}

export function updateClient(
  id: string,
  patch: { clientName?: string; answers?: Record<string, string> }
): Promise<Client> {
  return fetch(`${API_BASE}/api/clients/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      client_name: patch.clientName,
      answers: patch.answers,
    }),
  }).then((r) => asJson(r));
}

export function deleteClient(id: string): Promise<void> {
  return fetch(`${API_BASE}/api/clients/${id}`, { method: "DELETE" }).then(
    (r) => {
      if (!r.ok) throw new Error(`Delete failed (${r.status})`);
    }
  );
}

export function duplicateClient(
  id: string,
  newClientName: string
): Promise<Client> {
  return fetch(`${API_BASE}/api/clients/${id}/duplicate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ new_client_name: newClientName }),
  }).then((r) => asJson(r));
}

export function saveAsTemplate(
  id: string,
  templateName: string
): Promise<Client> {
  return fetch(`${API_BASE}/api/clients/${id}/save-as-template`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ template_name: templateName }),
  }).then((r) => asJson(r));
}

export function uploadClientImage(
  clientId: string,
  key: ImageKey,
  file: File
): Promise<Client> {
  const form = new FormData();
  form.append("file", file);
  return fetch(`${API_BASE}/api/clients/${clientId}/images/${key}`, {
    method: "POST",
    body: form,
  }).then((r) => asJson(r));
}

export function clientImageUrl(clientId: string, key: ImageKey): string {
  return `${API_BASE}/api/clients/${clientId}/images/${key}`;
}

export interface GenerateResponse {
  filename: string;
  warnings: string[];
}

export function generateClient(id: string): Promise<GenerateResponse> {
  return fetch(`${API_BASE}/api/clients/${id}/generate`, {
    method: "POST",
  }).then((r) => asJson(r));
}

export function downloadUrl(id: string): string {
  return `${API_BASE}/api/clients/${id}/download`;
}

export async function triggerDownload(id: string, filename: string) {
  const res = await fetch(downloadUrl(id));
  if (!res.ok) throw new Error(`Download failed (${res.status})`);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export interface AiAssistResponse {
  source_url: string;
  company_summary: string;
  suggestions: Record<string, string>;
  suggestion_count: number;
}

export function runAiAssist(url: string): Promise<AiAssistResponse> {
  return fetch(`${API_BASE}/api/ai-assist`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  }).then((r) => asJson(r));
}
