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
import { createClient } from "@/lib/supabase/client";

interface WorkspaceContextValue {
  mode: GenerationMode;
  setMode: (mode: GenerationMode) => void;
  language: OutputLanguage;
  setLanguage: (lang: OutputLanguage) => void;
  outputKind: OutputKind;
  setOutputKind: (kind: OutputKind) => void;
  quota: QuotaResponse;
  backendOnline: boolean;
  authConfigured: boolean;
  userEmail: string | null;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<string | null>;
  signOut: () => Promise<void>;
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
  backend_online: true,
};

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<GenerationMode>("school_cbse");
  const [language, setLanguage] = useState<OutputLanguage>("Hinglish");
  const [outputKind, setOutputKind] = useState<OutputKind>("school_notes");
  const [quota, setQuota] = useState<QuotaResponse>(DEFAULT_QUOTA);
  const [backendOnline, setBackendOnline] = useState<boolean>(true);
  const [userEmail, setUserEmail] = useState<string | null>(null);

  const authConfigured = Boolean(
    process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY,
  );

  const refreshQuota = useCallback(async () => {
    try {
      const q = await getQuota();
      setQuota(q);
      setBackendOnline(q.backend_online !== false);
    } catch {
      setBackendOnline(false);
    }
  }, []);

  useEffect(() => {
    void refreshQuota();
  }, [refreshQuota]);

  useEffect(() => {
    if (!authConfigured) return;
    const supabase = createClient();

    void supabase.auth.getSession().then(({ data }) => {
      setUserEmail(data.session?.user?.email ?? null);
    });

    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      setUserEmail(session?.user?.email ?? null);
      void refreshQuota();
    });

    return () => {
      sub.subscription.unsubscribe();
    };
  }, [authConfigured, refreshQuota]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      if (!authConfigured) return;
      const supabase = createClient();
      const { error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw new Error(error.message);
      await refreshQuota();
    },
    [authConfigured, refreshQuota],
  );

  const signUp = useCallback(
    async (email: string, password: string): Promise<string | null> => {
      if (!authConfigured) return null;
      const supabase = createClient();
      const { data, error } = await supabase.auth.signUp({ email, password });
      if (error) throw new Error(error.message);
      if (!data.session) {
        return "Check your email inbox to confirm your account before signing in.";
      }
      await refreshQuota();
      return null;
    },
    [authConfigured, refreshQuota],
  );

  const signOut = useCallback(async () => {
    if (!authConfigured) return;
    const supabase = createClient();
    await supabase.auth.signOut();
    setUserEmail(null);
    await refreshQuota();
  }, [authConfigured, refreshQuota]);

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
        backendOnline,
        authConfigured,
        userEmail,
        signIn,
        signUp,
        signOut,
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
