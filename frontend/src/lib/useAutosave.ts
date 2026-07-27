"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { updateClient } from "./api";

export type SaveStatus = "unsaved" | "saving" | "saved" | "error";

/**
 * Debounced autosave: a few seconds after the user stops typing, PATCH the
 * current client_name + answers to the backend. Also exposes saveNow() for
 * the explicit "Save Draft" button and for saving immediately before
 * navigating between steps.
 */
export function useAutosave(
  clientId: string | null,
  clientName: string,
  answers: Record<string, string>,
  delayMs = 2500
) {
  const [status, setStatus] = useState<SaveStatus>("saved");
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latest = useRef({ clientName, answers });
  const isFirstRun = useRef(true);

  useEffect(() => {
    latest.current = { clientName, answers };
  }, [clientName, answers]);

  const saveNow = useCallback(async () => {
    if (!clientId) return;
    if (timerRef.current) clearTimeout(timerRef.current);
    setStatus("saving");
    try {
      await updateClient(clientId, {
        clientName: latest.current.clientName,
        answers: latest.current.answers,
      });
      setStatus("saved");
    } catch {
      setStatus("error");
    }
  }, [clientId]);

  useEffect(() => {
    if (isFirstRun.current) {
      isFirstRun.current = false;
      return;
    }
    if (!clientId) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional: flips the badge to "unsaved" as soon as an edit is detected, ahead of the debounced save below
    setStatus("unsaved");
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => {
      saveNow();
    }, delayMs);
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clientId, clientName, answers, delayMs]);

  return { status, saveNow };
}
