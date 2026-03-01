import { createContext, useEffect, useMemo, useRef, useState } from "react";
import { getUserInfo } from "../api/user";

export const AuthContext = createContext(null);
const TOKEN_KEY = "access_token";

export default function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | loading | authed | guest
  const abortRef = useRef(null);

  useEffect(() => {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }, [token]);

  useEffect(() => {
    if (!token) {
      setUser(null);
      setStatus("guest");
      return;
    }
    setStatus("loading");
    const controller = new AbortController();
    abortRef.current = controller;

    (async () => {
      try {
        const me = await getUserInfo(controller.signal);
        if (me && (me.id || me.username)) {
          setUser(me);
          setStatus("authed");
        } else {
          setUser(null);
          setStatus("guest");
        }
      } catch (err) {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
        setStatus("guest");
      }
    })();

    return () => controller.abort();
  }, [token]);

  const refreshMe = async () => {
    const me = await getUserInfo();
    if (me && (me.id || me.username)) {
      setUser(me);
      setStatus("authed");
    } else {
      setUser(null);
      setStatus("guest");
    }
    return me;
  };

  const logout = () => {
    try { abortRef.current?.abort(); } catch {}
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setStatus("guest");
  };

  const value = useMemo(() => ({ token, setToken, user, setUser, status, logout, refreshMe }), [token, user, status]);

  if (status === "loading") {
    return (
      <div style={{display:"grid",placeItems:"center",height:"100vh",fontFamily:"sans-serif"}}>
        Loading your session...
      </div>
    );
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
