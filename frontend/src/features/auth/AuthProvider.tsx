import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { ApiError, authApi, type LoginRequest, type ProfileUpdate, type RegisterRequest, type UserProfile } from "../../services/auth";

type AuthContextValue = {
  user: UserProfile | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  update: (data: ProfileUpdate) => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    authApi.me(controller.signal).then((profile) => {
      if (!controller.signal.aborted) setUser(profile);
    }).catch((err: unknown) => {
      if (controller.signal.aborted) return;
      setUser(null);
      if (!(err instanceof ApiError && err.status === 401)) {
        setError("Unable to check your session. Please retry.");
      }
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [revision]);

  return <AuthContext.Provider value={{
    user, loading, error, reload: () => setRevision((n) => n + 1),
    login: async (data) => { setUser(await authApi.login(data)); },
    register: async (data) => { setUser(await authApi.register(data)); },
    logout: async () => { await authApi.logout(); setUser(null); },
    update: async (data) => {
      try { setUser(await authApi.update(data)); }
      catch (err) {
        if (err instanceof ApiError && err.status === 401) setUser(null);
        throw err;
      }
    },
  }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth requires AuthProvider");
  return context;
}
