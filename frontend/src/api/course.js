import api from "./axios";

/**
 * 获取所有课程
 */
export const getCourses = async () => {
  const res = await api.get("/course");
  return res.data;
};

/**
 * 根据课程代码获取单个课程
 */
export const getCourseByCode = async (courseCode) => {
  const res = await api.get(`/course/${courseCode}`);
  return res.data;
};

/**
 * 根据状态筛选课程
 * @param {string} status - Complete, In progress, Enrolled
 */
export const getCoursesByStatus = async (status) => {
  const res = await api.get(`/course/status/${status}`);
  return res.data;
};

/**
 * 添加新课程
 */
export const addCourse = async (courseData) => {
  const res = await api.post("/course", courseData);
  return res.data;
};





