import api from "./axios";

export const register = async (a, b, c) => {
  let username, password, email;
  if (typeof a === "object" && a !== null) {
    username = a.username;
    password = a.password;
    email = a.email;
  } else {
    username = a;
    password = b;
    email = c;
  }
  const body =
    typeof email === "string" && email.trim() !== ""
      ? { username, password, email }
      : { username, password };
  const { data } = await api.post("/user/register", body);
  return data;
};

export const login = async (username, password) => {
  const { data } = await api.post("/user/token", { username, password });
  // 不在这里操作 localStorage；交给 AuthProvider
  return data; // { access_token, token_type }
};

export const getUserInfo = async (abortSignal) => {
  const { data } = await api.get("/user/me", { signal: abortSignal });
  return data; // { username, email, display_name, ... }
};

export const updateProfile = async (payload) => {
  // 允许: display_name, first_name, last_name, date_of_birth, email, phone, country, city
  const { data } = await api.put("/user/me", payload);
  return data;
};

export const logout = async () => {
  try {
    await api.post("/user/logout");
  } catch {}
};

