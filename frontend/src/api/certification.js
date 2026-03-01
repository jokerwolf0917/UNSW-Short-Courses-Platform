// src/api/certification.js
import api from "./axios";

/** Get credentials from backend: GET /credentials/ */
export const getCredentials = async () => {
  const res = await api.get("/credentials/");
  return res.data;
};

/** Build download URL for a given credential PDF: GET /credentials/{id}/pdf */
export const buildPdfUrl = (credId) => {
  // Let the browser download directly via GET endpoint
  return `${api.defaults.baseURL}/credentials/${encodeURIComponent(credId)}/pdf`;
};
