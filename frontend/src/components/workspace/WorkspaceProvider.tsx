"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import {
  authGoogle,
  authLogin,
  authSignUp,
  clearStoredAuthToken,
  getQuota,
  getStoredAuthToken,
  setStoredAuthToken,
  warmUpBackend,
  type QuotaResponse,
} from "@/lib/api-client";
import type { GenerationMode, OutputKind, OutputLanguage } from "@/lib/schemas";
import { createClient } from "@/lib/supabase/client";

export type AccountRole = "student" | "teacher";
export type StudioTrack = "school_student" | "teacher" | "college_student";
export type OutputViewMode = "notes" | "ppt";

interface LocalAccountRecord {
  email: string;
  fullName: string;
  role: AccountRole;
}

export interface ChatStudyContext {
  title: string;
  subject: string;
  text: string;
}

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
  chatStudyContext: ChatStudyContext | null;
  setChatStudyContext: (ctx: ChatStudyContext | null) => void;
  quota: QuotaResponse;
  backendOnline: boolean;
  authConfigured: boolean;
  userEmail: string | null;
  userName: string | null;
  accountRole: AccountRole;
  isAuthenticated: boolean;
  authReady: boolean;
  googleAuthConfigured: boolean;
  setAccountRole: (role: AccountRole) => void;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (
    email: string,
    password: string,
    options?: { role?: AccountRole; fullName?: string },
  ) => Promise<string | null>;
  signInWithGoogle: (options?: { role?: AccountRole }) => Promise<void>;
  completeGoogleIdToken: (idToken: string, role?: AccountRole) => Promise<void>;
  signOut: () => Promise<void>;
  refreshQuota: () => Promise<void>;
  setQuotaRemaining: (remaining: number | null, dailyLimit?: number | null) => void;
}

const DEFAULT_QUOTA: QuotaResponse = {
  user_id: "guest",
  tier: "free",
  daily_limit: 3,
  used: 0,
  remaining: 3,
  allow_institute_branding: false,
  is_dev_bypass: false,
  backend_online: true,
};

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<GenerationMode>("school_cbse");
  const [studioTrack, setStudioTrackState] = useState<StudioTrack>("school_student");
  const [language, setLanguage] = useState<OutputLanguage>("Hinglish");
  const [outputKind, setOutputKind] = useState<OutputKind>("school_notes");
  const [outputView, setOutputView] = useState<OutputViewMode>("notes");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [chatStudyContext, setChatStudyContext] = useState<ChatStudyContext | null>(null);
  const [quota, setQuota] = useState<QuotaResponse>(DEFAULT_QUOTA);
  const [backendOnline, setBackendOnline] = useState<boolean>(true);
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [userName, setUserName] = useState<string | null>(null);
  const [accountRole, setAccountRoleState] = useState<AccountRole>("student");
  const [authReady, setAuthReady] = useState<boolean>(false);

  const authConfigured = Boolean(
    process.env.NEXT_PUBLIC_SUPABASE_URL && process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY,
  );
  const googleClientId = (process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "").trim();
  const googleAuthConfigured = authConfigured || Boolean(googleClientId);

  const persistBackendSession = useCallback(
    (res: { access_token: string; email: string; full_name: string; role: AccountRole }) => {
      setStoredAuthToken(res.access_token);
      setUserEmail(res.email);
      setUserName(res.full_name || null);
      setAccountRoleState(res.role);
      setStudioTrackState(res.role === "teacher" ? "teacher" : "school_student");
      if (res.role === "teacher") {
        setModeState("school_cbse");
      }
      if (typeof window !== "undefined") {
        window.localStorage.setItem(
          LOCAL_SESSION_KEY,
          JSON.stringify({
            email: res.email,
            fullName: res.full_name,
            role: res.role,
          }),
        );
      }
    },
    [],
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
    void warmUpBackend();
    void refreshQuota();
  }, [refreshQuota]);

  // Restore Topio backend JWT session when running without Supabase keys
  useEffect(() => {
    if (authConfigured || typeof window === "undefined") return;
    try {
      const token = getStoredAuthToken();
      const raw = window.localStorage.getItem(LOCAL_SESSION_KEY);
      if (!token || !raw) {
        clearStoredAuthToken();
        window.localStorage.removeItem(LOCAL_SESSION_KEY);
        setAuthReady(true);
        return;
      }
      // Verify token has not expired client-side
      const parts = token.split(".");
      if (parts.length === 3) {
        const payload = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/"))) as { exp?: number };
        if (payload.exp && payload.exp * 1000 < Date.now()) {
          clearStoredAuthToken();
          window.localStorage.removeItem(LOCAL_SESSION_KEY);
          setAuthReady(true);
          return;
        }
      }
      const parsed = JSON.parse(raw) as Partial<LocalAccountRecord>;
      if (parsed.email) setUserEmail(parsed.email);
      if (parsed.fullName) setUserName(parsed.fullName);
      if (parsed.role === "teacher" || parsed.role === "student") {
        setAccountRoleState(parsed.role);
        setStudioTrackState(parsed.role === "teacher" ? "teacher" : "school_student");
      }
    } catch {
      clearStoredAuthToken();
    } finally {
      setAuthReady(true);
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
      setAuthReady(true);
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
        const res = await authLogin({ email: normalizedEmail, password });
        persistBackendSession(res);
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
    [authConfigured, persistBackendSession, refreshQuota],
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
        const res = await authSignUp({
          email: normalizedEmail,
          password,
          full_name: cleanName,
          role: chosenRole,
        });
        persistBackendSession(res);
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
    [authConfigured, persistBackendSession, refreshQuota],
  );

  const completeGoogleIdToken = useCallback(
    async (idToken: string, role?: AccountRole) => {
      const chosenRole: AccountRole = role === "teacher" ? "teacher" : "student";
      const res = await authGoogle({ id_token: idToken, role: chosenRole });
      persistBackendSession(res);
      await refreshQuota();
    },
    [persistBackendSession, refreshQuota],
  );

  const signInWithGoogle = useCallback(
    async (options?: { role?: AccountRole }) => {
      if (typeof window === "undefined") return;
      const chosenRole: AccountRole = options?.role === "teacher" ? "teacher" : "student";
      window.sessionStorage.setItem("topio_pending_oauth_role", chosenRole);

      if (authConfigured) {
        const supabase = createClient();
        const { error } = await supabase.auth.signInWithOAuth({
          provider: "google",
          options: {
            redirectTo: `${window.location.origin}/auth/callback?role=${chosenRole}`,
            queryParams: {
              access_type: "offline",
              prompt: "select_account",
            },
          },
        });
        if (error) throw new Error(error.message);
        return;
      }

      if (googleClientId) {
        const nonceBytes = new Uint8Array(16);
        window.crypto.getRandomValues(nonceBytes);
        const nonce = Array.from(nonceBytes, (b) => b.toString(16).padStart(2, "0")).join("");
        window.sessionStorage.setItem("topio_google_nonce", nonce);
        const params = new URLSearchParams({
          client_id: googleClientId,
          redirect_uri: `${window.location.origin}/auth/google/callback`,
          response_type: "id_token",
          scope: "openid email profile",
          nonce,
          prompt: "select_account",
          state: chosenRole,
        });
        window.location.assign(`https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`);
        return;
      }

      throw new Error(
        "Google sign-in is not yet linked on this server. To activate Google Login, configure NEXT_PUBLIC_GOOGLE_CLIENT_ID (or enable Google in Supabase OAuth) — or sign in with email & password above.",
      );
    },
    [authConfigured, googleClientId],
  );

  const signOut = useCallback(async () => {
    clearStoredAuthToken();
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
        chatStudyContext,
        setChatStudyContext,
        quota,
        backendOnline,
        authConfigured,
        userEmail,
        userName,
        accountRole,
        isAuthenticated: Boolean(userEmail),
        authReady,
        googleAuthConfigured,
        setAccountRole,
        signIn,
        signUp,
        signInWithGoogle,
        completeGoogleIdToken,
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
