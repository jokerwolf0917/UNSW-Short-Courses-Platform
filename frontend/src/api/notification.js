import api from "./axios";

export const getNotifications = async () => {
  const res = await api.get("/notification");
  return res.data;
};
