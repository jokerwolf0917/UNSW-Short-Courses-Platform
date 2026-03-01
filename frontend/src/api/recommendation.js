// src/api/recommendation.js
import api from "./axios";

/**
 * 方案 A（后期）：如果你后端将来提供 /recommendation
 */
export const getRecommendations = async () => {
  try {
    const res = await api.get("/recommendation");
    return res.data;
  } catch {
    // 方案 B（当前，无后端端点）：基于现有数据做前端兜底
    // 取课程 & 支付，做个简单的“待完成/未支付优先”的推荐
    const [coursesRes, statsRes] = await Promise.allSettled([
      api.get("/course"),
      api.get("/payment/summary/stats"),
    ]);
    const courses = coursesRes.status === "fulfilled" ? coursesRes.value.data : [];
    const stats = statsRes.status === "fulfilled" ? statsRes.value.data : {};

    // 简单规则示意：In progress 排前；然后 Enrolled；然后未有分数的
    const ranked = [...courses].sort((a, b) => {
      const rank = (c) => (c.status === "In progress" ? 0 : c.status === "Enrolled" ? 1 : 2);
      return rank(a) - rank(b);
    });

    return {
      items: ranked.slice(0, 5),
      hint: `Based on course status and payment summary (pending: ${stats?.pending_payments ?? 0}).`,
    };
  }
};
