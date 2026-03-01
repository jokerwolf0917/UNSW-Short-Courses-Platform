import api from "./axios";

/**
 * 获取所有支付记录
 */
export const getPayments = async () => {
  const res = await api.get("/payment");
  return res.data;
};

/**
 * 根据ID获取单个支付记录
 */
export const getPaymentById = async (paymentId) => {
  const res = await api.get(`/payment/${paymentId}`);
  return res.data;
};

/**
 * 根据状态筛选支付记录
 * @param {string} status - Pending, Completed, Failed, Refunded
 */
export const getPaymentsByStatus = async (status) => {
  const res = await api.get(`/payment/status/${status}`);
  return res.data;
};

/**
 * 根据支付方式筛选支付记录
 * @param {string} paymentMethod - Credit Card, PayPal, Bank Transfer, etc.
 */
export const getPaymentsByMethod = async (paymentMethod) => {
  const res = await api.get(`/payment/method/${paymentMethod}`);
  return res.data;
};

/**
 * 创建新的支付记录
 */
export const createPayment = async (paymentData) => {
  const res = await api.post("/payment", paymentData);
  return res.data;
};

/**
 * 更新支付状态
 */
export const updatePaymentStatus = async (paymentId, status) => {
  const res = await api.put(`/payment/${paymentId}`, { status });
  return res.data;
};

/**
 * 删除支付记录
 */
export const deletePayment = async (paymentId) => {
  const res = await api.delete(`/payment/${paymentId}`);
  return res.data;
};

/**
 * 获取支付统计摘要
 */
export const getPaymentSummary = async () => {
  const res = await api.get("/payment/summary/stats");
  return res.data;
};
