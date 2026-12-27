import api from "./axios";

export const getNotifications = async () => (await api.get("/notification/")).data;

export const getInbox = async ({ state, kind, q, offset, limit, signal }) =>
  (await api.get("/notification/inbox", {
    params: { state, kind: kind || undefined, q, offset, limit },
    signal,
  })).data;

export const setNotificationRead = async (id, read) =>
  (await api.post("/notification/mark-read", { id, read })).data;

export const markAllNotificationsRead = async () =>
  (await api.post("/notification/mark-all-read")).data;

export const getDeadlines = async (signal) =>
  (await api.get("/notification/deadlines", { params: { days: 14 }, signal })).data;

export const getSupportHistory = async ({ offset, limit, signal }) =>
  (await api.get("/notification/support/history", { params: { offset, limit }, signal })).data;

export const submitSupportRequest = async (payload) =>
  (await api.post("/notification/feedback", payload)).data;
