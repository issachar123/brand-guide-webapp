"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  clientImageUrl,
  fetchManifest,
  generateClient,
  getClient,
  saveAsTemplate,
  triggerDownload,
  uploadClientImage,
} from "@/lib/api";
import { Client, ImageKey, ManifestResponse, REQUIRED_IMAGE_KEYS } from "@/lib/types";
import { useAutosave } from "@/lib/useAutosave";
import FieldInput from "@/components/FieldInput";
import StepSidebar from "@/components/StepSidebar";
import SaveStatusBadge from "@/components/SaveStatusBadge";
import MoodBoardStepView from "@/components/MoodBoardStepView";
import ReviewStepView from "@/components/ReviewStepView";
import GenerateStepView from "@/components/GenerateStepView";
import { TextPromptDialog } from "@/components/Dialogs";
import AiAssistModal from "@/components/AiAssistModal";

export default function WizardPage() {
  const params = useParams<{ clientId: string }>();
  const clientId = params.clientId;
  const router = useRouter();

  const [manifest, setManifest] = useState<ManifestResponse | null>(null);
  const [client, setClient] = useState<Client | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [clientName, setClientName] = useState("");
  const [stepIndex, setStepIndex] = useState(0);
  const [furthestIndex, setFurthestIndex] = useState(0);

  const [localFiles, setLocalFiles] = useState<Partial<Record<ImageKey, File>>>({});
  const [uploadingKeys, setUploadingKeys] = useState<Set<ImageKey>>(new Set());
  const [imageVersion, setImageVersion] = useState(0);

  const [genStatus, setGenStatus] = useState<"idle" | "generating" | "success" | "error">("idle");
  const [genError, setGenError] = useState<string | null>(null);
  const [genResult, setGenResult] = useState<{ filename: string; warnings: string[] } | null>(null);

  const [showTemplateDialog, setShowTemplateDialog] = useState(false);
  const [showAiAssist, setShowAiAssist] = useState(false);

  const { status: saveStatus, saveNow } = useAutosave(clientId, clientName, answers);

  useEffect(() => {
    Promise.all([fetchManifest(), getClient(clientId)])
      .then(([m, c]) => {
        setManifest(m);
        setClient(c);
        setAnswers(c.answers || {});
        setClientName(c.client_name || "");
        if (c.last_generated_filename) {
          setGenStatus("success");
          setGenResult({ filename: c.last_generated_filename, warnings: [] });
        }
      })
      .catch((e) => setLoadError(e.message || "Could not load this client."))
      .finally(() => {});
  }, [clientId]);

  const steps = manifest?.steps || [];
  const step = steps[stepIndex];

  function setAnswer(id: string, value: string) {
    setAnswers((prev) => ({ ...prev, [id]: value }));
    if (manifest && id === manifest.client_name_field_id) {
      setClientName(value);
    }
  }

  async function handleImageSelect(key: ImageKey, file: File) {
    setLocalFiles((prev) => ({ ...prev, [key]: file }));
    setUploadingKeys((prev) => new Set(prev).add(key));
    try {
      const updated = await uploadClientImage(clientId, key, file);
      setClient(updated);
      setImageVersion((v) => v + 1);
    } finally {
      setUploadingKeys((prev) => {
        const next = new Set(prev);
        next.delete(key);
        return next;
      });
    }
  }

  const existingImageUrls: Partial<Record<ImageKey, string>> = useMemo(() => {
    if (!client) return {};
    const urls: Partial<Record<ImageKey, string>> = {};
    for (const key of Object.keys(client.image_paths) as ImageKey[]) {
      if (client.image_paths[key]) {
        urls[key] = `${clientImageUrl(clientId, key)}?v=${imageVersion}`;
      }
    }
    return urls;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [client, imageVersion]);

  const imagesReady =
    !!client &&
    REQUIRED_IMAGE_KEYS.every((k) => client.image_paths[k] || localFiles[k]);

  function validateCurrentStep(): string | null {
    if (!step) return null;
    if (step.key === "client_information" && !clientName.trim()) {
      return "Give this client a name before continuing.";
    }
    if (step.key === "mood_board_upload" && !imagesReady) {
      return "Upload all 4 mood board images before continuing.";
    }
    return null;
  }

  async function goNext() {
    const err = validateCurrentStep();
    if (err) {
      alert(err);
      return;
    }
    await saveNow();
    const next = Math.min(stepIndex + 1, steps.length - 1);
    setStepIndex(next);
    setFurthestIndex((f) => Math.max(f, next));
  }

  function goBack() {
    setStepIndex((i) => Math.max(i - 1, 0));
  }

  function jumpTo(index: number) {
    if (index <= furthestIndex) setStepIndex(index);
  }

  async function handleGenerate() {
    setGenStatus("generating");
    setGenError(null);
    await saveNow();
    try {
      const res = await generateClient(clientId);
      setGenResult(res);
      setGenStatus("success");
    } catch (e) {
      setGenError(e instanceof Error ? e.message : "Generation failed.");
      setGenStatus("error");
    }
  }

  async function handleDownload() {
    if (!genResult) return;
    await triggerDownload(clientId, genResult.filename);
  }

  async function handleSaveAsTemplate(name: string) {
    await saveAsTemplate(clientId, name);
    setShowTemplateDialog(false);
  }

  function handleApplyAiSuggestions(suggestions: Record<string, string>) {
    setAnswers((prev) => ({ ...prev, ...suggestions }));
  }

  if (loadError) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
        <div className="text-center">
          <p className="text-lg font-semibold text-rose-600">
            Couldn&apos;t load this client
          </p>
          <p className="mt-2 text-sm text-slate-500">{loadError}</p>
          <button
            onClick={() => router.push("/")}
            className="mt-4 text-sm font-medium text-emerald-600"
          >
            &larr; Back to dashboard
          </button>
        </div>
      </main>
    );
  }

  if (!manifest || !client || !step) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-sm text-slate-400">Loading...</p>
      </main>
    );
  }

  const missingReasons: string[] = [];
  if (!clientName.trim()) missingReasons.push("Client name is required (Client Information step).");
  if (!imagesReady) missingReasons.push("All 4 mood board images are required (Mood Board Upload step).");

  return (
    <div className="flex min-h-screen bg-slate-50">
      <StepSidebar
        steps={steps}
        currentIndex={stepIndex}
        furthestIndex={furthestIndex}
        onSelect={jumpTo}
        clientName={clientName}
      />

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4 lg:px-10">
          <button
            onClick={() => router.push("/")}
            className="text-sm font-medium text-slate-400 hover:text-slate-600"
          >
            &larr; Dashboard
          </button>
          <div className="flex items-center gap-3">
            <SaveStatusBadge status={saveStatus} />
            <button
              onClick={saveNow}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              Save Draft
            </button>
            <button
              onClick={() => setShowTemplateDialog(true)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              Save as Template
            </button>
            <button
              onClick={() => setShowAiAssist(true)}
              className="flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
              </svg>
              AI Assist
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-2xl flex-1 px-6 py-10 lg:px-10">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-600">
              Step {stepIndex + 1} of {steps.length}
            </p>
            <h2 className="mt-1 text-xl font-bold text-slate-900">
              {step.title}
            </h2>
            <p className="mt-1 text-sm text-slate-500">{step.description}</p>

            <div className="mt-6">
              {step.key === "mood_board_upload" ? (
                <MoodBoardStepView
                  existingUrls={existingImageUrls}
                  localFiles={localFiles}
                  uploadingKeys={uploadingKeys}
                  onSelect={handleImageSelect}
                />
              ) : step.key === "review" ? (
                <ReviewStepView
                  steps={steps}
                  answers={answers}
                  clientName={clientName}
                  imageUrls={existingImageUrls}
                  onJumpToStep={jumpTo}
                />
              ) : step.key === "generate" ? (
                <GenerateStepView
                  canGenerate={missingReasons.length === 0}
                  missingReasons={missingReasons}
                  status={genStatus === "idle" ? "idle" : genStatus}
                  error={genError}
                  filename={genResult?.filename || null}
                  warnings={genResult?.warnings || []}
                  onGenerate={handleGenerate}
                  onDownload={handleDownload}
                />
              ) : (
                <div className="flex flex-col gap-5">
                  {step.fields.map((field) => (
                    <FieldInput
                      key={field.id}
                      field={field}
                      value={answers[field.id] || ""}
                      onChange={(v) => setAnswer(field.id, v)}
                    />
                  ))}
                </div>
              )}
            </div>

            <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-6">
              <button
                onClick={goBack}
                disabled={stepIndex === 0}
                className="rounded-lg px-4 py-2 text-sm font-medium text-slate-500 hover:bg-slate-50 disabled:invisible"
              >
                Previous
              </button>
              {step.key !== "generate" && (
                <button
                  onClick={goNext}
                  className="rounded-lg bg-slate-900 px-5 py-2 text-sm font-semibold text-white hover:bg-slate-800"
                >
                  Next
                </button>
              )}
            </div>
          </div>
        </main>
      </div>

      {showTemplateDialog && (
        <TextPromptDialog
          title="Save as template"
          label="Template name"
          initialValue={`${clientName} Template`}
          confirmLabel="Save template"
          onConfirm={handleSaveAsTemplate}
          onCancel={() => setShowTemplateDialog(false)}
        />
      )}

      {showAiAssist && (
        <AiAssistModal
          steps={steps}
          onApply={handleApplyAiSuggestions}
          onClose={() => setShowAiAssist(false)}
        />
      )}
    </div>
  );
}
