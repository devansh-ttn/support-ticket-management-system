import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  createUser,
  fetchCurrentUser,
  getApiErrorMessage,
  loginRequest,
  setUnauthorizedHandler,
} from "../services/api.js";
import { clearStoredToken, getStoredToken, setStoredToken } from "../services/authStorage.js";

const AuthContext = createContext(null);

/**
 * JWT auth state: user, token, login/logout/register, hydrate via /auth/me.
 * @param {{children: import('react').ReactNode}} props
 */
export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));
  const loggingOutRef = useRef(false);

  const clearSession = useCallback(() => {
    clearStoredToken();
    setToken("");
    setUser(null);
  }, []);

  const logout = useCallback(() => {
    if (loggingOutRef.current) return;
    loggingOutRef.current = true;
    clearSession();
    loggingOutRef.current = false;
    if (window.location.pathname !== "/login") {
      window.location.assign("/login");
    }
  }, [clearSession]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      logout();
    });
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  useEffect(() => {
    let cancelled = false;

    async function hydrate() {
      if (!token) {
        setUser(null);
        setLoading(false);
        return;
      }

      setLoading(true);
      try {
        const me = await fetchCurrentUser();
        if (!cancelled) {
          setUser(me);
        }
      } catch {
        if (!cancelled) {
          clearSession();
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    hydrate();
    return () => {
      cancelled = true;
    };
  }, [token, clearSession]);

  const login = useCallback(async (email, password) => {
    const { access_token: accessToken } = await loginRequest(email, password);
    setStoredToken(accessToken);
    setToken(accessToken);
    const me = await fetchCurrentUser();
    setUser(me);
    return me;
  }, []);

  const register = useCallback(async (userData) => {
    return createUser(userData);
  }, []);

  const value = useMemo(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(token && user),
      loading,
      login,
      logout,
      register,
    }),
    [user, token, loading, login, logout, register],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}

/**
 * @param {unknown} error
 * @returns {string}
 */
export function authErrorMessage(error) {
  return getApiErrorMessage(error);
}
