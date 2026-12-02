"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { getQuota, type QuotaResponse } from "@/lib/api-client";
import type { GenerationMode, OutputKind, OutputLanguage } from "@/lib/schemas";

interface WorkspaceContextValue {
  mode: GenerationMode;
  setMode: (mode: GenerationMode) => void;
  language: OutputLanguage;
  setLanguage: (lang: OutputLanguage) => void;
  outputKind: OutputKind;
  setOutputKind: (kind: OutputKind) => void;
  quota: QuotaResponse;
  refreshQuota: () => Promise<void>;
  setQuotaRemaining: (remaining: number | null, dailyLimit?: number | null) => void;
}

const DEFAULT_QUOTA: QuotaResponse = {
  user_id: "local",
  tier: "free",
  daily_limit: 3,
  used: 0,
  remaining: 3,
  allow_institute_branding: true,
  is_dev_bypass: true,
};

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<GenerationMode>("school_cbse");
  const [language, setLanguage] = useState<OutputLanguage>("Hinglish");
  const [outputKind, setOutputKind] = useState<OutputKind>("school_notes");
  const [quota, setQuota] = useState<QuotaResponse>(DEFAULT_QUOTA);

  const refreshQuota = useCallback(async () => {
    const q = await getQuota();
    setQuota(q);
  }, []);

  useEffect(() => {
    void refreshQuota();
  }, [refreshQuota]);

  const setMode = useCallback(
    (nextMode: GenerationMode) => {
      setModeState(nextMode);
      if (nextMode === "college_ug") {
        if (outputKind === "school_notes" || outputKind === "cbse_paper") {
          setOutputKind("college_notes");
        }
      } else {
        if (outputKind === "college_notes") {
          setOutputKind("school_notes");
        }
      }
    },
    [outputKind],
  );

  const setQuotaRemaining = useCallback(
    (remaining: number | null, dailyLimit?: number | null) => {
      if (remaining === null) return;
      setQuota((prev) => ({
        ...prev,
        remaining,
        daily_limit: dailyLimit ?? prev.daily_limit,
        used: Math.max((dailyLimit ?? prev.daily_limit) - remaining, 0),
      }));
    },
    [],
  );

  return (
    <WorkspaceContext.Provider
      value={{
        mode,
        setMode,
        language,
        setLanguage,
        outputKind,
        setOutputKind,
        quota,
        refreshQuota,
        setQuotaRemaining,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) {
    throw new Error("useWorkspace must be used inside WorkspaceProvider");
  }
  return ctx;
}
