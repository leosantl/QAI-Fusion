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
  const [initialToken] = useState(() => getStoredToken());
  const [user, setUser] = useState<UserResponse | null>(null);
  const [isLoading, setIsLoading] = useState(() => initialToken !== null);

  useEffect(() => {
    if (!initialToken) return;
    fetchMe(initialToken)
      .then(setUser)
      .catch(() => setStoredToken(null))
      .finally(() => setIsLoading(false));
  }, [initialToken]);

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
