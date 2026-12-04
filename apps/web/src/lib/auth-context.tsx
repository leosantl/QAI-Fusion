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
  ApiError,
  fetchMe,
  getStoredToken,
  login as apiLogin,
  register as apiRegister,
  setStoredToken,
  type UserResponse,
} from "./api-client";

interface AuthContextValue {
  user: UserResponse | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    organization_name: string;
    full_name: string;
    email: string;
    password: string;
  }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // Starts deterministic (no localStorage read) so the first client render
  // matches the server-rendered HTML exactly; the token is only read once
  // mounted, inside the effect below, which always runs client-side only.
  const [user, setUser] = useState<UserResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      // Intentional: isLoading must start `true` (SSR has no localStorage,
      // so it can't be computed in the initial render without a hydration
      // mismatch) and can only be resolved to `false` here, client-side.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setIsLoading(false);
      return;
    }
    fetchMe(token)
      .then(setUser)
      .catch(() => setStoredToken(null))
      .finally(() => setIsLoading(false));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await apiLogin({ email, password });
    setStoredToken(tokens.access_token);
    const me = await fetchMe(tokens.access_token);
    setUser(me);
  }, []);

  const register = useCallback(
    async (payload: {
      organization_name: string;
      full_name: string;
      email: string;
      password: string;
    }) => {
      const tokens = await apiRegister(payload);
      setStoredToken(tokens.access_token);
      const me = await fetchMe(tokens.access_token);
      setUser(me);
    },
    [],
  );

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}

export { ApiError };
