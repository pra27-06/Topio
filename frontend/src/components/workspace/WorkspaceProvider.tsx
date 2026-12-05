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

export type AccountRole = "student" | "teacher";
export type StudioTrack = "school_student" | "teacher" | "college_student";
export type OutputViewMode = "notes" | "ppt";

interface LocalAccountRecord {
  email: string;
  password: string;
  fullName: string;
  role: AccountRole;
}

const LOCAL_ACCOUNTS_KEY = "topio_local_accounts_v1";
const LOCAL_SESSION_KEY = "topio_local_session_v1";

interface WorkspaceContextValue {
  mode: GenerationMode;
  setMode: (mode: GenerationMode) => void;
  studioTrack: StudioTrack;
  setStudioTrack: (track: StudioTrack) => void;
  language: OutputLanguage;
  setLanguage: (lang: OutputLanguage) => void;
  outputKind: OutputKind;
  setOutputKind: (kind: OutputKind) => void;
  outputView: OutputViewMode;
  setOutputView: (view: OutputViewMode) => void;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
  quota: QuotaResponse;
  backendOnline: boolean;
  authConfigured: boolean;
  userEmail: string | null;
  userName: string | null;
  accountRole: AccountRole;
  isAuthenticated: boolean;
  setAccountRole: (role: AccountRole) => void;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (
    email: string,
    password: string,
    options?: { role?: AccountRole; fullName?: string },
  ) => Promise<string | null>;
  enterDemoRole: (role: AccountRole) => void;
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

function loadLocalAccounts(): LocalAccountRecord[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(LOCAL_ACCOUNTS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as LocalAccountRecord[]) : [];
  } catch {
    return [];
  }
}

function saveLocalAccounts(accounts: LocalAccountRecord[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(LOCAL_ACCOUNTS_KEY, JSON.stringify(accounts));
  } catch {
    // ignore storage quota errors
  }
}

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<GenerationMode>("school_cbse");
  const [studioTrack, setStudioTrackState] = useState<StudioTrack>("school_student");
  const [language, setLanguage] = useState<OutputLanguage>("Hinglish");
  const [outputKind, setOutputKind] = useState<OutputKind>("school_notes");
  const [outputView, setOutputView] = useState<OutputViewMode>("notes");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [quota, setQuota] = useState<QuotaResponse>(DEFAULT_QUOTA);
  const [backendOnline, setBackendOnline] = useState<boolean>(true);
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [userName, setUserName] = useState<string | null>(null);
  const [accountRole, setAccountRoleState] = useState<AccountRole>("student");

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

  // Restore local account session when running without Supabase keys (or saved role metadata)
  useEffect(() => {
    if (authConfigured || typeof window === "undefined") return;
    try {
      const raw = window.localStorage.getItem(LOCAL_SESSION_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw) as Partial<LocalAccountRecord>;
      if (parsed.email) setUserEmail(parsed.email);
      if (parsed.fullName) setUserName(parsed.fullName);
      if (parsed.role === "teacher" || parsed.role === "student") {
        setAccountRoleState(parsed.role);
        setStudioTrackState(parsed.role === "teacher" ? "teacher" : "school_student");
      }
    } catch {
      // ignore invalid session payload
    }
  }, [authConfigured]);

  useEffect(() => {
    if (!authConfigured) return;
    const supabase = createClient();

    void supabase.auth.getSession().then(({ data }) => {
      const u = data.session?.user;
      setUserEmail(u?.email ?? null);
      const meta = (u?.user_metadata ?? {}) as Record<string, unknown>;
      if (typeof meta.full_name === "string" && meta.full_name.trim()) {
        setUserName(meta.full_name.trim());
      }
      if (meta.account_role === "teacher" || meta.role === "institute_admin") {
        setAccountRoleState("teacher");
        setStudioTrackState("teacher");
        setModeState("school_cbse");
      } else if (meta.account_role === "student" || meta.role === "student") {
        setAccountRoleState("student");
        setStudioTrackState((prev) => (prev === "teacher" ? "school_student" : prev));
      }
    });

    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      const u = session?.user;
      setUserEmail(u?.email ?? null);
      const meta = (u?.user_metadata ?? {}) as Record<string, unknown>;
      setUserName(typeof meta.full_name === "string" ? meta.full_name : null);
      if (meta.account_role === "teacher" || meta.role === "institute_admin") {
        setAccountRoleState("teacher");
        setStudioTrackState("teacher");
        setModeState("school_cbse");
      } else {
        setAccountRoleState("student");
        setStudioTrackState((prev) => (prev === "teacher" ? "school_student" : prev));
      }
      void refreshQuota();
    });

    return () => {
      sub.subscription.unsubscribe();
    };
  }, [authConfigured, refreshQuota]);

  const setAccountRole = useCallback((role: AccountRole) => {
    setAccountRoleState(role);
    if (role === "teacher") {
      setStudioTrackState("teacher");
      setModeState("school_cbse");
    } else {
      setStudioTrackState((prev) => (prev === "teacher" ? "school_student" : prev));
    }
    if (typeof window !== "undefined") {
      try {
        const raw = window.localStorage.getItem(LOCAL_SESSION_KEY);
        if (raw) {
          const parsed = JSON.parse(raw) as Record<string, unknown>;
          parsed.role = role;
          window.localStorage.setItem(LOCAL_SESSION_KEY, JSON.stringify(parsed));
        }
      } catch {
        // ignore
      }
    }
  }, []);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const normalizedEmail = email.trim().toLowerCase();
      if (!authConfigured) {
        const accounts = loadLocalAccounts();
        const match = accounts.find((a) => a.email.toLowerCase() === normalizedEmail);
        if (!match) {
          throw new Error("No account found for that email. Switch to Create Account first.");
        }
        if (match.password !== password) {
          throw new Error("Incorrect password. Please try again.");
        }
        setUserEmail(match.email);
        setUserName(match.fullName || null);
        setAccountRoleState(match.role);
        setStudioTrackState(match.role === "teacher" ? "teacher" : "school_student");
        if (typeof window !== "undefined") {
          window.localStorage.setItem(
            LOCAL_SESSION_KEY,
            JSON.stringify({
              email: match.email,
              fullName: match.fullName,
              role: match.role,
            }),
          );
        }
        await refreshQuota();
        return;
      }

      const supabase = createClient();
      const { error } = await supabase.auth.signInWithPassword({
        email: normalizedEmail,
        password,
      });
      if (error) throw new Error(error.message);
      await refreshQuota();
    },
    [authConfigured, refreshQuota],
  );

  const signUp = useCallback(
    async (
      email: string,
      password: string,
      options?: { role?: AccountRole; fullName?: string },
    ): Promise<string | null> => {
      const normalizedEmail = email.trim().toLowerCase();
      const chosenRole: AccountRole = options?.role === "teacher" ? "teacher" : "student";
      const cleanName = (options?.fullName || "").trim();

      if (!authConfigured) {
        const accounts = loadLocalAccounts();
        if (accounts.some((a) => a.email.toLowerCase() === normalizedEmail)) {
          throw new Error("An account with this email already exists. Please Log In instead.");
        }
        const newAcc: LocalAccountRecord = {
          email: normalizedEmail,
          password,
          fullName: cleanName || (chosenRole === "teacher" ? "Teacher Studio" : "Student Learner"),
          role: chosenRole,
        };
        saveLocalAccounts([...accounts, newAcc]);
        setUserEmail(newAcc.email);
        setUserName(newAcc.fullName);
        setAccountRoleState(chosenRole);
      setStudioTrackState(chosenRole === "teacher" ? "teacher" : "school_student");
        setStudioTrackState(chosenRole === "teacher" ? "teacher" : "school_student");
        if (typeof window !== "undefined") {
          window.localStorage.setItem(
            LOCAL_SESSION_KEY,
            JSON.stringify({
              email: newAcc.email,
              fullName: newAcc.fullName,
              role: chosenRole,
            }),
          );
        }
        await refreshQuota();
        return null;
      }

      const supabase = createClient();
      const { data, error } = await supabase.auth.signUp({
        email: normalizedEmail,
        password,
        options: {
          data: {
            account_role: chosenRole,
            role: chosenRole === "teacher" ? "institute_admin" : "student",
            full_name: cleanName || undefined,
          },
        },
      });
      if (error) throw new Error(error.message);
      setAccountRoleState(chosenRole);
      setStudioTrackState(chosenRole === "teacher" ? "teacher" : "school_student");
      if (cleanName) setUserName(cleanName);
      if (!data.session) {
        return "Check your email inbox to confirm your account before signing in.";
      }
      await refreshQuota();
      return null;
    },
    [authConfigured, refreshQuota],
  );

  const enterDemoRole = useCallback((role: AccountRole) => {
    const demoEmail = role === "teacher" ? "teacher@topio.local" : "student@topio.local";
    const demoName = role === "teacher" ? "Teacher Demo" : "Student Demo";
    setUserEmail(demoEmail);
    setUserName(demoName);
    setAccountRoleState(role);
    setStudioTrackState(role === "teacher" ? "teacher" : "school_student");
    if (role === "teacher") {
      setModeState("school_cbse");
    }
    if (typeof window !== "undefined") {
      try {
        window.localStorage.setItem(
          LOCAL_SESSION_KEY,
          JSON.stringify({ email: demoEmail, fullName: demoName, role }),
        );
      } catch {
        // ignore
      }
    }
  }, []);

  const signOut = useCallback(async () => {
    if (typeof window !== "undefined") {
      window.localStorage.removeItem(LOCAL_SESSION_KEY);
    }
    if (authConfigured) {
      const supabase = createClient();
      await supabase.auth.signOut();
    }
    setUserEmail(null);
    setUserName(null);
    await refreshQuota();
  }, [authConfigured, refreshQuota]);

  const setMode = useCallback(
    (nextMode: GenerationMode) => {
      setModeState(nextMode);
      if (nextMode === "college_ug") {
        if (outputKind === "school_notes") {
          setOutputKind("college_notes");
        }
      } else {
        if (outputKind === "college_notes" || outputKind === "assignment_solutions") {
          setOutputKind("school_notes");
        }
      }
    },
    [outputKind],
  );

  const setStudioTrack = useCallback(
    (track: StudioTrack) => {
      const scopedTrack: StudioTrack =
        accountRole === "teacher"
          ? "teacher"
          : track === "teacher"
            ? "school_student"
            : track;
      setStudioTrackState(scopedTrack);
      if (scopedTrack === "college_student") {
        setMode("college_ug");
      } else {
        setMode("school_cbse");
      }
    },
    [accountRole, setMode],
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
        studioTrack,
        setStudioTrack,
        language,
        setLanguage,
        outputKind,
        setOutputKind,
        outputView,
        setOutputView,
        searchQuery,
        setSearchQuery,
        quota,
        backendOnline,
        authConfigured,
        userEmail,
        userName,
        accountRole,
        isAuthenticated: Boolean(userEmail),
        setAccountRole,
        signIn,
        signUp,
        enterDemoRole,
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
